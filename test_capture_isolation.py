"""Regression tests for browser isolation settings; no external network access."""
import unittest
from unittest.mock import patch

from url_capture import capture_page


class _Response:
    status = 200


class _Page:
    url = "https://example.org/fixture"

    async def goto(self, *_args, **_kwargs):
        return _Response()

    async def wait_for_timeout(self, *_args):
        return None

    async def evaluate(self, *_args):
        return {"width": 800, "height": 600}

    async def screenshot(self, **_kwargs):
        return b"synthetic-png"


class _Context:
    def __init__(self):
        self.options = None

    async def route(self, *_args):
        return None

    async def new_page(self):
        return _Page()


class _Browser:
    def __init__(self):
        self.context = _Context()

    async def new_context(self, **kwargs):
        self.context.options = kwargs
        return self.context

    async def close(self):
        return None


class _Chromium:
    def __init__(self):
        self.browser = _Browser()

    async def launch(self, **_kwargs):
        return self.browser


class _Playwright:
    def __init__(self):
        self.chromium = _Chromium()


class _Manager:
    async def __aenter__(self):
        self.playwright = _Playwright()
        return self.playwright

    async def __aexit__(self, *_args):
        return None


class CaptureIsolationTests(unittest.IsolatedAsyncioTestCase):
    async def test_service_workers_are_blocked_for_url_capture(self):
        manager = _Manager()
        with patch("playwright.async_api.async_playwright", return_value=manager), \
             patch("url_capture.validate_public_url", side_effect=lambda value: value):
            png, final_url = await capture_page("https://example.org/fixture")

        self.assertEqual(png, b"synthetic-png")
        self.assertEqual(final_url, "https://example.org/fixture")
        self.assertEqual(
            manager.playwright.chromium.browser.context.options["service_workers"],
            "block",
        )


if __name__ == "__main__":
    unittest.main()
