import unittest
from capture_core import shared_url, spatial_lines, parse_lines


class CaptureTests(unittest.TestCase):
    def test_shared(self):
        self.assertEqual(shared_url("Veja: https://example.org/cifra"), "https://example.org/cifra")

    def test_shared_strips_sentence_punctuation_but_keeps_query_and_fragment(self):
        self.assertEqual(
            shared_url("Confira (https://example.org/cifra?id=7#verso)."),
            "https://example.org/cifra?id=7#verso",
        )

    def test_shared_preserves_balanced_parentheses_in_path(self):
        self.assertEqual(
            shared_url("https://example.org/cifra(ao-vivo)"),
            "https://example.org/cifra(ao-vivo)",
        )

    def test_shared_rejects_multiple(self):
        with self.assertRaises(ValueError):
            shared_url("https://example.org https://example.net")

    def test_shared_rejects_credentials(self):
        with self.assertRaisesRegex(ValueError, "URL inválida"):
            shared_url("https://user:secret@example.org/cifra")

    def test_alignment(self):
        def box(x, y, t):
            return dict(x=x, y=y, w=len(t) * 10, h=12, text=t)
        self.assertEqual(
            spatial_lines([
                box(0, 0, "C"), box(60, 0, "G"),
                box(0, 20, "Linha"), box(60, 20, "teste"),
            ]),
            ["C     G", "Linha teste"],
        )

    def test_alignment_with_proportional_word_widths(self):
        words = [
            dict(x=0, y=0, w=18, h=12, text="Am"),
            dict(x=80, y=0, w=10, h=12, text="G"),
            dict(x=0, y=24, w=65, h=12, text="Worship"),
            dict(x=80, y=24, w=10, h=12, text="D"),
        ]
        lines = spatial_lines(words)
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("Am"))
        self.assertTrue(lines[0].endswith("G"))
        self.assertTrue(lines[1].startswith("Worship"))
        self.assertTrue(lines[1].endswith("D"))


    def test_chords_share_pixel_anchored_columns_across_proportional_lines(self):
        words = [
            dict(x=0, y=0, w=18, h=12, text="Am"),
            dict(x=80, y=0, w=10, h=12, text="G"),
            dict(x=0, y=24, w=65, h=12, text="Worship"),
            dict(x=80, y=24, w=10, h=12, text="D"),
        ]
        lines = spatial_lines(words)
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0].index("G"), lines[1].index("D"))

    def test_link_normalization_keeps_nested_parentheses_and_query(self):
        value = "Link: (https://example.org/cifra(ao-vivo)?ref=7#parte-2)."
        self.assertEqual(
            shared_url(value),
            "https://example.org/cifra(ao-vivo)?ref=7#parte-2",
        )

    def test_vertical_drift_does_not_merge_distinct_rows(self):
        words = [
            dict(x=0, y=0, w=10, h=12, text="C"),
            dict(x=0, y=4, w=10, h=12, text="G"),
            dict(x=0, y=20, w=10, h=12, text="Am"),
        ]
        self.assertEqual(len(spatial_lines(words)), 2)

    def test_metadata(self):
        result = parse_lines(
            ["Tom: D", "D     A", "Texto sintético",
             "Composição: Autor fictício", "Rodapé"],
            "A Tua Palavra", "Larissa Pires",
        )
        self.assertEqual(result["key"], "D")
        self.assertEqual(result["composition"], "Autor fictício")
        self.assertEqual(result["body"], "D     A\nTexto sintético")
        self.assertFalse(result["reviewed"])

    def test_empty(self):
        self.assertEqual(spatial_lines([]), [])


if __name__ == "__main__":
    unittest.main()
