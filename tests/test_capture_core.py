import pytest
from capture_core import shared_url, spatial_lines, parse_lines

def test_android_share():
    assert shared_url("A Tua Palavra — Larissa Pires\nhttps://example.org/song") == "https://example.org/song"

@pytest.mark.parametrize("text", ["sem link", "https://example.org/a https://example.org/b", "https://user:pass@example.org/a"])
def test_invalid_share(text):
    with pytest.raises(ValueError):
        shared_url(text)

def test_spatial_alignment():
    words = [
        dict(text="C", x=0, y=0, w=10, h=12),
        dict(text="G", x=60, y=0, w=10, h=12),
        dict(text="Texto", x=0, y=24, w=50, h=12),
        dict(text="novo", x=60, y=24, w=40, h=12),
    ]
    assert spatial_lines(words) == ["C     G", "Texto novo"]

def test_composition_boundary():
    result = parse_lines(["Tom: C", "C     G", "Texto novo", "Composição: Autor fictício", "Publicidade"], "A Tua Palavra", "Larissa Pires")
    assert result == dict(title="A Tua Palavra", artist="Larissa Pires", key="C", composition="Autor fictício", body="C     G\nTexto novo", reviewed=False)
