import unittest
from url_capture import validate_public_url

class URLCaptureValidationTests(unittest.TestCase):
    def test_rejects_non_http_scheme(self):
        with self.assertRaises(ValueError):
            validate_public_url("file:///etc/passwd")

    def test_rejects_localhost(self):
        with self.assertRaises(ValueError):
            validate_public_url("http://localhost:8000/")

    def test_rejects_credentials(self):
        with self.assertRaises(ValueError):
            validate_public_url("https://user:pass@example.org/page")

if __name__ == "__main__":
    unittest.main()
