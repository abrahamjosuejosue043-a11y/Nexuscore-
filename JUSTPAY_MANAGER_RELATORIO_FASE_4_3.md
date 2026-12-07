# JustPay Manager — Relatório de continuidade e estado do projeto

**Data de referência:** 7 de dezembro de 2026  
**Repositório:** `abrahamjosuejosue043-a11y/Nexuscore-`  
**Branch:** `feature/justpay-foundation`

## 1. Direção oficial
Concluir primeiro o JustPay Manager como plataforma central de inteligência comercial. O JustPay.AI, aplicativo do consumidor, será desenvolvido e integrado posteriormente por API. O Manager deve estar estruturalmente preparado para receber dados reais sem depender da existência atual do aplicativo.

## 2. Plano macro oficial
1. Auditoria e consolidação do Manager.
2. Central de dados e estrutura administrativa.
3. Mapa inteligente e estrutura geográfica.
4. Inteligência comercial regional e de mercado.
5. Copilot e inteligência artificial administrativa.
6. Relatórios e exportação comercial.
7. Testes, segurança e validação geral.
8. Preparação final e integração com JustPay.AI.

## 3. Divisão oficial da Fase 4
- **4.1:** Estrutura de inteligência regional — estados, cidades, regiões e supermercados.
- **4.2:** Filtros e pesquisas — região, rede, unidade, categoria e período.
- **4.3:** Histórico comercial — armazenar e consultar evolução dos indicadores.
- **4.4:** Comparações — supermercados, redes e regiões.
- **4.5:** Indicadores específicos — preços, categorias, demanda e consumo agregado.

A ordem de implementação foi ajustada para o contexto do projeto: 4.4 pode avançar em paralelo com a validação estrutural de 4.3, pois o JustPay.AI ainda será desenvolvido depois. Dados reais não são pré-requisito para construir a arquitetura de comparação. A validação de regras pode usar dados sintéticos somente em testes isolados; produção permanece sem dados fictícios.

## 4. Estado conhecido de 4.1 e 4.2
O catálogo geográfico contempla os 27 estados e municípios via IBGE. A busca foi ajustada para cobertura nacional, não restrita a São José do Rio Preto. O usuário confirmou que a lista de estados/cidades e a correção da busca nacional funcionaram. Isso não equivale à validação integral de todos os filtros e telas.

O mapa deve centralizar a geografia selecionada mesmo sem lojas cadastradas. Marcadores devem representar apenas supermercados reais verificados.

## 5. Implementação da Fase 4.3

### Banco de dados
Tabela `public.manager_commercial_history`, criada pela migration `phase_4_3_commercial_history`, com identificador UUID, período, instante de captura, coorte mínima, estado do dado, indicadores agregados JSONB e usuário criador.

Migration adicional aplicada e registrada:
- `20261207192656_phase_4_3_minimum_30_user_cohort`

Validação direta no banco em 7/12/2026:
- Constraint `manager_commercial_history_minimum_distinct_users_check`: `minimum_distinct_users >= 30`.
- RLS habilitado na tabela.
- Acesso de `anon` e `authenticated` à tabela não concedido; backend utiliza credenciais administrativas apenas no servidor.
- RPC `justpay_manager_commercial_intelligence`: mínimo efetivo de 30 usuários e execução concedida somente a `service_role`; `anon` e `authenticated` não podem executar a função.
- Migration de coorte 30 aparece no histórico de migrations do Supabase.

### API
- `POST /api/manager/commercial-history/snapshots?period_days=90` — período permitido de 7 a 365 dias.
- `GET /api/manager/commercial-history?limit=30` — lista de históricos.
- `GET /api/manager/commercial-history/{snapshot_id}` — detalhe do histórico.
- `GET /api/manager/map/indicators` — indicadores agregados com verificação adicional da coorte no backend.

A API rebaixa para `suppressed` qualquer resposta marcada como `available` que não comprove pelo menos 30 consumidores distintos. Nesse caso, não retorna lojas, regiões, produtos, quantidade de consumidores nem eventos analisados e não grava snapshot.

### Interface
O portal apresenta o limite mínimo de 30 usuários e as ações para registrar/consultar históricos. O código do portal foi publicado junto ao commit mais recente.

### Proteção contra dados fictícios
Somente indicadores com estado `available` e coorte de pelo menos 30 consumidores podem gerar snapshot. Estado `empty` retorna espera por dados reais; estado `suppressed` retorna insuficiência de coorte. Não criar snapshots vazios como se fossem históricos válidos.

## 6. Commits e publicação

Commits relevantes:
- `076b92c0b676ff11d0edbd34149885af1eb0eae4` — impede snapshots vazios ou suprimidos.
- `bec65bcd2fe8870ae7ec2546dcb027ebbb5bf16f` — visualização detalhada dos snapshots e testes relacionados.
- `37b4e051a56380950427620a41ee9a4039eb208e` — valida coorte mínima de 30 usuários antes de expor indicadores.
- `399993c32128884708a3e5b25f445afb534f45e9` — adiciona testes para limites de supressão de coorte.

**Render verificado em 7/12/2026:**
- Backend `srv-dc96j58m7kps73fhi180`: deploy do commit `399993c`, ID `dep-dcbghtuc6qcc73c7gnp0`, status `live`; build e deploy concluídos com sucesso.
- Portal `srv-dcb1ik68bjmc73br8rfg`: deploy do commit `399993c`, ID `dep-dcbghtuc6qcc73c7gnug`, status `live`.

Deploy live confirma publicação, não substitui teste funcional autenticado de ponta a ponta.

## 7. Testes automatizados — situação pendente
GitHub Actions:
- Workflow **JustPay backend validation**, run `47900734347`, commit `399993c`: permanece `queued`, sem jobs criados. Não há resultado de testes.
- Workflow **JustPay Manager Web build**, run `47901056940`, mesmo commit: terminou com `startup_failure`, também sem jobs criados. Isso não demonstra falha de compilação do código.
- Um build anterior do portal, commit `8a84d5f053d52236961e03157efd141c24575380`, terminou com sucesso.
- Tentativa de repetir o workflow do portal foi recusada pela API do GitHub (`403 workflow run cannot be retried`). A conexão GitHub disponível nesta sessão permite leitura e alguns tipos de escrita, mas não oferece ação de dispatch manual de workflow.

**Conclusão:** os testes do commit `399993c` ainda não foram executados/confirmados. Não declarar a suíte aprovada até existir um resultado efetivo.

## 8. Estado real dos dados — verificado no Supabase
Consulta agregada direta em 7/12/2026:
- Eventos de compra: **0**.
- Compras validadas: **0**.
- Consumidores distintos elegíveis para análise agregada: **0**.
- Snapshots em `manager_commercial_history`: **0**.

Esse estado é esperado enquanto não houver dados reais do JustPay.AI. Não preencher produção com dados fictícios. O motor deve retornar `empty` até haver dados válidos e consentidos.

## 9. Revisão de segurança Supabase
Advisors consultados em 7/12/2026:
- RLS sem políticas na tabela de históricos: alerta informativo coerente com o modelo atual de acesso exclusivo via backend/service_role; manter assim enquanto não houver requisito de acesso direto do cliente.
- `justpay_manager_is_owner()` é SECURITY DEFINER e executável por `authenticated`; a função retorna apenas um booleano para o usuário autenticado corrente e é usada para verificar associação de proprietário. Manter sob revisão; não remover o grant sem avaliar impacto no fluxo de autenticação do Manager.
- Proteção contra senhas vazadas do Supabase Auth está desativada; recomendação de endurecimento para a configuração de autenticação.

Não foi aplicada alteração automática de segurança nesta revisão, para evitar quebrar autenticação ou acesso administrativo.

## 10. Requisitos Shopper Insights B2B recebidos
A especificação futura do motor B2B contempla:
- Demografia e frequência de compra agregadas.
- Afinidade de cesta, regras de associação e Share of Wallet.
- Elasticidade, efeito promocional e canibalização de marcas.
- Jornada temporal, missão de compra e geografia agregada.
- Churn e fidelidade com inferência somente agregada.
- KPIs como Lift, Confidence, ATV, penetração e índice de migração.

Diretrizes de arquitetura a preservar:
- K-Anonymity mínimo de 30 consumidores distintos por grupo/segmento publicado, com supressão adicional quando houver risco de reidentificação.
- EAN/GTIN como identificador de catálogo; dicionário de normalização para itens pesáveis sem EAN.
- Chave de acesso NFC-e de 44 dígitos como identificador único de recibos, com deduplicação atômica.
- Identificadores pessoais isolados do Data Warehouse; hash irreversível e atributos demográficos agrupados.
- Share of Wallet só pode ser apresentado quando houver histórico multi-rede autorizado e cobertura suficiente.
- Elasticidade não deve ser descrita como causal sem dados de preço, promoção, quantidade, disponibilidade e controles de sazonalidade.
- Não armazenar endereço residencial exato nem trajetos; geografia apenas agregada e com base legal/finalidade adequada.
- Não inferir migração individual para concorrente.
- Distinguir `available`, `suppressed`, `empty`, `insufficient_coverage` e `not_supported` conforme maturidade de cada indicador.

Esses módulos ainda não devem ser considerados implementados; esta seção registra requisitos de produto e arquitetura para as fases seguintes.

## 11. Pendências para concluir 4.3
1. Resolver a indisponibilidade de execução dos workflows do GitHub Actions e obter resultados efetivos de testes.
2. Executar testes funcionais autenticados do Manager, especialmente criação/listagem/detalhe de snapshots e supressão de coortes abaixo de 30.
3. Validar portal no navegador com filtros, mapa, estados vazios e histórico.
4. Implementar/validar visualização de série histórica a partir dos snapshots armazenados.
5. Avaliar captura periódica automática, que só deverá gravar quando houver indicadores reais disponíveis.
6. Revalidar a segurança e a experiência administrativa após os testes.

## 12. Infraestrutura de referência
- Supabase project: `arqkeckbndgtjuzsdbyd`
- Supabase URL: `https://arqkeckbndgtjuzsdbyd.supabase.co`
- Backend: `https://justpay-ai-api-cs2f.onrender.com`
- Portal: `https://justpay-manager-portal.onrender.com`
- Arquivos principais: `products/justpay/backend/main.py`, `products/justpay/backend/test_ai_gateway.py`, `products/justpay/manager/src/SupermarketMap.jsx`, `products/justpay/manager/src/App.jsx`, `products/justpay/manager/src/styles.css`.

**Ponto de retomada:** Fase 4.3 permanece com pendências próprias de histórico e testes funcionais autenticados. A Fase 4.4 pode avançar em paralelo, pois o JustPay.AI ainda será desenvolvido posteriormente; dados sintéticos ficam restritos aos testes isolados e nunca são inseridos na produção.


## 13. Início da Fase 4.4 — Comparações (7/12/2026)

**Status:** em desenvolvimento. A Fase 4.4 foi iniciada sem exigir usuários reais do JustPay.AI, que será integrado posteriormente. A ausência atual de compras reais é tratada como estado operacional esperado, não como bloqueio de arquitetura.

### Primeira entrega de backend
- Novo módulo: `products/justpay/backend/commercial_comparisons.py`.
- Nova rota autenticada de proprietário: `GET /api/manager/comparisons`.
- Dimensões previstas na API: `store`, `network`, `state`, `region`.
- Filtros: período (7–365 dias), estado, região e categoria quando suportada.
- A rota consulta o motor agregado existente, exige coorte global de pelo menos 30 e não devolve identificadores ou contagens individuais de consumidores.
- Comparação por supermercado/rede: total agregado de vendas, eventos validados, número de lojas e ticket médio calculado como vendas agregadas/eventos.
- Comparação por estado/região: eventos validados e lojas com dados; não soma consumidores distintos entre estados, evitando dupla contagem.
- Categoria: por enquanto disponível somente por supermercado, usando quantidade e preço médio agregado; rede/região com categoria retorna `not_supported` até existir agregação categorial própria no warehouse.
- Estados sem dados retornam listas vazias; nenhum indicador é estimado ou fabricado.

### Testes adicionados
Arquivo `products/justpay/backend/test_commercial_comparisons.py` com cenários isolados para:
1. Comparação de supermercados.
2. Consolidação de rede sem somar consumidores distintos.
3. Consolidação regional e tratamento explícito de categoria ainda não suportada.
4. Estado vazio sem compras reais.

Workflow de backend atualizado para executar todos os módulos de teste em `products/justpay/backend`, não apenas o arquivo de testes anterior.

### Publicação e validação
Commits da implementação:
- `05c521d2bbc5dd25891b1a05bfdf5b76ec977008` — módulo de comparações.
- `69636c10849c51721ada69f88d36de8fcf18957c` — registro da rota no FastAPI.
- `c63854006b389e75378a42862a91393098ddf755` e `fe189d7885a5dff66fb46109ef19f0be0c88a0a5` — ajustes dos testes.
- `38eed44b90cc5d75b11314dfee164acbea7aeb8a` — workflow executa a suíte completa.

Render iniciou deploy automático do backend para o commit `fe189d7`; no último estado consultado, deploy `dep-dcbgtq2p36fs73fh3b30` estava `build_in_progress`. Ainda não declarar produção validada até o deploy terminar e a rota ser testada com autenticação.
GitHub Actions ainda não apresentou execução efetiva dos testes para os commits desta entrega no momento do registro.

### Próximas entregas de 4.4
1. Concluir deploy e corrigir qualquer falha de build/import.
2. Obter execução efetiva dos testes isolados.
3. Integrar uma interface de comparação no portal com dimensão, período e filtros.
4. Validar comparações de estado/região com grupos elegíveis e ausência de vazamento.
5. Completar cobertura por categoria e rede quando o warehouse oferecer métricas categorizadas apropriadas.
6. Validar o fluxo funcional autenticado antes de marcar 4.4 concluída.


## 14. Integração visual e validação da Fase 4.4 — atualização 07/12/2026

### Entrega visual
- `products/justpay/manager/src/SupermarketMap.jsx`: painel **Comparações comerciais** integrado ao portal.
- Dimensões disponíveis na interface: supermercado, rede/bandeira, estado e região.
- O painel reaproveita os filtros já existentes de período, estado, região e categoria.
- Exibe status da consulta, quantidade de grupos, mínimo de privacidade e mensagens para dados vazios ou dimensões ainda não suportadas.
- Tabela responsiva para indicadores agregados; sem exposição de identificadores ou totais individuais de consumidores.
- `products/justpay/manager/src/styles.css`: estilos responsivos para telas menores.
- A consulta é autenticada com o token da sessão Supabase e usa `cache: no-store`.

### Reforço de privacidade no backend
- `commercial_comparisons.py` agora revalida o mínimo de 30 consumidores em cada linha de supermercado, estado/região e produto, além da verificação da coorte global.
- Grupos abaixo de 30 ou sem campo de amostra válido são descartados antes de montar as comparações.
- Rede é calculada somente a partir de unidades elegíveis; consumidores distintos não são somados entre unidades.
- Categoria continua suportada apenas na dimensão supermercado. Rede/região com categoria retorna `not_supported`, sem estimativas.

### Testes e build
- Foram adicionados cenários de comparação por supermercado, rede e região, estado vazio, supressão por grupo abaixo de 30 e supressão da coorte global abaixo de 30.
- Execução GitHub Actions:
  - Backend validation, run `47910954858`: concluído com sucesso.
  - Manager Web build, run `47910954886`: concluído com sucesso.
  - A etapa de testes do workflow do portal registrou `14 passed`.
  - Build do Manager Web concluído com sucesso.
- Durante a primeira execução, os testes detectaram chamadas incorretas à função e defaults Query incompatíveis com chamadas diretas. Foram corrigidos; a execução seguinte passou.

### Publicação
- Portal Render: deploy do commit `15214ca972e5126aeabecfcd8348f5fd42bfa1df` em estado `live`.
- Backend Render: build do mesmo commit concluído com sucesso; nova instância iniciou a aplicação e registrou `Application startup complete`, com verificações internas `GET /health` respondendo 200. No último estado consultado, o recurso ainda mostrava `update_in_progress`; aguardar o estado final do deploy.
- O acesso externo direto ao endpoint não pôde ser confirmado nesta sessão. O teste funcional autenticado da rota em produção ainda está pendente.

### Estado real da Fase 4.4
**Implementação da API e interface: entregue. Testes automatizados e build: aprovados. Deploy do portal: live. Deploy do backend: build concluído e aplicação iniciada, aguardando confirmação final do rollout.**

A Fase 4.4 ainda **não está encerrada**: falta confirmar o estado final do deploy do backend e realizar uma consulta autenticada ponta a ponta no portal. A ausência de compras reais continua sendo um estado vazio esperado; não bloqueia a arquitetura e não autoriza a geração de números fictícios.


## 15. Validação complementar da Fase 4.4 — atualização 07/12/2026

### Cobertura por cidade e rede/bandeira
- O seletor da interface inclui supermercado, rede/bandeira, estado, cidade e região.
- A rota de comparações aplica filtros compartilhados de estado, cidade, região e bandeira.
- O backend calcula cidade a partir das coortes próprias do warehouse; não soma consumidores distintos de lojas, evitando dupla contagem.
- Quando a dimensão cidade é combinada com bandeira, usa o conjunto agregado específico `city_brands`.
- A migration `20261207204328_justpay_manager_city_comparisons.sql` foi aplicada no Supabase e adiciona os agregados de cidade e cidade/bandeira com supressão abaixo de 30 consumidores distintos.
- A suíte `test_commercial_comparisons.py` contém testes de filtros cidade/bandeira, comparação de cidade e supressão de coorte inferior a 30.

### CI e publicação verificados
- GitHub Actions, run `47916413750`: job `backend-tests` concluído com sucesso; job `manager-web-build` concluído com sucesso.
- Backend Render: deploy `dep-dcbhkl29kfcc73ag4ic0`, commit `219d361c802907fa9d1c1e9c82c93efaf8ec0622`, status `live`.
- Portal Render: deploy `dep-dcbhp4brbkrc739dltc0`, commit `3ebf5306771f7530e02a73320d7d0f0057000d46`, status `live`.
- Portal e backend permanecem vinculados à branch `feature/justpay-foundation`.

### Critério ainda pendente para encerrar 4.4
A implementação, os testes automatizados e os deploys estão aprovados. Ainda falta executar uma sessão autenticada real no Manager e confirmar a chamada ponta a ponta de `GET /api/manager/comparisons`, alternando as dimensões e filtros na interface. Os logs consultados nesta verificação não forneceram evidência suficiente de uma chamada autenticada recente; portanto, não declarar o E2E concluído.

O estado dos dados de produção continua sem amostra real elegível. A interface deve apresentar estado vazio/insuficiência de cobertura até existirem compras validadas e consentidas; isso não é motivo para preencher o banco com dados sintéticos.

**Status atualizado:** Fase 4.4 — implementação entregue, CI aprovado, backend e portal publicados; validação E2E autenticada pendente. Não iniciar a Fase 4.5 até concluir esse último critério.


## 16. Fase 4.5 — Indicadores específicos (iniciada em 07/12/2026)

### Escopo técnico inicial
- Criada a RPC `public.justpay_manager_specific_indicators`, com filtros de período, região, estado, cidade, bandeira/rede, supermercado e categoria.
- A RPC considera somente compras validadas, compartilhamento agregado/detalhado autorizado, consentimento agregado ativo e supermercados ativos/verificados.
- Calcula agregados por categoria e produto: consumidores distintos, compras, vendas, quantidades, preço médio e faixas P25–P75.
- Cada grupo é suprimido abaixo de 30 consumidores distintos; a API repete a verificação antes de devolver resultados.
- A função é executável apenas por `service_role`; o endpoint `GET /api/manager/indicators/specific` exige validação do proprietário no backend.
- Criado o módulo `commercial_indicators.py` e testes automatizados cobrindo limite de coorte, filtros, estado vazio e validação de ID de supermercado.
- Criado o componente `SpecificCommercialIndicators.jsx`, integrado à tela do mapa e conectado aos filtros gerais e período.
- Migrations aplicadas: `20261207211108_justpay_manager_specific_indicators` e `20261207211203_justpay_manager_specific_indicators_region`.

### Verificação inicial do banco
- Chamada direta da RPC retornou `data_status = empty`, sem categorias ou produtos, com mínimo de 30 consumidores. Esse é o comportamento correto enquanto não houver compras reais elegíveis.
- As migrations aparecem no histórico do Supabase.
- Advisor de segurança consultado: os avisos retornados são relativos à tabela de histórico sem policy (acesso intencionalmente restrito a service_role), à função preexistente `justpay_manager_is_owner()` e à proteção contra senhas vazadas. Nenhum alerta apontou para a nova RPC nesta consulta. Os avisos existentes devem ser avaliados no hardening geral, sem ampliar permissões de dados analíticos.

### Pendências da Fase 4.5
- CI GitHub Actions run `47920245437`: backend tests, compilação dos módulos Python e build do Manager Web concluídos com sucesso.
- Backend Render publicado: deploy `dep-dcbi2adko24c73acbt20`, commit `1b9bf3538f9f7893d7d30bd5a5603275aeb520a6`, status `live`.
- Portal Render publicado: deploy `dep-dcbi2sfbvats73d32ji0`, commit `96b04eb51a3635b7a481fd207f594e59176c5e4c`, status `live`.
- Validação autenticada da interface e dos filtros reais ainda pendente.
- Expandir os indicadores para tendências temporais e, com cobertura adequada, análises de preço/demanda mais avançadas. Não inferir elasticidade causal sem controles de preço, promoção, disponibilidade/ruptura e sazonalidade.

### Diretriz global de módulos
O roadmap integral da plataforma foi salvo em `JUSTPAY_MANAGER_ROADMAP.md`. Todos os módulos existentes e planejados deverão passar por inventário com decisão documentada de manter, reformular, remover ou desenvolver. O Manager completo continua sendo pré-requisito para iniciar o JustPay.AI.


## 17. Fase 5 — Histórico, tabelas e gráficos (07/12/2026)

### Entrega 5.1 — API de série temporal
- Criado o módulo `products/justpay/backend/commercial_history_series.py` e registrada a rota `GET /api/manager/commercial-history/series`.
- A rota exige autenticação e validação do proprietário pelo backend.
- Consulta snapshots persistidos em `manager_commercial_history`, limita período e quantidade e solicita ordenação cronológica ao banco.
- A resposta é uma allowlist: data da captura, período, estado de disponibilidade, tamanho mínimo da coorte e métricas agregadas autorizadas.
- Não retorna o JSON bruto do snapshot, nomes de produtos, IDs de consumidores ou outros campos arbitrários.
- Registros `empty`, `suppressed`, `insufficient_coverage` e `not_supported` não geram valores de gráfico. Snapshots declarados disponíveis são revalidados contra a coorte mínima de 30.

### Primeira visualização
- Integrado ao painel “Histórico e ferramentas avançadas” o botão “Carregar evolução”.
- Criado gráfico SVG nativo da evolução de compras validadas, sem adicionar dependência externa.
- A linha só aparece com pelo menos duas apurações reais elegíveis; estados vazios ou suprimidos são omitidos, sem interpolação.
- Ticket médio não foi incluído: o snapshot atual não o persiste como métrica independente confiável.

### Testes e publicação
- Testes novos em `test_commercial_history_series.py`: allowlist de métricas, proteção contra coorte insuficiente, estados sem dados e resposta vazia.
- GitHub Actions backend run `47921876613`: sucesso, 33 testes aprovados.
- GitHub Actions Manager Web run `47922123443`: build e backend tests concluídos com sucesso.
- Backend Render deploy `dep-dcbi6fp0u2ec73efl9vg`, commit `1d446613f296338eaecacef4f33de5044792b60f`: `live`.
- Portal Render deploy `dep-dcbi73el5mhc73a0klbg`, commit `5ad52acc6b8f9b6b4e9f806cde277b4577f43e9a`: `live`.

### Pendências para fechamento da Fase 5
- Validar a rota e o gráfico em sessão autenticada real do proprietário.
- Completar integridade histórica: coerência de períodos, duplicidades e validação dos payloads persistidos.
- Desenvolver tabela histórica com filtros e estados de cobertura.
- Ampliar as séries apenas para métricas que estejam efetivamente armazenadas e sejam estatisticamente válidas.
- Validar experiência desktop e Android. A Fase 5 não está concluída.


## 18. Fase 5.2 — Integridade do histórico (07/12/2026)

### Regras implementadas
- Criado `commercial_history_integrity.py` com auditoria somente leitura para os snapshots históricos.
- Nova rota autenticada e restrita ao proprietário: `GET /api/manager/commercial-history/integrity`.
- Verifica coerência do período (início anterior ao fim), mínimo de 30 consumidores, consistência entre status e indicadores, contagem de compras validadas, amostra mínima em cada grupo agregado, campos permitidos e ausência de chaves que indiquem dados pessoais.
- Identifica duplicidade exata de payload dentro do mesmo período por impressão digital SHA-256. A auditoria não apaga nem altera registros.
- O endpoint de gravação agora valida o payload antes de persistir. Uma apuração inconsistente é bloqueada.
- O snapshot passou a preservar também os agregados de cidade e cidade/bandeira (`cities` e `city_brands`), sem alterar os indicadores já existentes.
- O portal ganhou a ação **Validar integridade**, com resumo de apurações válidas, inválidas, duplicidades e resultado das verificações.

### Testes e publicação
- Backend validation, GitHub Actions run `47924912792`: sucesso, **40 testes aprovados**.
- Manager Web build, GitHub Actions run `47925200130`: sucesso.
- Backend Render: deploy `dep-dcbiduuvdlec738vp6kg`, commit `6d2b66700afcb9dee5715ef8eab66b4a185a2ef1`, status `live`.
- Portal Render: deploy `dep-dcbiembtqb8s73d2fvng`, commit `0934e63ea628627c4b188d93eefbd282d67e30da`, status `live`.
- Logs do backend confirmaram inicialização da aplicação e verificações internas `GET /health` com resposta 200.

### Estado dos dados e pendências
- Consulta direta ao Supabase: 0 eventos de compra, 0 compras validadas e 0 snapshots históricos. Não há registros de produção a corrigir nem dados fictícios a inserir.
- A auditoria autenticada no portal ainda precisa ser acionada pelo proprietário para confirmar o fluxo ponta a ponta da nova tela.
- A Fase 5.2 está implementada, testada automaticamente e publicada; o fechamento funcional depende dessa verificação autenticada.
- O modelo de relatório comercial enviado pelo proprietário continua sendo o formato-alvo obrigatório da futura geração de relatórios. A Fase 5.2 trata da integridade dos dados históricos e não altera nem substitui o modelo de relatório.
