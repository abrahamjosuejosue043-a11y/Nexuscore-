# Nexuscore — mapa técnico e auditoria operacional

Atualizado em 2026-11-30. Este documento descreve o código existente no branch `main` antes da evolução de experiência e pesquisa desta branch. Não representa capacidades futuras como se já estivessem implementadas.

## 1. Identidade e limites do produto

- **Roda Innova XR** é a organização e a marca que oferece soluções aos clientes.
- **Nexuscore** é a plataforma interna de inteligência, coordenação e produção.
- O Nexuscore deve funcionar como uma experiência conversacional central com ferramentas e departamentos especializados, e não como um conjunto de páginas independentes.
- A interface pode adotar padrões de interação conhecidos do ChatGPT, mas mantém identidade visual, código, marca e arquitetura próprios.
- O raciocínio privado do modelo não é exposto como cadeia de pensamento. A interface deve mostrar estados, decisões resumidas, fontes, ações, artefatos e verificações observáveis.

## 2. Topologia de execução

```text
Android / PWA / Browser
        |
        v
frontend/index.html (Render)       www/index.html (Capacitor)
        |                                  |
        +--------------- HTTP -------------+
                         |
                         v
                   main.py / FastAPI
                         |
       +-----------------+------------------+
       |                 |                  |
       v                 v                  v
  Chat Router       Research Router     API Operations
       |                 |                  |
       v                 v                  v
 OpenAI / Groq /      OpenAI Search      Storage layer
 Gemini               Gemini Search      PostgreSQL
       |              Tavily / Brave      SQLite local
       v
 Departments / Simulation / Image Generation / Engineering
       |
       v
 Validation, source checks, persistence, reports
```

**Deploy web:** Render Web Service, Python + Uvicorn, auto-deploy pela branch principal. O armazenamento de produção usa PostgreSQL quando `DATABASE_URL` está configurada.

**Aplicativo Android:** Capacitor 7, `webDir=www`. O conteúdo de `www/index.html` e o frontend publicado precisam permanecer sincronizados; alterações somente em `frontend/index.html` não atualizam automaticamente o pacote Android.

## 3. Inventário do código

| Área | Arquivo | Responsabilidade observada |
|---|---|---|
| API e roteamento | `main.py` | FastAPI, autenticação, chat, roteamento, integrações e endpoints |
| Persistência | `backend/storage.py` | PostgreSQL/SQLite, conversas, projetos, tarefas, memória e arquivos |
| Raciocínio principal | `backend/openai_provider.py` | Instruções centrais e payload Responses API |
| Visão/chat Gemini | `backend/gemini_provider.py` | Texto/imagens, recuperação e fallback por modelo |
| Pesquisa e fontes | `backend/research.py` | Extração de texto e normalização de citações |
| Pesquisa externa | `backend/research_providers.py` | Adaptadores independentes Google Search/Gemini, Tavily e Brave |
| Ferramentas de agente | `backend/agent_tools.py` | Configuração das ferramentas Groq |
| Coordenação | `backend/orquestrator.py` | Ponto inicial de orquestração |
| Simulação | `backend/simulation_department.py`, `backend/simulation_engine.py`, `backend/interactive_prototypes.py` | Planejamento, geração, validação e execução de protótipos |
| Imagens | `backend/image_generation.py` | Provedor e estado de geração visual |
| Engenharia | `backend/engineering.py`, `backend/engineering_patch.py`, `backend/engineering_visuals.py`, `backend/github_app.py` | Diagnóstico, propostas, diagramas e leitura GitHub |
| Marketing | `backend/marketing_artwork.py`, `backend/visual_prompt.py` | Briefs, campanhas e arte |
| Fábrica de produtos | `backend/product_factory.py` | Blueprint de produto e simuladores |
| Progresso | `backend/progress.py` | Cálculo de progresso e pesos |
| Entrada de voz | `speech-entry.js` | Integração de transcrição no wrapper mobile |
| Interface web | `frontend/index.html` | Workspace PWA e experiência web |
| Interface empacotada | `www/index.html` | Interface local do Capacitor |
| Identidade | `NEXUSCORE_IDENTITY.md` | Definição de identidade e comportamento |
| Roadmap | `ROADMAP_CEO_DASHBOARD_AND_DEPARTMENT_CHATS.md` | Painel executivo e conversas departamentais |

## 4. Ciclo de uma mensagem

1. A interface seleciona o tipo de conversa e envia texto, anexos, identificador de conversa e projeto.
2. `POST /api/chat` aplica limite de requisições, normaliza transcrição de voz, valida imagens e determina a intenção.
3. Pedidos explícitos de execução são separados de perguntas, análise e planejamento. A execução exige sessão administrativa.
4. Pedidos explícitos de protótipo são encaminhados ao Departamento de Simulação; o contexto anterior não deve contaminar uma nova aplicação.
5. Pedidos de pesquisa são encaminhados ao roteador de pesquisa, que só deve marcar a operação como concluída se houver fontes reais.
6. O provedor produz a resposta ou artefato. O sistema salva mensagens, atualiza contexto e devolve metadados de pesquisa/protótipo.
7. A interface mostra a resposta, as fontes, o estado de trabalho e os artefatos.

## 5. Provedores e política de recuperação

### Conversa e raciocínio
- OpenAI Responses API é o provedor principal.
- Groq é alternativa de texto/visão, sujeita aos limites e modelos disponíveis na conta.
- Gemini é alternativa multimodal e de simulação, com fallback entre modelos.
- HTTP 429 indica quota/limite; 401/403 indica chave ou permissão; 5xx indica falha temporária do provedor. Não devem ser tratados como o mesmo erro.

### Pesquisa externa
- OpenAI Responses API com ferramenta `web_search`.
- Gemini Interactions API com ferramenta `google_search`, usando a chave `GEMINI_API_KEY` já configurada.
- Tavily e Brave são adaptadores opcionais independentes, ativados somente quando as respetivas chaves existem.
- Groq Browser Search permanece como contingência final no modelo `openai/gpt-oss-120b`; não confundir esse recurso com o produto Compound.
- Não apresentar uma resposta como pesquisa concluída se o provedor não retornar URLs HTTP(S) verificáveis.
- A interface deve distinguir provedor tentado, provedor que respondeu, número de fontes e falhas recuperadas sem expor segredos.

## 6. Rotas HTTP existentes

### Saúde, diagnóstico e autenticação
- `GET /api/saude`
- `GET /api/diagnostico`
- `POST /api/auth/login`, `GET /api/auth/status`, `POST /api/auth/logout`

### Conversas, memória e ideias
- `GET /api/conversas`
- `GET /api/conversas/{conversa_id}`
- `PATCH /api/conversas/{conversa_id}`
- `PATCH /api/conversas/{conversa_id}/projeto`
- `DELETE /api/conversas/{conversa_id}`
- `DELETE /api/conversas/{conversa_id}/mensagens`
- `GET/POST /api/memoria`, `DELETE /api/memoria/{memory_id}`
- `GET/POST /api/ideias`

### Projetos, planos e execução
- `GET/POST /api/projetos`
- `GET/PATCH /api/projetos/{project_id}`
- Aprovar, rejeitar, cancelar e restaurar projetos
- Pesos departamentais e progresso por projeto
- `GET/POST /api/planos`, aprovar/rejeitar planos
- `GET/POST/PATCH /api/tarefas`, validar tarefas e consultar histórico
- `GET /api/execucao/resumo`

### Criação e arquivos
- `POST /api/fabrica/planejar`
- `POST /api/fabrica/simulacao/executar`
- `GET /api/imagens/status`, `POST /api/imagens/gerar`
- `GET/POST/DELETE /api/arquivos` e download por ID

### Engenharia, e-mail e sistema
- Rotas GitHub de status, leitura de arquivo, diagnóstico, proposta e decisão
- `POST /api/email/enviar`, `POST /api/email/analisar`, `GET /api/email/receber`
- `GET /`, `GET /manifest.webmanifest`, `GET /assets/nexuscore-icon.svg`, `GET /service-worker.js`

## 7. Interface e comportamento

### Estado observado
- Navegação lateral com Nexuscore, Engenharia, Marketing, execução, arquivos, conversas e sistema.
- Conversas centrais e departamentais com histórico.
- Compositor com anexos, ferramentas, transcrição de voz e estado de atividade animado.
- Cartões e áreas de gestão executiva.
- Renderização de fontes de pesquisa por ícones e links.
- PWA e wrapper Android coexistem, mas usam arquivos HTML distintos.

### Requisitos de experiência a preservar/evoluir
- Chat como tela principal, histórico acessível e navegação lateral responsiva.
- Compositor fixo na base, multiline, anexos, câmera/galeria, microfone e botão de envio.
- Estado de trabalho com animações já validadas; não remover nem substituir por animação estática.
- Respostas do assistente legíveis, fontes clicáveis e artefatos incorporados.
- Separar claramente busca, raciocínio, execução de ferramentas e conclusão.
- Mobile-first: áreas seguras Android, teclado virtual, scroll correto e alvos de toque confortáveis.
- Não exibir controles que pareçam funcionais sem ação real. Leitura em voz alta, anexos de documentos e outras ferramentas precisam ter implementação e teste reais antes de serem anunciados.

## 8. Segurança, dados e confiabilidade

- Segredos somente em variáveis de ambiente/Render; nunca em HTML, logs, GitHub ou mensagens.
- Diagnóstico público não revela valores de chaves.
- Ações externas, publicação, pagamentos, alterações de código e execução sensível exigem aprovação explícita.
- Mensagens, projetos, arquivos, memória e relatórios precisam ser persistidos e associados ao escopo correto.
- Contexto de conversas não deve vazar entre chats nem entre protótipos independentes.
- Pesquisa e geração devem distinguir concluído, parcial, falha, hipótese e não verificado.
- Erros de provedor devem ser observáveis por categoria, status, latência e fallback, sem registrar dados privados.

## 9. Gaps e riscos conhecidos para auditoria contínua

- Quotas externas são independentes do código. A cadeia de fallback precisa evitar dependência de um único provedor.
- Groq já apresentou quota diária 429 e falha 500; OpenAI apresentou 429. Isso motivou a rota Gemini Google Search e adaptadores opcionais.
- A disponibilidade de uma chave não comprova que a chamada funcione; diagnóstico deve separar configurado de testado.
- `frontend/index.html` e `www/index.html` estão em versões diferentes. O build mobile deve sincronizá-los.
- A UI deve ser validada em navegador real e Android; testes de sintaxe não provam usabilidade visual.
- O repositório não contém a pasta nativa Android (`android/`); a marca do cabeçalho, favicon e ícone PWA estão versionados, mas o recurso mipmap do launcher APK depende do projeto Android local.
- A leitura em voz alta agora usa SpeechSynthesis do navegador quando ativada; a compatibilidade deve ser validada em Android. A transcrição de voz existente converte fala em texto e não equivale a enviar áudio para análise.
- As animações de atividade foram aprovadas pelo utilizador e devem ser preservadas.
- Os testes automatizados precisam cobrir falhas 429/500/503, ausência de fontes, resposta malformada, isolamento de contexto, intenção de execução e integridade dos protótipos.

## 10. Critério de conclusão

Uma mudança só deve ser considerada entregue quando:
1. CI passa (compilação, testes de domínio, persistência e sintaxe JavaScript).
2. Deploy Render está `live` e o commit corresponde à branch principal.
3. Rotas de saúde e pesquisa têm smoke test com fontes reais ou erro explícito.
4. Interface web e pacote Android estão sincronizados e não perdem as animações.
5. Nenhum teste de regressão de chat, histórico, projetos, imagens, voz ou execução falha.
6. A entrega informa o que foi verificado em produção e o que ainda depende de chave/quota/validação no dispositivo.
