"""End-to-end browser export test against the real FastAPI app; synthetic data only."""
import json
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parent


class ReviewExportBrowserTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            cls.port = sock.getsockname()[1]
        config = uvicorn.Config(
            "app:app", host="127.0.0.1", port=cls.port,
            log_level="error", lifespan="off",
        )
        cls.server = uvicorn.Server(config)
        cls.thread = threading.Thread(target=cls.server.run, daemon=True)
        cls.thread.start()
        deadline = time.time() + 10
        while time.time() < deadline:
            if cls.server.started:
                break
            if not cls.thread.is_alive():
                raise RuntimeError("FastAPI encerrou antes de iniciar")
            time.sleep(0.05)
        if not cls.server.started:
            cls.server.should_exit = True
            raise RuntimeError("FastAPI não iniciou no prazo de 10 segundos")
        cls.url = f"http://127.0.0.1:{cls.port}/"

    @classmethod
    def tearDownClass(cls):
        cls.server.should_exit = True
        cls.thread.join(timeout=5)

    async def test_url_capture_requires_authorization_before_api_request(self):
        from playwright.async_api import async_playwright

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            try:
                page = await browser.new_page()
                requests = []
                async def capture_route(route):
                    requests.append(route.request.post_data_json)
                    await route.fulfill(status=200, content_type="application/json", body=json.dumps({
                        "title": "A Tua Palavra", "artist": "Larissa Pires",
                        "key": "D", "composition": "Autoria sintética",
                        "body": "D       A\\nTexto de teste", "reviewed": False,
                        "source_url": "https://example.org/authorized-fixture"
                    }))
                await page.route("**/api/capture", capture_route)
                await page.goto(self.url, wait_until="domcontentloaded")
                await page.locator("#link").fill("https://example.org/authorized-fixture")

                await page.locator("#capture").click()
                self.assertEqual(requests, [])
                self.assertIn("Confirme que tem autorização", await page.locator("#status").inner_text())

                await page.locator("#consent").check()
                await page.locator("#capture").click()
                self.assertEqual(len(requests), 1)
                self.assertEqual(requests[0]["url"], "https://example.org/authorized-fixture")
                self.assertIs(requests[0]["authorized"], True)
                # The click handler awaits fetch asynchronously; wait for the UI update
                # rather than assuming the browser click waits for the promise chain.
                await page.wait_for_function(
                    "() => document.querySelector('#title').value === 'A Tua Palavra'"
                )
                self.assertEqual(await page.locator("#title").input_value(), "A Tua Palavra")
                self.assertFalse(await page.locator("#reviewed").is_checked())
            finally:
                await browser.close()

    async def test_reviewed_form_exports_valid_json_and_preserves_chord_spacing(self):
        from playwright.async_api import async_playwright

        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            try:
                context = await browser.new_context(accept_downloads=True)
                page = await context.new_page()
                page_errors = []
                page.on("pageerror", lambda error: page_errors.append(str(error)))
                await page.goto(self.url, wait_until="domcontentloaded")

                # Exercise the real FastAPI normalization endpoint; no external site is contacted.
                async with page.expect_response(
                    lambda response: response.url.endswith("/api/normalize")
                ) as pending_response:
                    await page.locator("#link").fill(
                        "Confira https://example.org/share/old-item"
                    )
                    await page.locator("#normalize").click()
                response = await pending_response.value
                self.assertEqual(response.status, 200)
                normalized = await response.json()
                self.assertEqual(
                    normalized["url"], "https://example.org/share/old-item"
                )
                self.assertEqual(
                    await page.locator("#link").input_value(),
                    "https://example.org/share/old-item",
                )
                self.assertIn("Link normalizado", await page.locator("#status").inner_text())

                # Selecting a new image clears the source URL held by the page.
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
                self.assertEqual(page_errors, [])
                await context.close()
            finally:
                await browser.close()


if __name__ == "__main__":
    unittest.main()
