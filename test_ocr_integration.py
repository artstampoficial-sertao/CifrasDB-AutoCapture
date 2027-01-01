"""Integração OCR real com fixture sintética; não usa conteúdo de terceiros."""
import shutil
import unittest

from PIL import Image, ImageDraw, ImageFont

from ocr_local import diagnostics, recognize


class SyntheticOCRIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.status = diagnostics()

    def test_real_tesseract_reads_synthetic_song_metadata(self):
        if not self.status["ready"]:
            self.skipTest(self.status.get("reason", "Tesseract português indisponível"))

        image = Image.new("RGB", (1800, 620), "white")
        draw = ImageDraw.Draw(image)
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
        if not __import__("os").path.exists(font_path):
            self.skipTest("Fonte monoespaçada DejaVu não disponível")
        font = ImageFont.truetype(font_path, 42)
        lines = [
            "Título: A Tua Palavra",
            "Artista: Larissa Pires",
            "Tom: D",
            "D                 A",
            "Linha de teste autorizada",
            "Composição: Autoria fictícia",
        ]
        y = 35
        for line in lines:
            draw.text((35, y), line, fill="black", font=font)
            y += 88

        import io
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        result = recognize(buffer.getvalue())

        self.assertEqual(result["title"], "A Tua Palavra")
        self.assertEqual(result["artist"], "Larissa Pires")
        self.assertEqual(result["key"], "D")
        self.assertEqual(result["composition"], "Autoria fictícia")
        self.assertIn("Linha de teste autorizada", " ".join(result["body"].split()))
        self.assertGreater(result["ocr_words"], 8)
        self.assertFalse(result["reviewed"])


if __name__ == "__main__":
    unittest.main()
