"""OCR local para imagens autorizadas; sem serviços externos."""
import shutil
import subprocess
from capture_core import spatial_lines, parse_lines

def diagnostics():
    binary = shutil.which("tesseract")
    if not binary:
        return {"ready": False, "reason": "Tesseract não instalado no servidor", "languages": []}
    try:
        result = subprocess.run([binary, "--list-langs"], capture_output=True, text=True, timeout=10, check=True)
        languages = result.stdout.splitlines()[1:]
        return {"ready": "por" in languages, "languages": languages,
                "reason": "" if "por" in languages else "Instale o idioma por no servidor"}
    except (OSError, subprocess.SubprocessError) as exc:
        return {"ready": False, "reason": str(exc), "languages": []}

def recognize(image_bytes, title="", artist=""):
    import io
    from PIL import Image, ImageOps
    import pytesseract
    status = diagnostics()
    if not status["ready"]:
        raise RuntimeError(status["reason"])
    if len(image_bytes) > 15_000_000:
        raise ValueError("Imagem excede 15 MB")
    with Image.open(io.BytesIO(image_bytes)) as source:
        if source.width * source.height > 25_000_000:
            raise ValueError("Imagem excede 25 megapixels")
        image = ImageOps.exif_transpose(source).convert("RGB")
    data = pytesseract.image_to_data(image, lang="por", config="--psm 6",
                                     output_type=pytesseract.Output.DICT, timeout=30)
    words = []
    for i, token in enumerate(data["text"]):
        if token.strip() and float(data["conf"][i]) >= 0:
            words.append(dict(text=token, x=data["left"][i], y=data["top"][i],
                              w=data["width"][i], h=data["height"][i]))
    if not words:
        raise ValueError("Nenhum texto reconhecido; tente uma imagem nítida e sem cortes")
    result = parse_lines(spatial_lines(words), title, artist)
    result["ocr_words"] = len(words)
    return result
