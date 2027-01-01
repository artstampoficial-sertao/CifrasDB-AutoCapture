"""Núcleo independente do motor OCR; conteúdo autorizado somente."""
import re
from statistics import median
from urllib.parse import urlsplit


def shared_url(text):
    urls = re.findall(r'https?://[^\s<>"]+', text)
    if len(urls) != 1:
        raise ValueError("Compartilhe exatamente uma URL HTTP(S)")
    url = urls[0].rstrip(".,;)")
    p = urlsplit(url)
    if not p.hostname or p.username or p.password:
        raise ValueError("URL inválida")
    return url


def spatial_lines(words):
    """Reconstrói linhas monoespaçadas de caixas OCR (x,y,w,h,text)."""
    words = [w for w in words if w["text"].strip() and w["w"] > 0 and w["h"] > 0]
    if not words:
        return []
    pitch = median(w["w"] / len(w["text"]) for w in words)
    tolerance = median(w["h"] for w in words) * 0.45
    origin = min(w["x"] for w in words)
    rows = []
    for w in sorted(words, key=lambda w: w["y"] + w["h"] / 2):
        cy = w["y"] + w["h"] / 2
        if not rows or abs(cy - rows[-1][0]) > tolerance:
            rows.append((cy, []))
        rows[-1][1].append(w)
    result = []
    for _, row in rows:
        line = ""
        for w in sorted(row, key=lambda w: w["x"]):
            col = round((w["x"] - origin) / pitch)
            line += " " * max(int(bool(line)), col - len(line)) + w["text"]
        result.append(line)
    return result


def _clean_metadata(value):
    """Normaliza espaços em campos de metadados, sem tocar no alinhamento da cifra."""
    return re.sub(r"\s+", " ", value).strip()


def parse_lines(lines, title="", artist=""):
    key = ""
    composition = ""
    body = []
    for line in lines:
        header = re.match(r"^\s*(T[ií]tulo|Artista)\s*:\s*(.+)$", line, re.I)
        if header and not any(s.strip() for s in body):
            value = _clean_metadata(header.group(2))
            if header.group(1).lower() == "artista":
                artist = artist or value
            else:
                title = title or value
            continue
        m = re.match(r"^\s*Tom\s*:\s*(.*)$", line, re.I)
        if m:
            key = _clean_metadata(m.group(1))
            continue
        m = re.match(r"^\s*Composi[cç][aã]o\s*:\s*(.*)$", line, re.I)
        if m:
            composition = _clean_metadata(m.group(1))
            break
        body.append(line)
    return dict(title=title, artist=artist, key=key, composition=composition,
                body="\n".join(body), reviewed=False)
