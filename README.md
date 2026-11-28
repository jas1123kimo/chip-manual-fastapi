# Semiconductor RAG & Hybrid Search | 晶片文件智慧問答與檢索

One portfolio repository containing two complementary, independently runnable modules: a document RAG service and a retrieval-algorithm laboratory.

## Portfolio modules

- **RAG API (root):** FastAPI, PDF/HTML ingestion, OpenAI embeddings, persistent Qdrant, source-grounded generation and Docker.
- **[Hybrid Vector Search Engine](vector-search-engine/README.md):** BM25, exact cosine/FAISS retrieval, reciprocal rank fusion (RRF), optional cross-encoder reranking, Recall@K, MRR and nDCG benchmarks.

The hybrid engine is a standalone evaluation module, not yet wired into the root API's live Qdrant retrieval path. The two modules share a repository for portfolio presentation; each has its own entry point and dependencies.

Run the retrieval lab without an API key:

```bash
cd vector-search-engine
python demo.py --benchmark --k 3
python -m unittest -v test_engine
```

Return to the repository root for the RAG API instructions below.

## RAG API

A Python/FastAPI retrieval-augmented generation (RAG) prototype using OpenAI Embeddings, Qdrant and the OpenAI Responses API. The original keyword search remains available without an API key.

All specifications in the bundled DEMO-01 manual are fictional and must not be used as actual hardware specifications.

## System architecture

```mermaid
flowchart TD
    A[PDF / TXT / Markdown / saved HTML] --> B[Text extraction and overlapping chunks]
    B --> C[OpenAI Embeddings]
    C --> D[(Qdrant vector database)]
    E[User question / FastAPI] --> F[Query embedding]
    F --> D
    D --> G[Top K cosine similarity results]
    G --> H[OpenAI Responses API]
    H --> I[Validate citation IDs]
    I --> J[Answer and source excerpts]
```

## Features

- PDF page-aware extraction, plain text, Markdown and saved HTML ingestion.
- Overlapping character-based chunking (850 characters / 120 overlap).
- OpenAI text-embedding-3-small embeddings (1536 dimensions).
- Qdrant persistent local mode or external Qdrant server.
- Cosine similarity retrieval with configurable Top-K and score threshold.
- Deterministic point IDs; re-indexing a source removes stale chunks.
- Structured LLM answer and citation-ID validation; abstains on insufficient evidence.
- FastAPI request validation, Swagger, health endpoint and sanitized error messages.
- Docker deployment and seven offline tests.

## Run in GitHub Codespaces

Open Code → Codespaces → Create codespace on main. Add OPENAI_API_KEY as a Codespaces secret or securely set it in your shell. Never put keys in the repository. The RAG endpoints and indexing make paid OpenAI API calls.

```bash
python -m pip install -r requirements.txt
python ingest.py demo_manual.pdf
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

Open port 8000 in the browser. Swagger UI is at /docs. Try POST /rag/ask with:

```json
{"question":"重置後多久能送指令？","top_k":4,"min_score":0.25}
```

Expected example: at least 10 ms, with the source demo_manual.pdf, page 2 and the retrieved excerpt. Actual answers depend on retrieval and model output. Try an unsupported question to exercise abstention.

## API endpoints

- GET /healthz — process liveness, not upstream readiness.
- POST /search — original keyword search over demo PDF, no API key required.
- POST /rag/search — semantic retrieval, returns chunk IDs, source, page, excerpt and score.
- POST /rag/ask — generated answer with answerable flag and validated source references.

```bash
curl http://127.0.0.1:8000/rag/ask -H 'Content-Type: application/json' \\
  -d '{"question":"How long should I wait after reset?","top_k":4}'
```

## Ingest additional documents

```bash
python ingest.py demo_manual.pdf notes.md saved_page.html
```

Only local UTF-8 text/HTML and text-extractable PDF are supported. Source identifiers are file basenames; use distinct basenames. Stop the API before indexing in persistent local Qdrant mode because it locks the storage directory. Indexing with a remote Qdrant server is also supported. The ingestion CLI limits file size to 10 MiB, PDFs to 200 pages and documents to 500 chunks.

## Docker

```bash
docker build -t chip-rag .
docker volume create chip-rag-data
docker run --rm -e OPENAI_API_KEY -v chip-rag-data:/data chip-rag python ingest.py demo_manual.pdf
docker run --rm -e OPENAI_API_KEY -v chip-rag-data:/data -p 127.0.0.1:8000:8000 chip-rag
```

The service runs as a non-root user. Use a single process for embedded Qdrant; for multi-process deployments configure a remote Qdrant server. Set OPENAI_API_KEY in the host environment first so Docker inherits it without recording it in the command.

## Configuration

- OPENAI_API_KEY: required for RAG and ingestion.
- OPENAI_MODEL: default gpt-4.1-mini; use a compatible available Responses API model.
- QDRANT_PATH: default ./qdrant_data (Docker /data/qdrant).
- QDRANT_URL / QDRANT_API_KEY: optional external Qdrant server and key.

## Tests

```bash
python -m unittest -v test_rag
```

No OpenAI key is needed. Tests cover chunking, PDF/HTML extraction, actual in-memory Qdrant retrieval and replacement with deterministic vectors, mocked answer generation, invalid citation rejection, no-evidence behavior and HTTP API contracts.

## Limitations / production considerations

This is an interview-ready prototype, not a production deployment. No authentication, authorization, tenant isolation, rate limiting or OCR is implemented. Do not expose the API publicly or ingest confidential material without appropriate controls. Document excerpts are sent to OpenAI for generation, and chunks are sent for embedding. Citation IDs are checked against retrieved chunks, but this does not prove every claim is supported. Retrieval thresholds require evaluation on representative data; there is no hybrid retrieval or reranking yet. The replacement operation is not transactional across failures; use versioned collections or an ingestion job for stronger guarantees.

## Original keyword-search example (preserved)

用 Python 和 FastAPI 把 PDF 搜尋函式做成網頁或其他程式可呼叫的後端服務。輸入「重置後多久能送指令？」，服務會回傳英文手冊原文和第幾頁。專案內附三頁虛構的 DEMO-01 手冊，執行只需要 Python 和這份 PDF。

## 在 GitHub Codespaces 執行

在專案首頁點 **Code → Codespaces → Create codespace on main**。在下方 Terminal 執行：

```bash
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

點 **Open in Browser**，或在 **Ports** 分頁開啟連接埠 **8000**。首頁會帶你到 `/docs`。展開 **POST /search**，按 **Try it out**，保留預填的問題或換一題，再按 **Execute**。本機啟動後可直接開啟 <http://127.0.0.1:8000/docs>。需要 Python 3.10 以上。

## 一次完整的請求

伺服器執行期間，開啟第二個終端機送出請求：

```bash
curl -sS http://127.0.0.1:8000/search \
  -H 'Content-Type: application/json' \
  -d '{"question":"重置後多久能送指令？"}'
```

HTTP 200 回傳內容：

```json
{
  "matches": [
    {
      "page": 2,
      "text": "After reset, wait at least 10 ms before sending the first command."
    }
  ]
}
```

- 查「供電電壓是多少？」會取得第 3 頁的原文。
- 查「時脈是多少？」會取得 HTTP 200 和 `{"matches":[]}`，代表搜尋執行完畢但手冊沒有匹配的原文。
- 傳入 `{}` 或空白問題會取得 HTTP 422，錯誤資訊在回應的 `detail` 欄位。

## 程式從哪裡開始讀？

1. [app.py](app.py) 定義 `POST /search`、輸入格式與輸出格式。FastAPI 將 JSON 轉成 `SearchRequest`，再呼叫 `search()`。
2. [pdf_lookup.py](pdf_lookup.py) 的 `find_evidence()` 逐頁讀取文字，把符合關鍵字的行和頁碼交回 API。`TERMS` 提供「重置」到 `reset` 等中英詞彙對照，其餘輸入採原文比對。
3. [demo_manual.pdf](demo_manual.pdf) 是回覆所引用的示範資料。打開第 2 頁就能核對上面的回答。

這一版練習的是 HTTP API、輸入驗證和關鍵字檢索。所有回傳的規格文字都直接來自 PDF，無須設定模型或 API 金鑰。
