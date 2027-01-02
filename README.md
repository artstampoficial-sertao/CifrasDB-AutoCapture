# CifrasDB-AutoCapture
Importador inteligente de cifras por URL, captura visual e OCR.

## v0.3 — escopo
Captura individual autorizada, interface HTML, FastAPI, Playwright e OCR espacial local. Reconhecer título, artista, tom, alinhamento de acordes e marcador Composição; revisar e exportar JSON. Não contornar bloqueios. Não alterar o CifrasDB original nem implementar lote.

## Validação
Usar fixtures sintéticas para testes de OCR e alinhamento. A Tua Palavra — Larissa Pires é referência de metadados, não de conteúdo a copiar. Diagnosticar falhas de OCR Android e interpretar links compartilhados.

## Estado
API e interface de envio de imagem implementadas; captura individual por URL adicionada. A suíte inclui testes unitários e uma fixture PNG sintética que executa o Tesseract local para verificar título, artista, tom, marcador Composição e texto do corpo. A captura de sites externos e o teste em aparelho Android ainda dependem de validação no ambiente de implantação.

## Executar localmente

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Instale Tesseract e o idioma português (`tesseract-ocr-por` no Ubuntu). Abra http://127.0.0.1:8000 e consulte `/api/diagnostics`.

## Testes

```sh
python -m unittest discover -v
python -m pytest -q
```

A fixture OCR é gerada durante o teste e usa somente texto sintético. A execução exige Tesseract com idioma `por`; sem essa dependência, o teste é ignorado com diagnóstico explícito.

### Diagnóstico no Android
Abra a interface pelo endereço HTTP(S) do servidor, não como arquivo HTML local. Verifique `/api/diagnostics` no mesmo endereço antes de enviar uma imagem. O OCR é executado no servidor, não no navegador do celular. No Android, o diagnóstico informa navegador, origem, contexto seguro, disponibilidade da API e motor OCR. `localhost`/ `127.0.0.1` aponta para o próprio celular: abra a página pelo IP/nome do computador servidor na mesma rede. Se a chamada falhar antes de receber uma resposta HTTP, a interface agora informa falha de conexão e orienta a conferir IP, porta, Wi-Fi e processo FastAPI. Respostas não JSON também são identificadas separadamente. Se a API responder mas a captura falhar, confirme conectividade entre os dispositivos e liberação da porta do FastAPI. Não exponha a API diretamente à internet.

### Metadados e revisão
O OCR reconhece cabeçalhos explícitos `Título:` e `Artista:` antes do corpo da cifra. Os valores informados manualmente têm prioridade. Confira o tom, os espaços dos acordes e o marcador `Composição:` antes de exportar.

## Captura individual por URL
A interface oferece **Capturar página autorizada** e a API `POST /api/capture` com JSON `{"url":"https://...","title":"","artist":"","authorized":true}`. A API exige `authorized: true` no servidor e responde HTTP 403 quando a confirmação não é enviada; a caixa da interface não é a única barreira do fluxo. O servidor usa Playwright/Chromium para abrir uma página pública, captura a página renderizada e envia o PNG ao OCR local. Links compartilhados que redirecionam para uma página pública podem funcionar; o endereço final fica em `source_url`.

A captura não autentica, não resolve CAPTCHA, não remove paywall e não tenta contornar bloqueios. Endereços locais/privados, credenciais embutidas e esquemas diferentes de HTTP(S) são rejeitados. Use somente páginas e imagens para as quais você tenha autorização.

**Segurança de implantação:** a validação DNS e o bloqueio de requisições do navegador reduzem riscos, mas não substituem isolamento de rede/egress no sistema operacional ou contêiner. Não exponha este endpoint a URLs arbitrárias na internet sem essa camada adicional.

### Teste real de captura Chromium → OCR
O teste `test_playwright_capture.py` inicia um servidor HTTP local com `tests/fixtures/capture.html`, abre a fixture no Chromium real, valida o PNG e encaminha a captura ao Tesseract local. A validação de URL é substituída somente dentro desse teste para permitir o loopback da fixture; o código de produção continua rejeitando endereços privados. A fixture usa apenas metadados e texto sintéticos. O teste pode ser ignorado se Chromium ou Tesseract/idioma `por` não estiverem disponíveis no ambiente.

### Teste de revisão → exportação JSON no Chromium
O teste `test_export_flow.py` serve a interface HTML em HTTP local, abre-a no Chromium, preenche metadados e uma cifra sintética com espaçamento intencional, marca a revisão e captura o download `cifra.json`. Em seguida valida o JSON, o estado `reviewed=true`, os metadados e a preservação literal dos espaços entre acordes. Também simula uma URL compartilhada previamente normalizada e seleciona uma imagem nova: o teste garante que a exportação não herde incorretamente o `source_url` antigo. Não acessa sites externos. O teste pode ser ignorado se Chromium não estiver instalado.

### Limite de upload OCR
O endpoint `POST /api/ocr` lê o corpo em fluxo e interrompe a requisição ao ultrapassar 15 MB, respondendo HTTP 413 antes de chamar o Tesseract. O teste de regressão envia 15.000.001 bytes sintéticos e verifica tanto o status quanto a ausência de chamada ao OCR.
