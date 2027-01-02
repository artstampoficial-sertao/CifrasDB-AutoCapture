"""Núcleo independente do motor OCR; conteúdo autorizado somente."""
import re
from statistics import median
from urllib.parse import urlsplit


def shared_url(text):
    """Extrai exatamente um link HTTP(S), removendo pontuação da frase."""
    urls = re.findall(r"https?://[^\s<>\"']+", text, flags=re.I)
    if len(urls) != 1:
        raise ValueError("Compartilhe exatamente uma URL HTTP(S)")
    url = urls[0].rstrip(".,;:!?")
    # Retira fechamentos excedentes da direita sem destruir pares internos.
    # Repete até estabilizar, pois a remoção de um delimitador pode expor outro.
    pairs = {")": "(", "]": "[", "}": "{"}
    changed = True
    while changed and url:
        changed = False
        closing = url[-1]
        opening = pairs.get(closing)
        if opening and url.count(closing) > url.count(opening):
            url = url[:-1]
            changed = True
    try:
        parsed = urlsplit(url)
        _ = parsed.port
    except ValueError as exc:
        raise ValueError("URL inválida") from exc
    if (parsed.scheme.lower() not in ("http", "https") or not parsed.hostname
            or parsed.username is not None or parsed.password is not None):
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
        # Compare with the row's median center, not the previous token.
        # This prevents gradual vertical drift from chaining adjacent lines.
        if not rows or abs(cy - median(rows[-1][0])) > tolerance:
            rows.append(([], []))
        rows[-1][0].append(cy)
        rows[-1][1].append(w)
    result = []
    for _, row in rows:
        line = ""
        cursor = 0
        for w in sorted(row, key=lambda w: w["x"]):
            # Anchor each token to its measured pixel coordinate. Recompute the
            # target column from the shared image origin instead of accumulating
            # estimated token widths, which drift with proportional fonts.
            col = max(0, round((w["x"] - origin) / pitch))
            spaces = max(0, col - cursor)
            if line and spaces == 0:
                spaces = 1
            line += " " * spaces + w["text"]
            cursor = max(col, cursor + spaces) + len(w["text"])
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
