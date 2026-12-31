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


def test_explicit_headers():
    result = parse_lines(["Título: A Tua Palavra", "Artista: Larissa Pires", "Tom: D", "D     A", "Texto sintético", "Composição: Autor fictício", "Rodapé"])
    assert result["title"] == "A Tua Palavra"
    assert result["artist"] == "Larissa Pires"
    assert result["body"] == "D     A\nTexto sintético"
    assert result["key"] == "D"
    assert result["composition"] == "Autor fictício"
    assert not result["reviewed"]

def test_manual_metadata_priority():
    result = parse_lines(["Título: OCR", "Artista: OCR", "C", "Texto sintético"], "Manual", "Artista manual")
    assert (result["title"], result["artist"]) == ("Manual", "Artista manual")
    assert result["body"] == "C\nTexto sintético"
