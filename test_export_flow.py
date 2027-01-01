"""Browser-level export test using the real review form and synthetic values only."""
import json
import tempfile
import threading
import unittest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


class ReviewExportBrowserTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            lambda *args, **kwargs: QuietHandler(*args, directory=str(ROOT), **kwargs),
        )
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/index.html"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    async def test_reviewed_form_exports_valid_json_and_preserves_chord_spacing(self):
        from playwright.async_api import async_playwright

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            try:
                context = await browser.new_context(accept_downloads=True)
                page = await context.new_page()
                await page.goto(self.url, wait_until="domcontentloaded")

                # Exercise the successful normalization path without contacting an external site.
                async def mock_normalize(route):
                    await route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps({"url": "https://example.org/share/old-item"}),
                    )

                await page.route("**/api/normalize", mock_normalize)
                await page.locator("#link").fill("Confira https://example.org/share/old-item")
                await page.locator("#normalize").click()
                self.assertEqual(
                    await page.locator("#link").input_value(),
                    "Confira https://example.org/share/old-item",
                )
                self.assertIn("Link normalizado", await page.locator("#status").inner_text())

                # Selecting a new image must clear that previously normalized source.
                await page.locator("#file").set_input_files({
                    "name": "synthetic-placeholder.png",
                    "mimeType": "image/png",
                    "buffer": b"synthetic-only",
                })

                await page.locator("#title").fill("A Tua Palavra")
                await page.locator("#artist").fill("Larissa Pires")
                await page.locator("#key").fill("D")
                await page.locator("#composition").fill("Autoria fictícia")
                body = "D                 A\nTexto sintético autorizado.\nG                 D"
                await page.locator("#body").fill(body)
                await page.locator("#reviewed").check()

                async with page.expect_download() as pending:
                    await page.locator("#export").click()
                download = await pending.value
                self.assertEqual(download.suggested_filename, "cifra.json")

                with tempfile.TemporaryDirectory() as tmp:
                    target = Path(tmp) / "cifra.json"
                    await download.save_as(str(target))
                    payload = json.loads(target.read_text(encoding="utf-8"))

                self.assertEqual(payload["title"], "A Tua Palavra")
                self.assertEqual(payload["artist"], "Larissa Pires")
                self.assertEqual(payload["key"], "D")
                self.assertEqual(payload["composition"], "Autoria fictícia")
                self.assertEqual(payload["body"], body)
                self.assertTrue(payload["reviewed"])
                self.assertEqual(payload["source_url"], "")
                await context.close()
            finally:
                await browser.close()


if __name__ == "__main__":
    unittest.main()
