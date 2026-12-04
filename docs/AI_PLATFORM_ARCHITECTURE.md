# Arquitetura de plataforma de IA — Nexuscore

Este documento registra a arquitetura de referência fornecida pelo usuário e como ela se aplica ao código atual. O objetivo é adotar componentes gratuitos e recursos já disponíveis, sem contratar serviços nem afirmar capacidades ainda não implementadas.

## 1. Núcleo de orquestração (referência: Verdi)

A plataforma deve ter uma única camada responsável por decidir qual modelo atende cada tarefa. A política já existente em `main.py` é: OpenAI → Groq → OpenRouter → Gemini, com rota multimodal dedicada para imagens. O fluxo de pesquisa externa é separado do fluxo de chat, para que uma falha de pesquisa automática não derrube a conversa.

Política incremental:
- tarefas curtas e de baixa latência podem usar o modelo rápido configurado;
- raciocínio complexo e geração estruturada usam o modelo principal com esforço apropriado;
- imagens usam a rota multimodal;
- pesquisa externa é executada pelo roteador de pesquisa, com fontes verificáveis;
- fallback registra provedor/modelo efetivamente utilizados.

## 2. Gateway LLM próprio

O módulo `backend/ai_gateway.py` passa a ser a fachada de entrada para a cadeia de provedores no chat central. Ele normaliza o resultado com Pydantic e registra latência, provedor, modelo, departamento, conversa e tamanho aproximado da entrada/saída.

O armazenamento de telemetria é persistente em PostgreSQL ou SQLite, usando `ai_usage_events`. A rota administrativa `GET /api/admin/ai-usage` exige o token administrativo e retorna agregados e eventos recentes.

Limite explícito: os adaptadores atuais não entregam contagem de tokens de forma consistente. Por isso, a primeira versão registra caracteres e latência; não inventa tokens nem custos. O registro não guarda prompts, respostas, imagens, chaves ou segredos.

## 3. Dados proprietários, contexto e RAG

O Nexuscore já possui:
- PostgreSQL/SQLite via `backend/storage.py`;
- histórico persistente de conversas;
- sessões e vínculo de conversas a projetos;
- memória compartilhada com categorias, departamento, escopo global/projeto e arquivamento;
- tarefas, planos e artefatos persistidos.

A memória compartilhada é recuperada automaticamente pelo orquestrador de todos os departamentos. A busca lexical agora consulta diretamente PostgreSQL ou SQLite, em vez de limitar candidatos aos 50 registros mais recentes. O ranqueador existente prioriza correspondências no título, aplica limite de contexto e respeita filtros de departamento e escopo global/projeto.

Limite explícito: a memória compartilhada usa RAG lexical, não embeddings. Nesta etapa, os artefatos salvos no banco também são indexados localmente: TXT, Markdown, JSON, CSV, DOCX e PDF. O texto extraído é limitado a 300 mil caracteres por arquivo; PDFs digitalizados sem camada de texto ficam vazios e exigem OCR, que não foi ativado nesta versão. Conversas antigas e anexos ainda não salvos como artefatos não são indexados. A busca usa SQL `LIKE` portátil, sem FTS5, extensão vetorial ou serviço externo.

Os documentos são recuperados automaticamente no chat central e nos departamentos, com limite de quatro trechos por pergunta. Artefatos vinculados a um projeto só aparecem no próprio projeto; artefatos sem vínculo são tratados como globais. Na inicialização, o Nexuscore indexa artefatos legados em segundo plano, em lotes de 50, até um limite de segurança de 2.000 por ciclo de inicialização; o processo não bloqueia o início do chat. A rota administrativa `POST /api/arquivos/indexar` permite continuar a indexação manualmente, e `GET /api/arquivos/buscar?q=...` permite verificar a recuperação. Os arquivos originais permanecem intactos e baixáveis, mesmo quando a extração não é suportada.

## 4. Guardrails e saídas estruturadas

O backend já usa Pydantic para validar entradas, limites, identificadores e payloads. A execução de ações é separada da conversa e exige autenticação administrativa para comandos explícitos de execução. Ações sensíveis — pagamentos, publicação, implantação, credenciais — devem continuar exigindo aprovação humana.

A camada de gateway valida o envelope de saída. Endpoints especializados devem continuar validando seus próprios esquemas de domínio antes de persistir ou executar qualquer resultado JSON.

## 5. Ferramentas e agentes

O Nexuscore já tem configuração explícita de ferramentas nativas Groq em `backend/agent_tools.py`; por padrão, ficam desativadas e só são enviadas quando o modelo compatível e a variável `GROQ_AGENT_TOOLS` permitem. O código já contém rotas de pesquisa, leitura GitHub e fluxos especializados.

A existência de departamentos não significa, por si só, uma cadeia autônoma multiagente. A colaboração encadeada entre departamentos deve ser tratada como fluxo explícito de tarefas, com estado persistido, permissões, validação e trilha de auditoria.

## 6. Observabilidade e diagnóstico

A primeira camada de telemetria registra sucesso/falha, provedor, modelo, departamento, conversa, caracteres e latência. O endpoint administrativo apresenta o resumo sem conteúdo privado. Os logs não devem armazenar tokens, prompts completos, respostas completas ou imagens.

Próximas métricas possíveis sem custo adicional:
- taxa de sucesso por provedor/modelo;
- latência média e percentis;
- falhas por status e fallback;
- volume por departamento;
- comparação de caracteres de entrada/saída.

Tokens e custo real só devem ser exibidos quando cada adaptador fornecer metadados oficiais de uso e preço verificável.

## 7. Cache

Há uma estrutura de cache em memória no código, mas ela não deve ser tratada como cache de respostas validado. Respostas de chat dependem de histórico, projeto, memória, permissões e atualidade. Um cache seguro exige chave que inclua esses contextos, TTL, exclusão de dados privados e invalidação. Não foi ativado cache de respostas nesta etapa para evitar reutilizar conteúdo obsoleto ou de outra conversa.

## 8. Custos e dependências

Esta implementação não adiciona provedores, serviços pagos, banco externo, dependências novas nem recursos de hospedagem. Usa FastAPI, Pydantic e o PostgreSQL/SQLite já configurados. Os custos de chamadas a provedores continuam sujeitos às cotas e preços das contas já configuradas.
