"""API local; execute com uvicorn app:app."""
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from pathlib import Path
from ocr_local import diagnostics, recognize
from capture_core import shared_url
from PIL import UnidentifiedImageError

app = FastAPI(title="CifrasDB AutoCapture", version="0.3.0")

@app.get("/api/diagnostics")
def status():
    return {"engine": "server-tesseract", **diagnostics()}

@app.post("/api/normalize")
def normalize(payload: dict):
    try:
        return {"url": shared_url(str(payload.get("text", "")))}
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

@app.post("/api/ocr")
async def ocr(request: Request, title: str = "", artist: str = ""):
    from starlette.concurrency import run_in_threadpool
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > 15_000_000:
            raise HTTPException(413, "Imagem excede 15 MB")
    try:
        return await run_in_threadpool(recognize, bytes(data), title, artist)
    except (ValueError, UnidentifiedImageError) as exc:
        raise HTTPException(400, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc

@app.get("/", response_class=HTMLResponse)
def home():
    path = Path(__file__).with_name("index.html")
    return path.read_text(encoding="utf-8") if path.exists() else "<h1>AutoCapture</h1><a href='/docs'>API</a>"

@app.post("/api/capture")
async def capture(payload: dict):
    """Captura e reconhece uma única URL pública autorizada."""
    from starlette.concurrency import run_in_threadpool
    from url_capture import capture_page, validate_public_url
    if payload.get("authorized") is not True:
        raise HTTPException(403, "Confirme no servidor que tem autorização para processar este conteúdo")
    url = str(payload.get("url", "")).strip()
    title = str(payload.get("title", ""))[:200]
    artist = str(payload.get("artist", ""))[:200]
    try:
        validate_public_url(url)
        png, final_url = await capture_page(url)
        result = await run_in_threadpool(recognize, png, title, artist)
        result["source_url"] = final_url
        return result
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
