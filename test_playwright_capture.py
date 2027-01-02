"""Real Chromium-to-OCR integration against a local synthetic fixture only."""
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import io

from ocr_local import diagnostics, recognize
from url_capture import capture_page


ROOT = Path(__file__).parent / "tests" / "fixtures"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


class ChromiumCaptureIntegrationTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            lambda *args, **kwargs: QuietHandler(
                *args, directory=str(ROOT), **kwargs
            ),
        )
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/capture.html"
        cls.ocr_ready = diagnostics()["ready"]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    async def test_rejects_page_over_pixel_limit_before_screenshot(self):
        try:
            from playwright.async_api import async_playwright
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(headless=True)
                await browser.close()
        except Exception as exc:
            self.skipTest(f"Chromium indisponível neste ambiente: {exc}")

        oversized_url = self.url.replace("capture.html", "oversized.html")
        with patch("url_capture.validate_public_url", side_effect=lambda value: value):
            with self.assertRaisesRegex(ValueError, "25 megapixels"):
                await capture_page(oversized_url)

    async def test_real_chromium_screenshot_flows_into_local_ocr(self):
        try:
            from playwright.async_api import async_playwright
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(headless=True)
                await browser.close()
        except Exception as exc:
            self.skipTest(f"Chromium indisponível neste ambiente: {exc}")

        # The override is test-scoped: production URL validation remains unchanged.
        with patch("url_capture.validate_public_url", side_effect=lambda value: value):
            png, final_url = await capture_page(self.url)

        self.assertEqual(final_url, self.url)
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
        with Image.open(io.BytesIO(png)) as image:
            self.assertGreater(image.width, 500)
            self.assertGreater(image.height, 200)

        if not self.ocr_ready:
            self.skipTest("Tesseract com idioma português indisponível")
        result = recognize(png)
        self.assertEqual(result["title"], "A Tua Palavra")
        self.assertEqual(result["artist"], "Larissa Pires")
        self.assertEqual(result["key"], "D")
        self.assertEqual(result["composition"], "Autoria fictícia")
        self.assertIn("Texto sintético autorizado", " ".join(result["body"].split()))
        self.assertFalse(result["reviewed"])


if __name__ == "__main__":
    unittest.main()
