# Dropshipping multi-loja — AliExpress → Nuvemshop

Base inicial de ingestão, fila persistente e coleta de dados públicos estruturados de produtos. Nesta fase **não publica produtos na Nuvemshop** e não contorna CAPTCHA, login, bloqueios ou controles anti-bot. Quando a página não expõe dados, o item fica como `failed` com motivo legível; conecte uma API autorizada do fornecedor para cobertura robusta.

## Estrutura

- `config/stores.json`: regras comerciais por loja (margem, desconto PIX, arredondamento e origem).
- `settings.py`: carrega configurações e resolve nomes de variáveis secretas.
- `database.py`: fila persistente SQLite local ou PostgreSQL via `DATABASE_URL`.
- `input_queue.py`: lê CSV local e exportação CSV do Google Sheets; evita duplicidade por loja + origem + link/ID.
- `collector.py`: coleta título, preço, imagens, variações e disponibilidade via JSON-LD/Open Graph.
- `pricing.py`: calcula preço de venda e preço PIX.
- `worker.py`: ciclo contínuo, isolamento de falhas por item e logs.

## Entrada CSV

Cabeçalhos aceitos: `url` ou `link` ou `product_id`; opcional `store_slug`. Exemplo:

```csv
store_slug,url
amara-lar,https://www.aliexpress.com/item/1005000000000000.html
```

Para Google Sheets, defina `GOOGLE_SHEETS_CSV_URL` com a URL de exportação CSV. A planilha precisa estar acessível para leitura pelo serviço. A leitura é repetida, mas entradas já registradas não são duplicadas. Itens concluídos ou com falha permanecem registrados; falhas não são repetidas automaticamente. Itens que ficaram em `processing` por mais de 30 minutos são devolvidos a `pending` na inicialização do worker.

## Executar localmente

```bash
cp dropshipping/.env.example .env
pip install -r requirements.txt
python -m dropshipping.worker
```

Coloque o CSV em `dropshipping/config/input.csv` (ou ajuste `INPUT_CSV_PATH`). Para persistência no Render, configure `DROPSHIPPING_DATABASE_URL` apontando para um PostgreSQL dedicado a este serviço. Não reutilize `DATABASE_URL` de outro aplicativo sem confirmar que o banco é exclusivo e apropriado. Sem PostgreSQL, SQLite só é adequado para desenvolvimento ou disco persistente.

## Render Background Worker

Crie um serviço do tipo **Background Worker**, ligado ao mesmo repositório e branch, com:

- Root Directory: vazio (raiz do repositório)
- Build Command: `pip install -r requirements.txt`
- Start Command: `python -m dropshipping.worker`
- Environment: `DATABASE_URL`, `DEFAULT_STORE_SLUG`, `POLL_INTERVAL_SECONDS`, `MAX_ITEMS_PER_CYCLE`, `GOOGLE_SHEETS_CSV_URL` (opcional) e as variáveis de credenciais por loja.

Use um PostgreSQL dedicado a este serviço; não reutilize banco de outro aplicativo nem copie/publice a senha. Worker não precisa de porta HTTP. Não altere o serviço web existente.

## Limitações deliberadas da coleta

O AliExpress pode servir páginas dinâmicas, exigir sessão ou bloquear automação. O coletor não simula navegador nem burla essas barreiras. Se o HTML não contiver JSON-LD ou metadados suficientes, o registro será marcado como falha. Para tentar novamente após corrigir a causa, será necessário disponibilizar uma rotina administrativa de retry (ainda não implementada) ou re-enfileirar o item com controle explícito. Preços em moeda estrangeira não são convertidos nem usados no cálculo de preço final nesta versão.
