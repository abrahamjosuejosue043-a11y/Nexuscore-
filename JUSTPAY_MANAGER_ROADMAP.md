# JustPay Manager — Roadmap oficial da plataforma

**Diretriz do produto:** concluir o JustPay Manager como plataforma administrativa e de inteligência comercial da Innova XR antes de iniciar o desenvolvimento do JustPay.AI para consumidores. O Manager é de uso interno autorizado da Innova XR e do proprietário; o JustPay.AI será um produto separado, conectado posteriormente por API segura.

## Regra de gestão do escopo

Todos os módulos já existentes, planejados ou parcialmente implementados devem passar por inventário funcional. Para cada módulo, registrar uma decisão explícita: **manter**, **reformular**, **remover** ou **desenvolver**. Nenhum módulo deve ser removido apenas por estar incompleto; a decisão depende de sua função no produto, dependências e valor operacional. Preservar a identidade visual premium e a arquitetura central do Manager.

## Objetivo funcional

O JustPay Manager será o centro de comando da Innova XR, reunindo:
- Gestão financeira e visão de monetização.
- Gestão operacional e indicadores da plataforma.
- Gestão de usuários internos, equipe, papéis e permissões.
- Gestão de parceiros e relacionamento comercial.
- Segurança, auditoria, consentimentos e governança de dados.
- Inteligência de consumo e mercado, com dados agregados.
- Copilot administrativo, limitado aos dados e permissões disponíveis.
- Relatórios B2B para supermercados, redes e indústrias.
- Interface web administrativa completa e experiência móvel validada.

## Fases macro

1. **Infraestrutura e consolidação:** repositório, ambientes, banco, serviços, observabilidade e arquitetura.
2. **Autenticação e segurança base:** login, autorização do proprietário, memberships, permissões e auditoria.
3. **Copilot — fundação:** gateway, contexto autorizado, respostas fundamentadas e limites de acesso.
4. **Inteligência administrativa e comercial:** mapa, geografia, histórico, comparações e indicadores específicos. Breakdown obrigatório:
   - 4.1 Estrutura de inteligência regional.
   - 4.2 Filtros e buscas.
   - 4.3 Histórico comercial.
   - 4.4 Comparações comerciais.
   - 4.5 Preços, categorias, demanda e consumo agregado.
5. **Copilot AI como assistente principal:** contexto real dos módulos autorizados, memória persistente, assistência por módulo, respostas fundamentadas e governança de ações. A retificação aprovada pelo proprietário prevalece sobre qualquer numeração anterior.
6. **Histórico, tabelas, gráficos e relatórios comerciais:** consultas temporais, tendências, visualizações, motor Shopper Insights B2B, exportação e controle de acesso.
7. **Manager Web e módulos administrativos:** completar a experiência web e decidir módulo a módulo o que manter, reformular, remover ou desenvolver; incluir finanças, operações, equipe, parceiros, segurança, monetização e Copilot.
8. **Testes, validação e lançamento:** testes integrados, segurança, desempenho, fluxos reais, responsividade e validação Android/APK quando aplicável.

## Módulos que precisam de inventário explícito

- Dashboard e visão geral da plataforma.
- Mapa e cadastro/verificação de supermercados.
- Inteligência comercial, filtros e comparativos.
- Histórico, tabelas e gráficos.
- Relatórios B2B e exportações.
- Copilot administrativo no Manager.
- Usuários, equipe, memberships, papéis e permissões.
- Parceiros, cadastro, interface e controles.
- Gestão financeira, custos, receitas e monetização.
- Segurança, auditoria e governança LGPD.
- Configurações e operação da plataforma.
- Experiência móvel/Android e APK.

## Limites e dependências

- Não iniciar o JustPay.AI consumidor antes da conclusão do Manager.
- A arquitetura do Manager deve estar pronta para receber futuramente compras e comportamento enviados voluntariamente pelo JustPay.AI, com consentimento válido e conformidade LGPD.
- Não inserir dados sintéticos no banco de produção. Em produção, ausência de dados reais deve aparecer como `empty`, `suppressed`, `insufficient_coverage` ou `not_supported`.
- Indicadores B2B devem usar agregação e supressão por coorte mínima de 30 consumidores distintos, além de avaliação de risco de reidentificação.
- Dados pessoais identificáveis devem permanecer isolados do warehouse analítico.
- Não expor compras, identidade, localização residencial ou comportamento individual.
- O roadmap é vivo, mas mudanças de escopo devem ser documentadas e não podem apagar requisitos já acordados sem decisão explícita.

## Estado atual em 07/12/2026

- Fase 4.1–4.4: implementação entregue; 4.4 ainda requer validação ponta a ponta em sessão autenticada real.
- Fase 4.5: backend, RPC e painel de indicadores específicos publicados; validação funcional autenticada no portal permanece pendente.
- Fase 5: **5.1 implementada**; primeira visualização de 5.3 integrada ao painel de histórico. 5.2, 5.4–5.7 e validação autenticada permanecem pendentes.
- JustPay.AI: aguardará o encerramento do Manager.

## Registro histórico — Histórico, tabelas e gráficos (capacidade do produto; não é o objetivo central da Fase 5 atual)

### Estado encontrado na auditoria
- A tabela `manager_commercial_history` e as rotas de captura, listagem e detalhe de snapshots já existem.
- O portal permite registrar uma apuração, listar snapshots e abrir detalhes.
- A primeira versão do endpoint de série temporal e do gráfico de compras validadas foi implementada e publicada; ainda faltam validações funcionais autenticadas e evolução das demais métricas.
- O frontend não possui biblioteca de gráficos instalada; a implementação deverá evitar dependências desnecessárias ou adicionar uma biblioteca somente se houver justificativa técnica.

### Entregas previstas
1. **5.1 Contrato de série temporal — implementado:** `GET /api/manager/commercial-history/series`, owner-only, retorna snapshots em ordem cronológica e somente métricas agregadas permitidas.
2. **5.2 Integridade histórica:** validar períodos, ordenação, duplicidade de capturas e consistência entre metadados e payload; não converter snapshots vazios/suprimidos em pontos de gráfico.
3. **5.3 Gráficos — primeira visualização implementada:** evolução de compras validadas com SVG nativo; ticket médio ainda não é exibido porque o snapshot atual não o persiste como métrica independente.
4. **5.4 Tabelas:** histórico filtrável por período/status, com detalhe da apuração e indicação explícita de cobertura.
5. **5.5 Estados de dados:** diferenciar `available`, `empty`, `suppressed`, `insufficient_coverage` e `not_supported`; gráficos sem pontos suficientes devem explicar a ausência de série.
6. **5.6 Testes:** testes de autorização, ordenação temporal, snapshots indisponíveis, coorte mínima e ausência de vazamento de campos sensíveis.
7. **5.7 Validação visual:** desktop e Android, filtros compartilhados e identidade navy/azul-petróleo preservada.

### Registro de implementação — 07/12/2026
- Criado `commercial_history_series.py` e rota owner-only `/api/manager/commercial-history/series`.
- A resposta usa allowlist de métricas e não devolve o JSON bruto do snapshot, nomes de produtos ou identificadores de consumidores.
- Snapshots `empty`, `suppressed` e outros estados sem cobertura elegível não geram valores numéricos.
- Criados testes em `test_commercial_history_series.py` para métricas permitidas, supressão, estados vazios e ausência de registros.
- CI backend run `47921876613`: sucesso; 33 testes aprovados.
- CI Manager Web run `47922123443`: build e backend tests concluídos com sucesso.
- Backend Render deploy `dep-dcbi6fp0u2ec73efl9vg`, commit `1d446613f296338eaecacef4f33de5044792b60f`: `live`.
- Portal Render deploy `dep-dcbi73el5mhc73a0klbg`, commit `5ad52acc6b8f9b6b4e9f806cde277b4577f43e9a`: `live`.
- A visualização de tendência foi integrada ao painel de histórico e está publicada; depende de pelo menos duas apurações reais elegíveis para desenhar a linha.

### Critérios para concluir a Fase 5
- Somente snapshots reais e elegíveis alimentam séries.
- Não há interpolação, projeção ou preenchimento de valores ausentes como se fossem observações.
- Consultas são autenticadas e limitadas ao proprietário autorizado.
- Métricas e períodos apresentados correspondem exatamente aos dados persistidos.
- Testes automatizados e validação funcional autenticada concluídos.


## Aditivo de escopo — Fase 5: Copilot AI como assistente principal

**Retificação aprovada pelo proprietário em 07/12/2026.** Para a execução atual, o objetivo central da Fase 5 passa a ser integrar o JustPay Copilot como assistente principal e ponto de entrada conversacional do JustPay Manager. O bloco anterior de histórico, tabelas e gráficos permanece como funcionalidade do produto e infraestrutura de contexto; não deve ser tratado como o objetivo central desta fase.

### Entregas da Fase 5 retificada
1. **5.1 Assistente principal no Manager:** painel conversacional visível na central de comando, responsivo, ligado à sessão autenticada e ao endpoint administrativo existente.
2. **5.2 Contexto administrativo ampliado:** permitir que o Copilot consulte, em modo somente leitura, os indicadores e módulos autorizados do Manager; usar apenas dados persistidos e agregados, respeitando a coorte mínima de 30 consumidores.
3. **5.3 Memória e histórico:** persistir conversas e decisões administrativas relevantes com isolamento por usuário/projeto, retenção definida e controles de acesso; não armazenar tokens, segredos ou dados pessoais de consumidores.
4. **5.4 Assistência por módulo:** orientar consultas sobre mapa, inteligência comercial, comparativos, histórico, relatórios, finanças, operações, equipe e parceiros, sem alegar acesso a módulos ainda não implementados.
5. **5.5 Saídas inteligentes:** respostas fundamentadas, resumos, recomendações, tabelas e gráficos quando houver dados suficientes; explicitar estados vazios, suprimidos e cobertura insuficiente.
6. **5.6 Governança de ações:** começar em modo de consulta; qualquer ação que altere dados, permissões, pagamentos ou infraestrutura exige ferramenta autorizada e confirmação explícita do proprietário.
7. **5.7 Testes e validação:** autenticação, autorização, isolamento, privacidade, ausência de alucinação de métricas, fallback Gemini/Groq, desktop e Android.

### Registro de execução
- Criado o componente `ManagerCopilot.jsx`, com envio autenticado para `POST /api/manager/copilot`, estado de conversa, perguntas iniciais e estados de carregamento/erro.
- O Copilot foi colocado em destaque na tela principal do Manager, antes do mapa, preservando o mapa e os módulos existentes.
- Mantida a configuração existente de Gemini primário e Groq como fallback; a camada administrativa atual permanece owner-only e somente leitura.
- O build web do commit `b0ed1c9` concluiu a etapa `manager-web-build` com sucesso. A execução geral também executou testes backend, que apontaram um erro preexistente no import de `Literal` da rota de histórico; o import foi corrigido no commit `f714713`, aguardando confirmação do CI.
- A interface do Copilot ainda não está declarada como validada em produção; a publicação e a validação autenticada serão registradas após a conclusão dos testes.


## Auditoria de execução e critérios de encerramento — 07/12/2026

Esta seção é o registro operacional mais recente e prevalece sobre estados anteriores deste documento quando houver divergência.

### Evidências verificadas
- Repositório: `abrahamjosuejosue043-a11y/Nexuscore-`, branch `feature/justpay-foundation`.
- Último commit verificado nesta auditoria: `e898ead1bf288095098d9a0bc1c52b683174beca`.
- Backend Render: `https://justpay-ai-api-cs2f.onrender.com`; deploy `dep-dcbjnooej7dc73fos0a0` em estado `live`; logs mostram `GET /health` com HTTP 200.
- Portal Manager Render: `https://justpay-manager-portal.onrender.com`; deploy `dep-dcbjnosi6jtc73a51500` em estado `live`.
- GitHub Actions para os commits `739ce7e` e `8cd453f`: validação backend e build web concluídos com sucesso. O commit mais recente da expansão de contexto do Copilot ainda deve passar por nova execução de CI.
- Supabase: tabelas de compras, itens, lojas, consentimentos, catálogo e conversas do Copilot sem registros no momento da auditoria. Existem registros administrativos em auditoria, financeiro, memberships e snapshots; eles não devem ser interpretados como atividade de consumidores.
- A função comercial aplica compras validadas, consentimento ativo e supressão de grupos com menos de 30 consumidores distintos.
- O mapa Web já tem filtros geográficos e comerciais, porém não há lojas verificadas suficientes cadastradas para demonstrar cobertura real.
- A tela Web atual mostra Copilot e mapa; os cartões de Usuários, Catálogo, Relatórios, Financeiro, Equipe e Auditoria ainda estão marcados como módulos em implantação. Não declarar esses módulos como concluídos.
- A experiência Android possui telas operacionais de visão geral, histórico e revisão de compras, mas ainda requer inventário integral, validação de navegação e teste em dispositivo/APK.

### Trabalho em andamento
- A memória do Copilot persiste mensagens por proprietário e conversa. Saudações também são gravadas.
- O Copilot está sendo conectado à visão geral operacional e à função de inteligência comercial, com allowlist de campos e sem acesso a dados pessoais de consumidores. A mudança precisa ser validada por CI e teste autenticado após o deploy.
- O contexto comercial só pode conter resultados reais e grupos que cumpram a coorte mínima de 30 consumidores distintos.

### Plano obrigatório antes de iniciar o JustPay.AI
1. Concluir o Copilot: contexto real de visão geral, mapa, indicadores, histórico e relatórios autorizados; memória, recuperação de conversas, fallback e limites; testes contra dados sensíveis e respostas sem evidência.
2. Concluir a experiência principal Web: dashboard de estado real, navegação e módulos operacionais, sem cartões fictícios de conclusão.
3. Concluir a gestão operacional: fila de compras, revisão, lojas verificadas, catálogo, consentimentos, equipe/permissões e auditoria.
4. Concluir inteligência comercial: filtros região/estado/cidade/bandeira/unidade/categoria, comparativos, histórico e séries com coorte mínima de 30.
5. Implementar o motor de relatórios B2B conforme `JUSTPAY_MANAGER_SHOPPER_INSIGHTS_B2B_SPEC.md`, com JSON versionado, metodologia, cobertura, supressão e exportação PDF.
6. Concluir módulos financeiros e de parceiros como módulos administrativos secundários, com dados confirmados e permissões próprias.
7. Validar Android: inventário de telas, navegação, sessão, chamadas autenticadas, layout, build APK e teste real em dispositivo.
8. Executar testes integrados e revisão de segurança/LGPD; resolver avisos críticos; verificar logs, deploys, backups, monitoramento e recuperação.
9. Fazer aceite final com evidências: CI verde no commit final, deploys live no mesmo commit, endpoints autenticados testados, nenhuma métrica fictícia, controles de privacidade aprovados e checklist de módulos assinado.

### Critério de liberação
O JustPay.AI consumidor só começa após todos os itens obrigatórios acima estarem concluídos ou formalmente classificados como fora do escopo de lançamento, com aprovação explícita do proprietário. Ausência de dados reais de consumidores não impede concluir a infraestrutura do Manager, mas impede alegar que os relatórios comerciais estão produzindo inteligência de mercado real.


## Atualização de execução — 07/12/2026, 23:17 UTC

### Entregas de código desta sessão
- Copilot: passou a consultar a visão geral operacional e a inteligência comercial agregada do banco, com allowlist de campos e coorte mínima de 30; conversas e saudações são persistidas por proprietário/conversa; UUIDs de conversa têm validação estrita.
- Web Manager: novo painel operacional com visão geral, fila de revisão de compras, gestão de equipe, catálogo, parceiros, financeiro e auditoria. Operações de revisão e equipe usam endpoints owner-only; inserts administrativos no catálogo, parceiros e financeiro são registrados na trilha de auditoria.
- Catálogo: cadastro e listagem de itens. Código é armazenado como informado; validação formal do dígito verificador EAN/GTIN ainda está pendente. Preço de referência não é tratado como observação de prateleira.
- Parceiros: cadastro e listagem de prospects; CRM comercial completo e controle de contratos/compartilhamento ainda pendentes.
- Shopper Insights: primeira API B2B com JSON versionado, filtros geográficos, KPIs calculáveis, desempenho de produtos, estados de disponibilidade, metodologia e limitações. A API aplica defesa em profundidade para coortes com pelo menos 30 consumidores.
- Relatórios: tabela `manager_commercial_reports` criada com RLS, sem acesso direto a `anon`/ `authenticated`; o backend verifica o proprietário antes de salvar/recuperar. Histórico owner-scoped e exportação JSON foram integrados.
- O relatório ainda não calcula afinidade de cesta, Share of Wallet, elasticidade, canibalização, heatmap temporal, churn ou migração; esses módulos são devolvidos como `not_supported`, nunca estimados.
- O relatório não é PDF nesta etapa. PDF profissional, metodologia completa para os módulos pendentes, aprovação de privacidade para compartilhamento B2B e teste autenticado continuam obrigatórios.
- Mapa: carregamento sob demanda para reduzir o bundle inicial do Manager.
- As migrations aplicadas de memória do Copilot e armazenamento de relatórios foram adicionadas ao repositório para manter o histórico de schema rastreável.

### Validação registrada
- Backend: CI do commit `917476ce7a29dee1b15691ffb32a183b7e7aea39` concluído com sucesso; inclui testes de relatório, persistência e escopo por proprietário.
- Web: CI do commit `b5e6d378502f32fbbb3df1de77f4c30b89fc1dc6` concluído com sucesso. O build seguinte de estilos estava em execução no momento deste registro.
- Backend Render: deploy do commit `917476ce7a29dee1b15691ffb32a183b7e7aea39` em estado `live`.
- Portal Render: versão com histórico de relatórios publicada; build do commit de migration `e60fd6dc61966f34626299f7342d0df911cbc927` estava em andamento no momento deste registro.
- Supabase: `manager_commercial_reports` criada, RLS habilitado, acesso direto revogado para `anon` e `authenticated`, acesso de backend concedido a `service_role`.
- Não há compras reais de consumidores registradas; relatórios de mercado permanecem em estado vazio até ingestão real, consentida e validada.

### Pendências de encerramento ainda abertas
1. Teste ponta a ponta autenticado do Copilot, memória e consulta a indicadores.
2. Teste ponta a ponta autenticado de geração, persistência, histórico e recuperação de relatórios.
3. Implementar PDF e completar os módulos analíticos definidos no contrato B2B.
4. Implementar histórico de preço observado, validação EAN/GTIN, CRM de parceiros e configuração operacional.
5. Concluir a navegação Web, conferir todos os módulos e remover qualquer cartão que sugira conclusão não comprovada.
6. Inventariar e validar todo o aplicativo Android, compilar APK e testar em dispositivo real.
7. Revisar alertas Supabase, segurança, políticas RLS, autenticação e recuperação; executar testes integrados finais no mesmo commit de lançamento.


## Atualização Shopper Insights — 07/12/2026, 23:19 UTC

- PDF profissional implementado com ReportLab: metadados, filtros, indicadores executáveis, desempenho de produtos, estado dos módulos, metodologia e limitações. A rota exige proprietário autenticado e registra a exportação na auditoria.
- Exportação JSON passou a usar endpoint autenticado e auditado; consulta de relatório salvo também registra visualização.
- Relatórios são persistidos em `manager_commercial_reports`, com isolamento por proprietário e recuperação de histórico/detalhe.
- Testes backend do commit `d952627ad5b21a4d558921f6a5eda3b84ed9cd1f` concluídos com sucesso, incluindo PDF, JSON, persistência e validação de acesso. Build Web desse commit ainda estava em execução neste registro.
- Backend Render da versão PDF anterior estava `live`; publicação do commit mais recente de auditoria JSON estava em andamento.
- A geração real permanece em estado `empty` enquanto não existirem compras de consumidores reais, consentidas, validadas e deduplicadas. O PDF informa a ausência de dados; não cria resultados demonstrativos.
