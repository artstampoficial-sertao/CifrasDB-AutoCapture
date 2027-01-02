"""Testes sintéticos de validação de URL; não acessam a rede."""
import socket
import unittest
from unittest.mock import patch

from url_capture import validate_public_url


def dns_answer(ip):
    return (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip, 443))


class URLCaptureValidationTests(unittest.TestCase):
    @patch("url_capture.socket.getaddrinfo",
           return_value=[dns_answer("93.184.216.34")])
    def test_accepts_public_https_host(self, _dns):
        self.assertEqual(validate_public_url("https://example.org/song"),
                         "https://example.org/song")

    @patch("url_capture.socket.getaddrinfo",
           return_value=[dns_answer("127.0.0.1")])
    def test_rejects_loopback_resolution(self, _dns):
        with self.assertRaisesRegex(ValueError, "não público"):
            validate_public_url("https://example.org/")

    @patch("url_capture.socket.getaddrinfo",
           return_value=[dns_answer("10.0.0.8")])
    def test_rejects_private_resolution(self, _dns):
        with self.assertRaisesRegex(ValueError, "não público"):
            validate_public_url("https://example.org/")

    @patch("url_capture.socket.getaddrinfo",
           return_value=[dns_answer("169.254.10.2")])
    def test_rejects_link_local_resolution(self, _dns):
        with self.assertRaisesRegex(ValueError, "não público"):
            validate_public_url("https://example.org/")

    def test_rejects_localhost_without_dns(self):
        with self.assertRaisesRegex(ValueError, "locais"):
            validate_public_url("http://localhost:8000/")

    def test_rejects_credentials(self):
        with self.assertRaisesRegex(ValueError, "pública válida"):
            validate_public_url("https://user:pass@example.org/")

    def test_rejects_non_http_scheme(self):
        with self.assertRaisesRegex(ValueError, "HTTP"):
            validate_public_url("file:///etc/passwd")


    def test_rejects_out_of_range_port_as_bad_url(self):
        with self.assertRaisesRegex(ValueError, "URL HTTP"):
            validate_public_url("https://example.org:99999/song")

    def test_rejects_malformed_ipv6_authority_as_bad_url(self):
        with self.assertRaisesRegex(ValueError, "URL HTTP"):
            validate_public_url("https://[2001:db8::1/song")

    @patch("url_capture.socket.getaddrinfo",
           return_value=[dns_answer("93.184.216.34"),
                         dns_answer("192.168.1.4")])
    def test_rejects_mixed_public_and_private_dns_answers(self, _dns):
        with self.assertRaisesRegex(ValueError, "não público"):
            validate_public_url("https://example.org/")


if __name__ == "__main__":
    unittest.main()
