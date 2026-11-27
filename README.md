# 晶片手冊搜尋 API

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
