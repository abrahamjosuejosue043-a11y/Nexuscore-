# Nexuscore AI

API central FastAPI com um agente central e três perfis especializados (Diretoria, Engenharia e Marketing), cadeia de provedores OpenAI → Groq → Gemini para conversas e análise multimodal, e persistência PostgreSQL via `DATABASE_URL` (com fallback para SQLite no desenvolvimento local). Os perfis compartilham memória registrada, contexto da conversa e uma fila auditável de tarefas. A delegação e a produção/revisão de entregas textuais elegíveis podem ocorrer automaticamente; alterações de código e ações externas continuam bloqueadas.

## Pesquisa externa

A pesquisa é executada por uma cadeia independente do chat: OpenAI Responses `web_search` → Gemini Interactions API com `google_search` → Tavily (opcional) → Brave Search (opcional) → Groq Browser Search (`openai/gpt-oss-120b`). O Nexuscore exige fontes HTTP(S) retornadas pelo provedor antes de marcar uma pesquisa como concluída. Se todos os provedores configurados falharem ou não retornarem fontes verificáveis, a pesquisa falha de forma explícita; o sistema não fabrica links nem apresenta uma resposta sem fontes como pesquisa concluída.

A integração Groq permanece disponível para conversação e como contingência final de pesquisa via Browser Search, recurso ainda documentado para `openai/gpt-oss-120b`. O produto Compound da Groq é separado dessa ferramenta e não é usado como dependência.

## Execução

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000
```

## Variáveis de ambiente

- `OPENAI_API_KEY`: chave para usar a OpenAI Responses API como provedor principal de raciocínio e análise de imagens, pesquisa externa e geração visual. A pesquisa externa tem cadeia própria e não depende apenas do provedor de chat.
- `GROQ_API_KEY`: chave do segundo provedor de linguagem e visão; usado como alternativa à OpenAI.
- `GEMINI_API_KEY`: chave do provedor Gemini para texto, imagens e pesquisa Google Grounding via Gemini Interactions API; também funciona como alternativa multimodal quando OpenAI e Groq falham.
- `GEMINI_CHAT_MODEL`: modelo Gemini para conversas e análise de imagens (padrão `gemini-3.8-flash`).
- `GEMINI_CHAT_FALLBACK_MODELS`: modelos Gemini alternativos separados por vírgula (padrão `gemini-3.5-flash-lite`).
- `GEMINI_CHAT_THINKING_LEVEL`: nível de pensamento Gemini para chat (`low`, `medium` ou `high`; padrão `high`).
- `OPENAI_MODEL`: modelo principal da OpenAI (padrão `gpt-6.2-astra`).
- `OPENAI_REASONING_EFFORT`: esforço de raciocínio da OpenAI (padrão `high`).
- `OPENAI_RESEARCH_MODEL`: modelo da OpenAI para pesquisa externa (padrão igual a `OPENAI_MODEL`). A pesquisa é opt-in por mensagem e pode gerar cobrança de uso da API do provedor selecionado.
- `GEMINI_RESEARCH_MODEL`: modelo Gemini para pesquisa externa com Google Search (padrão igual a `GEMINI_CHAT_MODEL` ou `gemini-3.8-flash`). Usa a chave `GEMINI_API_KEY` existente.
- `GEMINI_RESEARCH_FALLBACK_MODELS`: modelos Gemini alternativos separados por vírgula (padrão igual a `GEMINI_CHAT_FALLBACK_MODELS` ou `gemini-3.5-flash-lite`).
- `TAVILY_API_KEY`: chave opcional para ativar Tavily Search como fonte independente de pesquisa.
- `BRAVE_SEARCH_API_KEY`: chave opcional para ativar Brave Search como fonte independente de pesquisa.
- `OPENAI_IMAGE_MODEL`: modelo de imagem da OpenAI (padrão `gpt-image-2.5-sunburst`).
- `NEXUSCORE_IMAGE_PROVIDER`: provedor visual (`openai`, `gemini` ou `cloudflare`).
- `NEXUSCORE_IMAGE_GENERATION_ENABLED`: ativação explícita do gerador visual (padrão `false`). A geração OpenAI é cobrada conforme tokens de imagem, tamanho e qualidade; o painel mostra que o custo é variável antes de gerar.
- `ADMIN_TOKEN`: token forte para as rotas administrativas e criação/gestão de arquivos.
- `GROQ_MODEL`: modelo de texto (padrão `openai/gpt-oss-120b`).
- `GROQ_VISION_MODEL`: modelo multimodal para OCR e análise de imagens (padrão `qwen/qwen3.8-27b`).
- `GROQ_AGENT_TOOLS`: ferramentas nativas opcionais separadas por vírgula (`browser_search`, `code_interpreter`); vazio por padrão. Nesta etapa, só são enviadas ao modelo `openai/gpt-oss-120b` e não são usadas no fluxo de imagens.
- `DATABASE_URL`: conexão PostgreSQL; quando presente, seleciona PostgreSQL (use a URL pooled do Neon para o serviço web).
- `DATABASE_PATH`: caminho do SQLite quando `DATABASE_URL` não estiver configurada; padrão local `data/nexuscore.db`.
- `AI_REQUEST_TIMEOUT`: timeout de chamadas à IA em segundos (padrão 45).
- `MAX_INPUT_CHARS`: limite de texto de entrada (padrão 8000).
- `NEXUSCORE_AUTO_EXECUTION`: habilita/desabilita o executor textual automático (padrão `true`, desde que `GROQ_API_KEY` esteja configurada).
- `NEXUSCORE_MAX_TASKS_PER_DAY`: limite persistente de tentativas de execução automática por dia UTC (padrão 10; intervalo aceito de 1 a 100). Cada tarefa usa normalmente duas chamadas Groq e pode usar até quatro se precisar de uma correção e segunda revisão.
- `GITHUB_APP_ID`, `GITHUB_INSTALLATION_ID`, `GITHUB_APP_PRIVATE_KEY` e `GITHUB_REPOSITORY`: configuração opcional da GitHub App usada pela Engenharia. A chave privada deve ficar somente como segredo no Render; nunca no repositório ou no chat.

### GitHub da Engenharia — primeira fase (somente leitura)

Para ativar a leitura controlada do repositório:
1. Criar uma GitHub App e instalá-la somente no repositório Nexuscore pretendido.
2. Conceder apenas **Contents: Read-only**; manter Pull requests e Actions sem permissões. Metadata permanece na permissão padrão de leitura.
3. Guardar o App ID, o Installation ID, a chave privada PEM e o nome `owner/repository` nas quatro variáveis acima, no ambiente do serviço Render.
4. Consultar **Execução → GitHub da Engenharia** para verificar a conexão.

A API usa JWT da GitHub App para obter tokens temporários de instalação; o token não é persistido. A leitura é restrita a arquivos de código/documentação em pastas permitidas e a 128 KB por arquivo. Arquivos de segredo, credenciais, bancos locais e caminhos fora da lista são bloqueados. Nesta fase não há escrita, criação de branches/PRs, execução de código ou deploy. A proposta de alteração pode gerar um diff validado estruturalmente, limitado a `backend/`, `tests/`, `frontend/`, `main.py` e `README.md`. A prévia não é aplicada, não cria branch/PR e não executa código. A integração de escrita só será habilitada depois de existir execução isolada, revisão de segurança e aprovação específica das permissões adicionais.

### Engenharia — segunda fase: execução controlada de testes

O CI usa runners efêmeros hospedados pelo GitHub para compilar o projeto, executar a suíte automatizada e validar a sintaxe JavaScript. O workflow concede somente `contents: read`, desativa a persistência das credenciais do checkout, não injeta segredos da aplicação e limita cada execução a 10 minutos. Execuções concorrentes da mesma referência são canceladas para evitar consumo desnecessário.

Esse runner é uma etapa de validação, não um executor com acesso ao serviço Render, banco de produção ou credenciais. O ambiente hospedado ainda possui acesso de rede de saída; portanto, não deve receber segredos nem ser tratado como sandbox de rede isolada. Nenhuma alteração proposta é aplicada automaticamente ao repositório. A próxima fase deverá adicionar revisão de patch, aprovação explícita e somente então um fluxo controlado de branch/PR, mantendo deploy separado.


### Engenharia — terceira fase: registro e aprovação de propostas

Propostas de diff aprovadas pela validação estrutural são persistidas em engineering_proposals, com objetivo, resumo, diff, hashes dos arquivos de origem, testes sugeridos, riscos, modelo e estado. A API administrativa permite listar/consultar propostas e registrar uma única decisão da Diretoria (aprovar ou rejeitar). A decisão é atômica e fica registrada com responsável, observação e data.

A aprovação significa somente autorização para avançar à próxima etapa de preparação controlada. Ela **não** aplica o diff, não cria branch ou pull request, não executa código e não altera permissões da GitHub App. A aplicação de alterações continua bloqueada até existir um executor isolado, revalidação dos hashes de origem, revisão humana e fluxo separado de PR.

E-mail (opcional):
- SMTP: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`.
- IMAP: `IMAP_HOST`, `IMAP_PORT`, `IMAP_USER`, `IMAP_PASSWORD`, `IMAP_FOLDER`.
- `EMAIL_DESTINATARIO`: destinatário padrão opcional.

Persistência:
- Com `DATABASE_URL`, conversas, ideias, projetos, memórias compartilhadas, tarefas, e-mails e arquivos gerados são armazenados no PostgreSQL.
- Sem `DATABASE_URL`, o sistema usa SQLite local em `DATABASE_PATH`.
- Configurar `DATABASE_URL` não migra automaticamente dados do SQLite. Para uma transferência explícita, consulte `scripts/migrate_sqlite_to_postgres.py`; o destino precisa estar vazio e a origem deve estar acessível.
- O plano gratuito do provedor PostgreSQL tem limites de capacidade e não substitui uma estratégia independente de backup. Não contratar recursos pagos sem autorização.

## Rotas principais

- `GET /api/saude`: estado público da API.
- `GET /api/diagnostico`: diagnóstico protegido por `X-Admin-Token`.
- `GET /api/engenharia/github/status` e `GET /api/engenharia/github/arquivo?path=...`: status e leitura restrita do repositório, protegidos por `X-Admin-Token`.
- `POST /api/engenharia/diagnosticar`: diagnóstico técnico com até quatro arquivos autorizados do repositório, protegido por `X-Admin-Token`; somente leitura, sem executar testes ou alterar código.
- `POST /api/engenharia/propor-alteracao`: gera e valida uma prévia de diff com até quatro arquivos autorizados; não grava no GitHub, não cria branch/PR e não executa testes.
- `POST /api/chat`: conversa e análise multimodal de até três imagens via cadeia OpenAI → Groq → Gemini; possui limite básico de 20 solicitações por IP em janela móvel de 60 segundos por processo.
- `GET /api/conversas`: lista de conversas protegida; `GET/PATCH /api/conversas/{id}` abre e renomeia uma conversa.
- `GET/POST/DELETE /api/memoria`: memória compartilhada protegida; DELETE arquiva sem remover fisicamente.
- `GET/POST/PATCH /api/tarefas`: fila de tarefas por departamento, protegida.
- `GET/POST /api/ideias`: banco de ideias.
- `GET/POST/PATCH /api/projetos`: registros e status de projetos.
- `GET /api/projetos/{id}/progresso`: cálculo ponderado do progresso de um projeto aprovado, protegido por `X-Admin-Token`.
- `POST /api/tarefas/{id}/validar`: registra a validação da Diretoria para uma tarefa em revisão.
- `GET /api/arquivos`: lista de arquivos gerados.
- `POST /api/arquivos/gerar`: cria DOCX, PDF, Markdown, TXT, CSV ou JSON via Groq.
- `GET /api/arquivos/{id}/download`: baixa um arquivo gerado.
- `POST /api/email/enviar`, `POST /api/email/analisar`, `GET /api/email/receber`: operações de e-mail protegidas por token.

## Progresso híbrido de projetos

- O progresso é calculado sob demanda a partir das tarefas vinculadas ao projeto, dos pesos persistidos das tarefas e dos pesos departamentais (quando configurados).
- Tarefas canceladas são excluídas do denominador; tarefas em revisão não contam como concluídas.
- Para tarefas vinculadas a projetos, o envio para revisão exige evidências no campo de resultado. A conclusão exige registro de validação da Diretoria no histórico auditável.
- O percentual calculado não é duplicado em uma coluna de projeto; a API calcula o valor a partir dos registros atuais.
- O executor interno do serviço Render pode produzir entregas textuais para Diretoria, Marketing e Nexuscore, com segunda revisão por IA e no máximo uma rodada de correção. O resultado é registrado no histórico da tarefa.
- Tarefas de Engenharia que exigem alterar código/repositório e ações externas (envio, publicação, pagamento, deploy, credenciais etc.) são bloqueadas; não se deve interpretar uma tarefa bloqueada como executada.
- O executor contabiliza tentativas em eventos persistentes e respeita um limite diário UTC configurável. O resumo protegido `GET /api/execucao/resumo` mostra fila, tentativas do dia, limite e capacidade restante.
- O executor reutiliza a integração Groq já configurada; cada tentativa pode gerar consumo do provedor. O limite diário reduz, mas não elimina, esse consumo.

## Deploy no Render

- Runtime: Python.
- Build command: `pip install -r requirements.txt`.
- Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`.
- Configure as variáveis de ambiente no painel do Render.
- Configure `DATABASE_URL` no ambiente do Render para usar o PostgreSQL externo. Confirme o motor e a conectividade em Conexões > Diagnóstico detalhado. Não publique nem envie a URL ou a senha do banco.

O envio SMTP depende das credenciais do provedor de e-mail. O recebimento IMAP está disponível sob demanda pela rota protegida; leitura automática em segundo plano e processamento de anexos ainda não fazem parte desta etapa. Não configure segredos no GitHub nem os envie pelo chat.


## Recursos móveis (versão 1.3.0)

- Interface responsiva para celular e notebook.
- Ditado por voz usando SpeechRecognition quando o navegador oferecer suporte.
- Leitura das respostas com a síntese de voz do dispositivo; Diretoria, Engenharia, Marketing e o agente central usam perfis de voz distintos. As vozes disponíveis e a naturalidade dependem das vozes instaladas no Android ou computador.
- Ações de galeria e câmera pelo seletor de mídia do Android. A compilação APK declara permissões de câmera, microfone e imagens.
- Até três imagens por mensagem, normalizadas no aparelho para JPEG antes do envio e analisadas pelo modelo visual da Groq.
- Raciocínio avançado configurado no modelo principal e no modelo visual.
- Análise de imagens, OCR e interpretação visual via Groq. A API Groq não oferece geração de imagens; nenhum provedor externo foi adicionado.

A interface web é servida pelo Render e pode atualizar sem reinstalar o invólucro Android. Alterações em permissões nativas exigem uma nova compilação e instalação do APK. A Groq é o provedor atual de linguagem, raciocínio e análise visual. As ferramentas nativas de pesquisa na web e execução de código podem ser habilitadas com `GROQ_AGENT_TOOLS`; ficam desativadas por padrão e dependem da disponibilidade/limites do provedor. Geração de imagens não está disponível pela API Groq.


## Geração visual controlada (fundação)

O Nexuscore possui um adaptador opcional para geração de imagens pela Gemini API. A integração permanece **desativada por padrão** e não faz chamadas nem gera custos sem ativação explícita.

Variáveis de ambiente:
- `GEMINI_API_KEY`: chave da Gemini API (nunca inserir em conversas ou no repositório).
- `NEXUSCORE_IMAGE_GENERATION_ENABLED`: deve ser `true` para habilitar chamadas; padrão `false`.
- `GEMINI_IMAGE_MODEL`: modelo de imagem; padrão `gemini-3.1-flash-image`.

O Estúdio visual exige sessão administrativa, gera uma imagem por clique em resolução 1K e registra o resultado na tabela de arquivos já existente. A estimativa de referência é cerca de US$ 0,067 por imagem 1K no preço público consultado; o valor real pode variar. Nenhuma variável é configurada automaticamente no Render.

Referências oficiais:
- https://ai.google.dev/gemini-api/docs/image-generation
- https://ai.google.dev/gemini-api/docs/pricing

A etapa atual implementa a fundação e o Estúdio visual manual. A geração automática dentro das respostas do chat, com associação persistente entre conversa, projeto e imagem, será uma etapa posterior, após validar este fluxo controlado.


## Fábrica de Produtos — primeira capacidade

A rota administrativa `POST /api/fabrica/planejar` transforma uma ideia em um blueprint de produto estruturado e validado, persistido na tabela de arquivos como JSON. O documento contém visão geral, problema, usuários, proposta de valor, tipo e descrição do protótipo, fluxos principais, módulos, MVP, evoluções, critérios de aceitação, riscos, dependências, premissas, plano de validação e próximas etapas.

Exemplo de corpo:
```json
{
  "ideia": "Criar um simulador de estratégias de trading com carteira fictícia, custos, risco e histórico.",
  "projeto_id": 12
}
```

A resposta inclui o identificador do artefato e a rota de download. A etapa gera uma especificação persistida; **não gera código, não executa protótipos, não conecta corretoras e não envia ordens**. A próxima capacidade será transformar blueprints aprovados em protótipos executáveis em ambiente isolado, com testes e evidências. Não habilitar infraestrutura paga nem serviços externos sem autorização explícita.


## Dropshipping multi-loja — Amara Lar (OS #03)

A automação fica em `dropshipping/`. Os comandos abaixo devem ser executados na raiz do repositório, com o ambiente virtual ativado.

### Variáveis de ambiente

Obrigatórias para execução real contra a Nuvemshop:
- `NUVEMSHOP_AMARA_LAR_STORE_ID`: identificador numérico oficial da loja Amara Lar retornado/confirmado pela API Nuvemshop. **Não** preencher com `theme_installation_id=15112234`.
- `theme_installation_id=15112234` é apenas referência da instalação do tema da Amara Lar; está registrada em `dropshipping/config/stores.json` e não substitui o `store_id` da API.
- `NUVEMSHOP_AMARA_LAR_TOKEN`: token privado da API Nuvemshop. Nunca registrar em logs ou versionar.
- `NUVEMSHOP_USER_AGENT`: identificação do aplicativo e contato, exigida pela API Nuvemshop.
- `DROPSHIPPING_DATABASE_URL`: URL PostgreSQL, se for usar PostgreSQL. Se ausente, usa SQLite local.
- `INPUT_CSV_PATH`: caminho do CSV de entrada, padrão `dropshipping/config/input.csv`, ou `GOOGLE_SHEETS_CSV_URL` para uma exportação CSV legível.

Câmbio e frete:
- `ALIEXPRESS_AMARA_LAR_USD_BRL_RATE` ou `ALIEXPRESS_USD_BRL_RATE`: taxa USD/BRL quando o item vier em USD. Não há taxa inferida automaticamente.
- `ALIEXPRESS_AMARA_LAR_EUR_BRL_RATE` ou `ALIEXPRESS_EUR_BRL_RATE`: taxa EUR/BRL quando o item vier em EUR.
- `ALIEXPRESS_AMARA_LAR_SHIPPING_BRL` ou `ALIEXPRESS_SHIPPING_BRL`: fallback explícito de frete em BRL. Valor zero significa frete declarado como zero; não significa frete desconhecido.
- As taxas e o fallback também podem ser definidos em `dropshipping/config/stores.json`. Uma moeda sem taxa válida bloqueia a precificação.

Opcionais:
- `DROPSHIPPING_SQLITE_PATH`: arquivo SQLite, padrão `data/dropshipping.db`.
- `DROPSHIPPING_STORES_FILE`: caminho alternativo do JSON multi-loja.
- `DEFAULT_STORE_SLUG`: loja padrão da fila, padrão `amara-lar`.
- `ALIEXPRESS_PRODUCT_URL_TEMPLATE`: template para resolver IDs numéricos, padrão oficial de item AliExpress.
- `POLL_INTERVAL_SECONDS`, `MAX_ITEMS_PER_CYCLE`, `AUDIT_INTERVAL_SECONDS`, `MAX_AUDIT_ITEMS_PER_CYCLE`: parâmetros do worker contínuo.
- `PRICE_CHANGE_TOLERANCE`: tolerância de auditoria de preço.
- `LOG_LEVEL`: nível de log.

### Comandos de operação

Instalar dependências e executar a suíte:
```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Diagnóstico seguro (cria/verifica as tabelas e não exibe segredos):
```bash
python -m dropshipping.preflight --store amara-lar
```

Dry-run com URL real (faz leitura pública do AliExpress, sem escrita na Nuvemshop nem alteração da fila):
```bash
python -m dropshipping --dry-run --store amara-lar --url "https://www.aliexpress.com/item/PRODUCT_ID.html"
```

Dry-run com fixture JSON identificada explicitamente:
```bash
python -m dropshipping --dry-run --store amara-lar --fixture ./fixtures/aliexpress-product.json
```

Execução real limitada a um item:
```bash
python -m dropshipping --run-once --limit 1 --store amara-lar
```

A execução real requer credenciais válidas, banco acessível e item pendente com dados completos. A Amara Lar deve manter `publish_on_create=false`; o payload de criação envia `published: false`. O worker persiste o ID retornado e evento de auditoria após a criação. O Dry-Run imprime o payload pretendido, mas nunca chama a API de escrita. Estoque desconhecido permanece em zero, sem estimativa.

**Limitação de validação:** `--run-once --limit 1 --store amara-lar` restringe o processamento à loja selecionada. O comando de preflight valida formato/presença das credenciais, não autentica uma chamada de escrita na Nuvemshop. O `theme_installation_id` é metadado de tema, não identificador de loja.
