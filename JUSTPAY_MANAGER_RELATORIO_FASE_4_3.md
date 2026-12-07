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

A ordem deve ser mantida. Não iniciar 4.4 antes de concluir e validar 4.3.

## 4. Estado conhecido de 4.1 e 4.2
O catálogo geográfico contempla os 27 estados e municípios via IBGE. A busca foi ajustada para cobertura nacional, não restrita a São José do Rio Preto. O usuário confirmou que a lista de estados/cidades e a correção da busca nacional funcionaram. Isso não equivale à validação integral de todos os filtros e telas.

O mapa deve centralizar a geografia selecionada mesmo sem lojas cadastradas. Marcadores devem representar apenas supermercados reais verificados.

## 5. Implementação da Fase 4.3
### Banco de dados
Tabela `public.manager_commercial_history`, criada pela migration `phase_4_3_commercial_history`, com:
- identificador UUID;
- início e fim do período;
- instante da captura;
- mínimo de consumidores distintos;
- estado do dado (`available`, `suppressed`, `empty`);
- indicadores agregados em JSONB;
- usuário criador associado a `auth.users`.

Há validação de período, objeto JSON, limite mínimo de coorte e índices temporais. RLS está habilitado; acesso direto de `anon` e `authenticated` foi revogado; o backend usa credenciais administrativas somente no servidor.

### API
- `POST /api/manager/commercial-history/snapshots?period_days=90` — período permitido de 7 a 365 dias.
- `GET /api/manager/commercial-history?limit=30` — lista de históricos.
- `GET /api/manager/commercial-history/{snapshot_id}` — detalhe do histórico.

As rotas são protegidas por verificação de proprietário do Manager e usam a função administrativa do backend.

### Interface
O portal possui ações para registrar uma apuração histórica e consultar apurações anteriores, mostrando período, datas e estado.

### Proteção contra dados fictícios
Somente indicadores com estado `available` podem gerar snapshot. Estado `empty` retorna espera por dados reais do JustPay.AI; estado `suppressed` retorna insuficiência de coorte. O portal desabilita o registro quando não há indicadores disponíveis. Não criar snapshots vazios como se fossem históricos válidos.

## 6. Últimas alterações publicadas
- Backend commit `076b92c0b676ff11d0edbd34149885af1eb0eae4` — impede snapshots vazios ou suprimidos.
- Frontend commit `31f804b00959292a678a2e6d180506babd320dae` — aguarda dados reais antes de registrar histórico.

**Render verificado em 7/12/2026:**
- Backend `srv-dc96j58m7kps73fhi180`: deploy `dep-dcbg6pmc6qcc73c6qjlg`, status `live`.
- Portal `srv-dcb1ik68bjmc73br8rfg`: deploy `dep-dcbg6s7n46os73f01f8g`, status `live`.

Deploy live confirma publicação, não substitui teste funcional autenticado de ponta a ponta.

## 7. Estado atual dos dados
A última verificação de contexto do projeto indicava ausência de usuários consumidores ativos do JustPay.AI, consentimentos reais, compras registradas e supermercados ativos verificados com coordenadas. Portanto, indicadores comerciais reais ainda não podem ser apresentados. Confirmar esses números diretamente no banco antes de qualquer relatório operacional.

## 8. LGPD e integridade
- Coleta voluntária e consentimento específico por finalidade.
- Permitir revogação do consentimento.
- Separar análises agregadas de dados detalhados.
- Não expor recibos nem históricos individuais identificáveis.
- Aplicar controles anti-reidentificação; coorte mínima de 10 não garante anonimização isoladamente.
- Não coletar trajetos de localização para inteligência comercial.
- Usar localização somente durante o uso do aplicativo.
- Não inferir estabelecimento pela proximidade; associar compra a `store_id` somente quando a loja verificada for selecionada pelo consumidor.
- Nunca expor `service_role` no frontend.

## 9. Pendências para concluir 4.3
1. Validar estrutura, RLS e contagens da tabela no Supabase.
2. Testar os endpoints com sessão autorizada de proprietário do Manager.
3. Testar explicitamente os estados `empty` e `suppressed`, confirmando que nenhum snapshot é criado.
4. Testar o fluxo `available` com dados sintéticos apenas em ambiente de teste isolado, nunca em produção.
5. Implementar/validar visualização de série histórica a partir dos snapshots armazenados.
6. Avaliar captura periódica automática, que só deverá gravar quando houver indicadores reais disponíveis.
7. Executar testes automatizados e de integração.

## 10. Infraestrutura de referência
- Supabase project: `arqkeckbndgtjuzsdbyd`
- Supabase URL: `https://arqkeckbndgtjuzsdbyd.supabase.co`
- Backend: `https://justpay-ai-api-cs2f.onrender.com`
- Portal: `https://justpay-manager-portal.onrender.com`
- Arquivos principais: `products/justpay/backend/main.py`, `products/justpay/manager/src/SupermarketMap.jsx`, `products/justpay/manager/src/App.jsx`, `products/justpay/manager/src/styles.css`.

**Ponto de retomada:** Fase 4.3/8 — validação funcional e construção da consulta/visualização histórica. Não avançar para 4.4 até validação e aceite de 4.3.
