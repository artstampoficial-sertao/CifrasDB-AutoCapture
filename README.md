# CifrasDB-AutoCapture
Importador inteligente de cifras por URL, captura visual e OCR.

## v0.3 — escopo
Captura individual autorizada, interface HTML, FastAPI, Playwright e OCR espacial local. Reconhecer título, artista, tom, alinhamento de acordes e marcador Composição; revisar e exportar JSON. Não contornar bloqueios. Não alterar o CifrasDB original nem implementar lote.

## Validação
Usar fixtures sintéticas para testes de OCR e alinhamento. A Tua Palavra — Larissa Pires é referência de metadados, não de conteúdo a copiar. Diagnosticar falhas de OCR Android e interpretar links compartilhados.

## Estado
API e interface de envio de imagem implementadas; captura individual por URL adicionada nesta rodada. Validação integrada em ambiente com Chromium/Tesseract ainda pendente.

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
O OCR reconhece cabeçalhos explícitos `Título:` e `Artista:` antes do corpo da cifra. Os valores informados manualmente têm prioridade. Confira o tom, os espaços dos acordes e o marcador `Composição:` antes de exportar. A captura por URL está disponível em `POST /api/capture`; revise manualmente o resultado antes de exportar.

## Captura individual por URL (v0.3)
A interface agora oferece **Capturar página autorizada** e a API `POST /api/capture` com JSON `{"url":"https://...","title":"","artist":""}`. O servidor usa Playwright/Chromium para abrir uma página pública, captura a página renderizada e envia o PNG ao OCR local. Links compartilhados que redirecionam para uma página pública podem funcionar; o endereço final fica em `source_url`.

A captura não autentica, não resolve CAPTCHA, não remove paywall e não tenta contornar bloqueios. Endereços locais/privados, credenciais embutidas e esquemas diferentes de HTTP(S) são rejeitados. Recursos que não passam pela validação pública são bloqueados. Use somente páginas e imagens para as quais você tenha autorização.

No Android, abra a interface pelo IP/nome do servidor na mesma rede (ou por HTTPS em hospedagem protegida); não use `localhost` no celular para alcançar outro equipamento. Se `/api/diagnostics` indicar Tesseract ausente ou idioma `por` indisponível, instale-os **no servidor**. A captura por URL também exige Chromium instalado com `python -m playwright install chromium`.

Execute a suíte com:
```sh
python -m unittest discover -v
```
Os testes de validação de URL são sintéticos e não acessam sites externos. A captura real exige ambiente com Chromium, Tesseract e conectividade pública; não é simulada pelos testes unitários.
