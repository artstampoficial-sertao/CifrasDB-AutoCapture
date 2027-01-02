"""Casos sintéticos adicionais para metadados e links compartilhados."""
import unittest

from capture_core import parse_lines, shared_url, spatial_lines


class MetadataAndSharedLinkTests(unittest.TestCase):
    def test_explicit_headers_are_used_when_manual_values_are_empty(self):
        result = parse_lines([
            "Título: A Tua Palavra",
            "Artista: Larissa Pires",
            "Tom: D",
            "D             A",
            "Texto fictício para teste",
            "Composição: Autoria de teste",
        ])
        self.assertEqual(result["title"], "A Tua Palavra")
        self.assertEqual(result["artist"], "Larissa Pires")
        self.assertEqual(result["key"], "D")
        self.assertEqual(result["composition"], "Autoria de teste")
        self.assertIn("D", result["body"])
        self.assertFalse(result["reviewed"])

    def test_ocr_metadata_collapses_duplicate_spaces_only_in_headers(self):
        result = parse_lines([
            "Título: A Tua  Palavra",
            "Artista: Larissa  Pires",
            "Tom:  D",
            "D       A",
            "Linha     com   alinhamento",
        ])
        self.assertEqual(result["title"], "A Tua Palavra")
        self.assertEqual(result["artist"], "Larissa Pires")
        self.assertEqual(result["key"], "D")
        self.assertEqual(result["body"], "D       A\nLinha     com   alinhamento")

    def test_manual_metadata_has_priority_over_ocr_headers(self):
        result = parse_lines(
            ["Título: Texto OCR", "Artista: Pessoa OCR", "Tom: G"],
            title="Título revisado", artist="Artista revisado",
        )
        self.assertEqual(result["title"], "Título revisado")
        self.assertEqual(result["artist"], "Artista revisado")

    def test_composition_marker_is_not_included_in_body(self):
        result = parse_lines(["Linha sintética", "Composição: Nome fictício", "Rodapé"])
        self.assertEqual(result["body"], "Linha sintética")
        self.assertEqual(result["composition"], "Nome fictício")

    def test_shared_link_keeps_query_and_fragment(self):
        url = "https://example.org/share/abc?view=full#lyrics"
        self.assertEqual(shared_url("Confira " + url), url)

    def test_shared_link_trims_sentence_punctuation(self):
        self.assertEqual(
            shared_url("https://example.org/share/abc)."),
            "https://example.org/share/abc",
        )

    def test_shared_link_preserves_balanced_parentheses(self):
        url = "https://example.org/song(part-1)"
        self.assertEqual(shared_url("Ouça: " + url + "."), url)

    def test_shared_link_trims_unmatched_closing_delimiters(self):
        self.assertEqual(
            shared_url("Link: https://example.org/a(b)]},"),
            "https://example.org/a(b)",
        )

    def test_shared_link_rejects_malformed_port_and_credentials(self):
        for value in ("https://example.org:bad/song",
                      "https://user:pass@example.org/song"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    shared_url(value)

    def test_rejects_non_url_shared_text(self):
        with self.assertRaises(ValueError):
            shared_url("Somente texto, sem endereço")


    def test_spatial_rows_do_not_chain_across_vertical_drift(self):
        boxes = [
            {"x": 0, "y": 0, "w": 10, "h": 12, "text": "C"},
            {"x": 60, "y": 4, "w": 10, "h": 12, "text": "G"},
            {"x": 0, "y": 8, "w": 40, "h": 12, "text": "Verso"},
        ]
        lines = spatial_lines(boxes)
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "C     G")
        self.assertEqual(lines[1], "Verso")

    def test_spatial_lines_preserve_chord_and_lyric_columns(self):
        boxes = [
            {"x": 0, "y": 0, "w": 10, "h": 12, "text": "D"},
            {"x": 80, "y": 0, "w": 10, "h": 12, "text": "A"},
            {"x": 0, "y": 22, "w": 50, "h": 12, "text": "Linha"},
            {"x": 80, "y": 22, "w": 40, "h": 12, "text": "teste"},
        ]
        lines = spatial_lines(boxes)
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "D       A")
        self.assertEqual(lines[1], "Linha   teste")


if __name__ == "__main__":
    unittest.main()
