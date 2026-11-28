import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from rag import Chunk, Hit, RAGService, QdrantStore, load_chunks, split_text
from rag_api import get_service
from app import app
from fastapi.testclient import TestClient


class RagTests(unittest.TestCase):
    def test_chunks_and_overlap(self):
        self.assertEqual(list(split_text("abcdefghij", 4, 1)), ["abcd", "defg", "ghij"])
        self.assertEqual(list(split_text("  ")), [])
        with self.assertRaises(ValueError):
            list(split_text("abc", 3, 3))

    def test_documents(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "manual.html"
            p.write_text("<head>hidden</head><p>Reset 10 ms.</p><script>ignore</script>", encoding="utf-8")
            chunks = load_chunks(p)
            self.assertEqual(chunks[0].text, "Reset 10 ms.")
            self.assertEqual(chunks, load_chunks(p))
            self.assertIsNone(chunks[0].page)
        pdf = Path(__file__).with_name("demo_manual.pdf")
        self.assertTrue(any(c.page == 2 and "10 ms" in c.text for c in load_chunks(pdf)))

    def test_real_qdrant_retrieval_and_replacement(self):
        from qdrant_client import QdrantClient
        db = QdrantStore(QdrantClient(":memory:"), dimension=2, collection="test")
        first = Chunk("b16b1616-0000-4000-8000-000000000001", "a", 1, "reset")
        second = Chunk("b16b1616-0000-4000-8000-000000000002", "b", 1, "voltage")
        updated = Chunk("b16b1616-0000-4000-8000-000000000003", "a", 2, "new reset")
        try:
            db.replace([first], [[1.0, 0.0]])
            db.replace([second], [[0.0, 1.0]])
            self.assertEqual(db.search([1.0, 0.0])[0].id, first.id)
            db.replace([updated], [[1.0, 0.0]])
            self.assertEqual([h.id for h in db.search([1.0, 0.0])], [updated.id])
            self.assertEqual(db.search([0.0, 1.0])[0].id, second.id)
        finally:
            db.close()

    def service(self, hits, response):
        store, embedder, generator = Mock(), Mock(), Mock()
        store.search.return_value = hits
        embedder.embed.return_value = [[1.0, 0.0]]
        generator.generate.return_value = response
        return RAGService(store, embedder, generator), generator

    def test_answer_with_citation(self):
        hit = Hit("source-id", "manual.pdf", 2, "Wait 10 ms.", 0.9)
        service, generator = self.service([hit], {"answerable": True, "answer": "10 ms", "citations": ["source-id"]})
        result = service.ask("Reset?")
        self.assertTrue(result["answerable"])
        self.assertEqual(result["sources"][0]["page"], 2)
        generator.generate.assert_called_once_with("Reset?", [hit])

    def test_reject_invented_citation(self):
        hit = Hit("source-id", "manual.pdf", 2, "Wait 10 ms.", 0.9)
        service, _ = self.service([hit], {"answerable": True, "answer": "10 ms", "citations": ["fake"]})
        self.assertFalse(service.ask("Reset?")["answerable"])

    def test_no_hits_skips_generation(self):
        service, generator = self.service([], {})
        self.assertFalse(service.ask("Unknown?")["answerable"])
        generator.generate.assert_not_called()

    def test_api_contract(self):
        hit = Hit("source-id", "manual.pdf", 2, "Wait 10 ms.", 0.9)
        service, _ = self.service([hit], {"answerable": True, "answer": "10 ms", "citations": ["source-id"]})
        app.dependency_overrides[get_service] = lambda: service
        try:
            with TestClient(app) as client:
                self.assertEqual(client.get("/healthz").status_code, 200)
                self.assertEqual(client.post("/search", json={"question": "重置"}).status_code, 200)
                self.assertEqual(client.post("/rag/search", json={"question": "Reset?"}).json()["matches"][0]["page"], 2)
                self.assertTrue(client.post("/rag/ask", json={"question": "Reset?"}).json()["answerable"])
                self.assertEqual(client.post("/rag/ask", json={"question": " "}).status_code, 422)
                self.assertEqual(client.post("/rag/search", json={"question": "x", "top_k": 100}).status_code, 422)
        finally:
            app.dependency_overrides.clear()


if __name__ == "__main__":
    unittest.main()
