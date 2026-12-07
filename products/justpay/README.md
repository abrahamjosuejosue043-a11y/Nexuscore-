# JustPay Manager — plataforma central de inteligência comercial

O **JustPay Manager** é o produto prioritário do projeto JustPay. Ele será a central administrativa e de inteligência comercial que recebe, valida, organiza e analisa dados de compras fornecidos voluntariamente pelos usuários do futuro **JustPay.AI**.

A ordem é obrigatória: **concluir e validar o JustPay Manager primeiro; desenvolver o aplicativo consumidor JustPay.AI somente depois**, conectando-o ao Manager por APIs seguras e documentadas.

## Identidade e responsabilidades

O Manager deverá:
1. Administrar a operação, equipe, permissões, auditoria, qualidade e integridade dos dados.
2. Organizar dados de consumo por região, rede, supermercado, unidade, categoria, produto e período.
3. Apresentar mapa de supermercados e faixas de preços, com indicadores agregados e atualização conforme novos registros válidos forem recebidos.
4. Analisar procura de produtos, quantidades, categorias, preços observados, tendências e diferenças regionais.
5. Gerar gráficos e relatórios comerciais por região, rede e unidade específica.
6. Permitir ao Copilot administrativo consultar dados autorizados, explicar indicadores e auxiliar na criação de relatórios.
7. Exportar relatórios comerciais para apresentação e negociação com supermercados e parceiros.

O Financeiro administrativo permanece como módulo secundário. Ele não define a identidade nem a prioridade do produto.

## Aplicações e arquitetura atual

- **Manager Web:** React + Vite em products/justpay/manager; atualmente é um esqueleto de autenticação e módulos planejados, ainda não é o painel comercial completo.
- **Manager Android:** Flutter em products/justpay/manager-mobile; contém autenticação, telas administrativas e funções em evolução. A compilação Android mais recente da branch foi aprovada pelo workflow de validação.
- **Backend:** FastAPI em products/justpay/backend, implantado no Render. Centraliza autenticação, APIs administrativas, ingestão futura e integração com o Copilot.
- **Dados:** Supabase Auth + PostgreSQL, com RLS, consentimentos, eventos e itens de compra, supermercados, catálogo, equipe e auditoria.
- **Mapa:** a arquitetura prevê Google Maps. A implementação, a escolha das APIs e a configuração segura de chave ainda precisam ser concluídas; a documentação não deve sugerir que o mapa já está ativo.

## Fluxo futuro dos dados

1. O consumidor usa o futuro JustPay.AI e escolhe separadamente os consentimentos para análise agregada e localização durante o uso.
2. O JustPay.AI envia registros de compra autorizados ao backend do JustPay Manager por API autenticada.
3. O backend valida identidade, consentimento, estrutura, duplicidade, supermercado e qualidade do registro.
4. O Manager agrega apenas compras elegíveis e validadas para inteligência comercial.
5. Os painéis e relatórios mostram a cobertura, o período, a origem, a qualidade e a atualização dos dados.

Localização não comprova uma compra nem revela seus itens. A localização durante o uso poderá ajudar a encontrar supermercados próximos ou sugerir uma unidade, mas a associação de uma compra a uma loja deverá ter confirmação ou validação adequada. Não haverá histórico de deslocamento ou rastreamento individual para fins comerciais.

## Privacidade e limites de uso

- Histórico identificável e comprovantes brutos não são produtos para venda a supermercados.
- Relatórios comerciais usam estatísticas agregadas, com supressão de grupos abaixo de 10 consumidores distintos e controles adicionais contra reidentificação.
- Consentimentos são específicos, informados, revogáveis e independentes das funções essenciais do aplicativo consumidor.
- Dados de localização são transitórios para a função de proximidade, conforme a política aprovada; não devem ser persistidos como trilha de movimento.
- Preços devem conter origem, horário de observação, unidade/embalagem, estado de validação e indicador de atualidade.
- Relatórios devem diferenciar dado observado, estimativa e amostra insuficiente. Não podem inventar números nem prometer representatividade sem evidência.
- A comercialização depende de revisão jurídica, LGPD, contratos, transparência e avaliação de risco de reidentificação.

## Estado real da fundação

A infraestrutura Supabase já contém tabelas para consentimentos, supermercados, eventos e itens de compra, equipe, catálogo, parceiros, snapshots e auditoria. No momento da auditoria de 06/12/2026, não havia registros de consentimento, supermercados, eventos ou itens de compra; portanto, ainda não existe amostra real de consumo para análises comerciais.

O backend já possui rotas de consentimento, consulta de supermercados, proximidade, ingestão de compras, visão geral administrativa, inteligência agregada, Copilot e histórico operacional. Essas rotas precisam continuar sendo testadas e endurecidas antes de serem consideradas prontas para produção.

## Plano de execução do Manager — 8 fases

1. **Auditoria e consolidação da fundação:** inventário do repositório, banco, permissões, backend, deploys e definição da arquitetura oficial.
2. **Plataforma de dados:** modelo comercial, ingestão robusta, validação, deduplicação, qualidade, consentimento e trilha de auditoria.
3. **Centro de comando e mapa:** dashboard operacional, regiões, redes, unidades e mapa com indicadores agregados.
4. **Inteligência por supermercado:** perfil de rede/unidade, produtos, categorias, preços observados e comparações.
5. **Histórico e análises:** séries temporais, filtros, tendências, rankings, comportamento agregado e gráficos.
6. **Copilot comercial:** análise fundamentada nos dados disponíveis, consultas por região/loja e assistência na elaboração de relatórios.
7. **Relatórios e comercialização:** modelos, exportação, catálogo de produtos analíticos, parceiros e controle de acesso/entrega.
8. **Validação final:** testes funcionais, segurança, LGPD, desempenho, backups, observabilidade e preparação para produção.

A conclusão de cada fase exige evidências de implementação e testes. Não se declara uma fase pronta apenas porque suas telas ou tabelas existem.

## Desenvolvimento local

### Manager Web
~~~bash
cd products/justpay/manager
cp .env.example .env.local
npm install
npm run dev
~~~

### Manager Android
~~~bash
cd products/justpay/manager-mobile
flutter pub get
flutter test
flutter run
~~~

### Backend
~~~bash
cd products/justpay/backend
pip install -r requirements.txt
uvicorn main:app --reload
~~~

Consulte JUSTPAY_MANAGER_ARCHITECTURE.md para os limites de domínio, fluxo de dados, requisitos do mapa, relatórios e critérios de aceite.
