"""Testes de contrato HTTP da API local; sem acesso à internet."""
import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app import app


class ApiContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_home_serves_html_interface_and_android_help(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("CifrasDB AutoCapture", response.text)
        self.assertIn("Capturar página autorizada", response.text)
        self.assertIn("autorização para processar este conteúdo (link ou imagem)", response.text)
        self.assertIn("Confirme que tem autorização para processar o conteúdo deste link", response.text)
        self.assertIn("localhost/127.0.0.1 no Android aponta para o próprio celular", response.text)
        self.assertIn("API FastAPI: acessível", response.text)
        self.assertIn("Idiomas Tesseract:", response.text)
        self.assertIn("Android detectado", response.text)
        self.assertIn("Contexto seguro:", response.text)
        self.assertIn("idioma português (por) no servidor", response.text)
        self.assertIn("Motor OCR:", response.text)
        self.assertIn("lines.join('\\n')", response.text)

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

    def test_ocr_rejects_payload_over_15mb_before_recognition(self):
        oversized = b"x" * (15_000_001)
        with patch("app.recognize") as mock_ocr:
            response = self.client.post(
                "/api/ocr",
                content=oversized,
                headers={"content-type": "application/octet-stream"},
            )
        self.assertEqual(response.status_code, 413)
        self.assertIn("15 MB", response.json()["detail"])
        mock_ocr.assert_not_called()

    def test_capture_rejects_localhost_before_launching_browser(self):
        response = self.client.post(
            "/api/capture",
            json={"url": "http://127.0.0.1:8000/", "authorized": True},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("não público", response.json()["detail"])

    def test_capture_rejects_missing_url(self):
        response = self.client.post("/api/capture", json={"authorized": True})
        self.assertEqual(response.status_code, 400)

    def test_capture_requires_server_side_authorization(self):
        response = self.client.post(
            "/api/capture", json={"url": "https://example.org/fixture"}
        )
        self.assertEqual(response.status_code, 403)
        self.assertIn("autorização", response.json()["detail"].lower())

    @patch("url_capture.validate_public_url", return_value="https://example.org/fixture")
    @patch("url_capture.capture_page", new_callable=AsyncMock,
           return_value=(b"synthetic-png", "https://example.org/fixture"))
    @patch("app.recognize", return_value={
        "title": "A Tua Palavra", "artist": "Larissa Pires", "key": "D",
        "composition": "Autoria sintética", "body": "D     A\\nTexto sintético",
        "reviewed": False, "ocr_words": 12,
    })
    def test_capture_runs_single_page_through_ocr_and_returns_source(
        self, mock_ocr, mock_capture, _validate
    ):
        response = self.client.post("/api/capture", json={
            "url": "https://example.org/fixture",
            "title": "A Tua Palavra",
            "artist": "Larissa Pires",
            "authorized": True,
        })
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["title"], "A Tua Palavra")
        self.assertEqual(payload["artist"], "Larissa Pires")
        self.assertEqual(payload["key"], "D")
        self.assertEqual(payload["source_url"], "https://example.org/fixture")
        self.assertFalse(payload["reviewed"])
        mock_capture.assert_awaited_once()
        mock_ocr.assert_called_once_with(
            b"synthetic-png", "A Tua Palavra", "Larissa Pires"
        )

    @patch("url_capture.validate_public_url", return_value="https://example.org/fixture")
    @patch("url_capture.capture_page", new_callable=AsyncMock,
           side_effect=RuntimeError("Chromium indisponível"))
    def test_capture_reports_browser_failure_without_fake_result(
        self, mock_capture, _validate
    ):
        response = self.client.post(
            "/api/capture", json={"url": "https://example.org/fixture", "authorized": True}
        )
        self.assertEqual(response.status_code, 503)
        self.assertIn("Chromium indisponível", response.json()["detail"])
        mock_capture.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
