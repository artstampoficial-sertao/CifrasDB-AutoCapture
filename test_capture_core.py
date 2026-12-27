import unittest
from capture_core import shared_url, spatial_lines, parse_lines

class CaptureTests(unittest.TestCase):
    def test_shared(self):
        self.assertEqual(shared_url("Veja: https://example.org/cifra"), "https://example.org/cifra")
    def test_multiple(self):
        with self.assertRaises(ValueError):
            shared_url("https://example.org https://example.net")
    def test_alignment(self):
        def box(x,y,t):
            return dict(x=x,y=y,w=len(t)*10,h=12,text=t)
        self.assertEqual(spatial_lines([box(0,0,"C"),box(60,0,"G"),box(0,20,"Linha"),box(60,20,"teste")]), ["C     G","Linha teste"])
    def test_metadata(self):
        result = parse_lines(["Tom: D","D     A","Texto sintético","Composição: Autor fictício","Rodapé"],"A Tua Palavra","Larissa Pires")
        self.assertEqual(result["key"],"D")
        self.assertEqual(result["composition"],"Autor fictício")
        self.assertEqual(result["body"],"D     A\nTexto sintético")
        self.assertFalse(result["reviewed"])
    def test_empty(self):
        self.assertEqual(spatial_lines([]), [])

if __name__ == "__main__":
    unittest.main()
