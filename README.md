# CifrasDB-AutoCapture
Importador inteligente de cifras por URL, captura visual e OCR.

## v0.3 — escopo
Captura individual autorizada, interface HTML, FastAPI, Playwright e OCR espacial local. Reconhecer título, artista, tom, alinhamento de acordes e marcador Composição; revisar e exportar JSON. Não contornar bloqueios. Não alterar o CifrasDB original nem implementar lote.

## Validação
Usar fixtures sintéticas para testes de OCR e alinhamento. A Tua Palavra — Larissa Pires é referência de metadados, não de conteúdo a copiar. Diagnosticar falhas de OCR Android e interpretar links compartilhados.

## Estado
API e interface de envio de imagem implementadas; captura automática por URL e validação integral pendentes.

## Executar localmente

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```
Instale Tesseract e o idioma português (`tesseract-ocr-por` no Ubuntu). Abra http://127.0.0.1:8000 e consulte `/api/diagnostics`. No Android, localhost aponta para o próprio celular: utilize um servidor acessível e protegido, não exponha a API diretamente à internet.

## Testes

```sh
python -m unittest discover -v
```

### Diagnóstico no Android
Abra a interface pelo endereço HTTP(S) do servidor, não como arquivo HTML local. Verifique `/api/diagnostics` no mesmo endereço antes de enviar uma imagem. O OCR é executado no servidor, não no navegador do celular.

### Metadados e revisão
O OCR reconhece cabeçalhos explícitos `Título:` e `Artista:` antes do corpo da cifra. Os valores informados manualmente têm prioridade. Confira o tom, os espaços dos acordes e o marcador `Composição:` antes de exportar. A captura por URL ainda não está disponível na API.
