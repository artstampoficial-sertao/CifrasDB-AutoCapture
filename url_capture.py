"""Captura visual de uma única página pública, sem contornar autenticação ou bloqueios."""
import ipaddress
import socket
from urllib.parse import urlsplit

MAX_BYTES = 15_000_000
MAX_PIXELS = 25_000_000

def validate_public_url(value: str) -> str:
    try:
        p = urlsplit(value.strip())
        port = p.port  # Também valida portas malformadas ou fora do intervalo.
    except ValueError as exc:
        raise ValueError("Informe uma URL HTTP(S) pública válida") from exc
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise ValueError("Informe uma URL HTTP(S) pública válida")
    host = p.hostname.rstrip(".").lower()
    if host in {"localhost", "localhost.localdomain"} or host.endswith(".localhost"):
        raise ValueError("Endereços locais não são permitidos")
    try:
        addresses = {ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(host, port or (443 if p.scheme == "https" else 80), type=socket.SOCK_STREAM)}
    except OSError as exc:
        raise ValueError("Não foi possível resolver o endereço público") from exc
    if not addresses or any(not addr.is_global for addr in addresses):
        raise ValueError("A URL resolve para endereço não público")
    return value.strip()

async def capture_page(url: str) -> tuple[bytes, str]:
    """Retorna screenshot PNG e URL final. Playwright deve estar instalado."""
    try:
        from playwright.async_api import async_playwright, Error as PlaywrightError
    except ImportError as exc:
        raise RuntimeError("Playwright não está instalado no servidor; instale as dependências do projeto") from exc
    url = validate_public_url(url)
    async with async_playwright() as p:
        browser = None
        try:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={"width": 1440, "height": 1200},
                device_scale_factor=1,
                java_script_enabled=True,
                accept_downloads=False,
                service_workers="block",
            )
            async def guard(route):
                try:
                    validate_public_url(route.request.url)
                    await route.continue_()
                except ValueError:
                    await route.abort("blockedbyclient")
            await context.route("**/*", guard)
            page = await context.new_page()
            response = await page.goto(url, wait_until="domcontentloaded", timeout=20000)
            if response is None or response.status >= 400:
                raise ValueError("A página não respondeu com sucesso; verifique o link e a autorização")
            await page.wait_for_timeout(1200)
            final_url = validate_public_url(page.url)
            dimensions = await page.evaluate("""() => ({
                width: Math.max(document.documentElement.scrollWidth, document.body?.scrollWidth || 0),
                height: Math.max(document.documentElement.scrollHeight, document.body?.scrollHeight || 0)
            })""")
            if dimensions["width"] * dimensions["height"] > MAX_PIXELS:
                raise ValueError("Página excede 25 megapixels; reduza o conteúdo antes da captura")
            png = await page.screenshot(full_page=True, type="png", timeout=15000)
            if len(png) > MAX_BYTES:
                raise ValueError("Captura excede 15 MB; reduza o conteúdo da página")
            return png, final_url
        except PlaywrightError as exc:
            raise RuntimeError("Falha na captura Playwright; confirme que Chromium foi instalado") from exc
        finally:
            if browser is not None:
                await browser.close()
