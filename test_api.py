"""Testes de contrato HTTP da API local; sem acesso à internet."""
import unittest

from fastapi.testclient import TestClient

from app import app


class ApiContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_home_serves_html_interface(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("CifrasDB AutoCapture", response.text)
        self.assertIn("Capturar página autorizada", response.text)

    def test_diagnostics_reports_server_ocr_state(self):
        response = self.client.get("/api/diagnostics")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["engine"], "server-tesseract")
        self.assertIsInstance(payload["ready"], bool)
        self.assertIn("languages", payload)
        self.assertIn("reason", payload)

    def test_normalize_accepts_one_shared_link(self):
        response = self.client.post(
            "/api/normalize",
            json={"text": "Veja: https://example.org/cifra?share=abc."},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["url"],
                         "https://example.org/cifra?share=abc")

    def test_normalize_rejects_multiple_links(self):
        response = self.client.post(
            "/api/normalize",
            json={"text": "https://example.org/a https://example.net/b"},
        )
        self.assertEqual(response.status_code, 400)


    def test_capture_rejects_localhost_before_launching_browser(self):
        response = self.client.post(
            "/api/capture",
            json={"url": "http://127.0.0.1:8000/"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("não público", response.json()["detail"])

    def test_capture_rejects_missing_url(self):
        response = self.client.post("/api/capture", json={})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
