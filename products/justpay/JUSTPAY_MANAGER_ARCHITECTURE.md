# JustPay Manager — Arquitetura oficial e critérios de aceite

**Status:** arquitetura-alvo aprovada para orientar as oito fases do JustPay Manager.  
**Prioridade:** Manager primeiro. O aplicativo consumidor JustPay.AI só começa depois da validação final do Manager.

## 1. Missão do produto

O JustPay Manager é a central de operação e inteligência comercial do ecossistema JustPay. Seu ativo é a capacidade de transformar registros de consumo voluntariamente fornecidos, consentidos, validados e agregados em análises úteis para redes varejistas e parceiros.

Não é um ERP genérico nem um aplicativo de controle financeiro pessoal. O módulo financeiro administrativo é secundário.

## 2. Domínios funcionais

### A. Operação e governança
- Identidade administrativa e autenticação individual.
- Papéis e permissões para proprietário, equipe e, futuramente, clientes empresariais.
- Auditoria de ações, revisão de registros, qualidade e observabilidade.
- Gestão de consentimento, retenção, revogação e solicitações de titulares.

### B. Dados de consumo
- Consumidor pseudonimizado na camada operacional; identidade separada dos dados analíticos.
- Evento de compra com origem, data/hora, loja, total, estado de validação e versão do consentimento.
- Itens com produto, categoria, quantidade, unidade, preço unitário e total da linha.
- Deduplicação/idempotência, trilha de validação e tratamento de registros incompletos.
- Dados brutos restritos; relatórios empresariais nunca recebem identidade, comprovante bruto ou histórico individual.

### C. Cadastro comercial
- Rede/marca, supermercado/unidade, endereço, município, estado e coordenadas da loja.
- Catálogo canônico de produtos, categorias, marcas, tamanhos e unidades comparáveis.
- Histórico de observações de preço com fonte, horário, embalagem/unidade, confiança e estado de validação.
- Associação de lojas duplicadas e controle de lojas verificadas.

### D. Inteligência analítica
- Filtros: região, estado, cidade, rede, unidade, categoria, produto e período.
- Indicadores: consumidores distintos, compras validadas, frequência agregada, quantidade, preço médio/mediano, faixas de preço, variação temporal e rankings de procura.
- Comparações entre lojas/regiões somente quando as amostras forem comparáveis e suficientes.
- Cada indicador deve informar período, cobertura, atualização, origem, validação e limitações.

### E. Mapa comercial
- Google Maps como provedor previsto para o mapa; chave restrita por aplicação/domínio e configurada apenas em ambiente seguro.
- Camadas de redes, unidades verificadas, cobertura de dados, faixas de preço e indicadores agregados.
- Filtros por região, rede, unidade, categoria e período.
- Atualização próxima do tempo real quando novas compras forem ingeridas e validadas; o mapa deve exibir horário da última atualização.
- Não mostrar pontos de consumidores, concentração individual, trajetos ou eventos que permitam inferir a presença de uma pessoa.
- Localização do consumidor, quando autorizada durante o uso, é transitória. Não deve virar trilha de movimento nem prova automática de compra.

### F. Copilot e relatórios
- O Copilot administrativo permanece componente central.
- O Copilot consulta somente ferramentas e métricas permitidas; não pode inventar valores nem extrapolar amostras insuficientes.
- Relatório por região, rede e unidade: resumo executivo, cobertura da amostra, produtos/categorias mais procurados, faixas e evolução de preços, comparações, gráficos, metodologia e limitações.
- Exportação PDF e planilha em etapa própria, com versão, período, data de geração e identificação do cliente empresarial/contrato.
- Controle de acesso e registro de quais relatórios foram gerados e entregues.

## 3. Fluxo de dados ponta a ponta

1. O futuro JustPay.AI coleta a autorização separada para análise agregada e localização durante o uso.
2. O consumidor registra ou confirma uma compra e seus itens.
3. O JustPay.AI envia o evento para uma API autenticada do Manager, com chave idempotente.
4. O backend verifica token, consentimento válido, versão, formato, loja, duplicidade e consistência dos itens.
5. O registro fica pendente até passar pela validação definida.
6. O pipeline analítico considera somente compras validadas, consentimento agregado ativo e lojas elegíveis.
7. O motor agrega por região/loja/produto/período e aplica supressão de grupos pequenos.
8. Dashboard, mapa, Copilot e relatórios consultam apenas os conjuntos agregados autorizados.
9. Revogação de consentimento bloqueia novas inclusões e aciona regras de exclusão/reprocessamento conforme política de retenção e base legal.

## 4. Regra de localização e identificação de supermercado

A localização do aparelho não informa quais produtos foram comprados e não comprova presença dentro de uma loja. A proximidade pode sugerir mercados próximos; a atribuição de compra a uma unidade deve usar seleção/confirmação do usuário ou evidência adicional validada.

O Manager não terá funcionalidade de rastrear usuários em tempo real para vender comportamento individual. O “tempo real” comercial significa atualização de indicadores agregados após ingestão, validação e processamento, com latência e horário apresentados de forma transparente.

## 5. Privacidade, LGPD e controles analíticos

- Consentimentos granulares, versionados, demonstráveis e revogáveis.
- Finalidade comercial descrita de forma clara e separada do funcionamento essencial do app.
- Minimização, retenção limitada, controle de acesso, criptografia e auditoria.
- Mínimo de 10 consumidores distintos por grupo analítico, sem tratar esse limiar isolado como garantia absoluta de anonimização.
- Supressão complementar para filtros cruzados, períodos curtos, lojas pequenas e combinações que facilitem inferência.
- Não disponibilizar exportações com linhas individuais nem identificadores persistentes de consumidor.
- Revisão jurídica e avaliação de impacto à proteção de dados antes da operação comercial.
- Contratos com supermercados devem definir finalidade, uso permitido, retenção, segurança, limites de redistribuição e responsabilidades.

## 6. Modelo de dados — existente e lacunas

### Estruturas já encontradas no Supabase
- manager_memberships: autorização da equipe.
- manager_audit_logs: auditoria administrativa.
- manager_catalog_items: catálogo administrativo inicial.
- manager_store_partners: parceiros.
- manager_metric_snapshots: indicadores/snapshots administrativos.
- manager_financial_entries: financeiro secundário.
- justpay_user_consents: consentimentos.
- justpay_stores: cadastro de supermercados e coordenadas.
- justpay_purchase_events: cabeçalho do evento de compra.
- justpay_purchase_items: itens da compra.

### Lacunas a resolver nas próximas fases
- Histórico normalizado de observações de preço e sua proveniência.
- Hierarquia rede → bandeira → unidade, com deduplicação de lojas.
- Dimensões canônicas de produto, marca, embalagem e unidade comparável.
- Chaves de idempotência e ingestão transacional de cabeçalho + itens.
- Pipeline de validação e reprocessamento.
- Agregações analíticas por tempo, região, loja, categoria e produto.
- Supressão contra ataques por filtros sucessivos e pequenas coortes.
- Controle de clientes empresariais, contratos, permissões e entregas de relatórios.
- Métricas de latência, cobertura e qualidade da amostra.

## 7. APIs e fronteiras de confiança

- O aplicativo consumidor futuro não terá chave service_role nem acesso administrativo direto.
- O backend valida o token Supabase e aplica autorização por finalidade.
- Operações privilegiadas ficam no servidor; chaves secretas nunca entram em APK, JavaScript público ou repositório.
- Endpoints de ingestão devem ser idempotentes, limitados por usuário e auditáveis.
- APIs comerciais devem retornar apenas agregados aprovados, não tabelas operacionais brutas.
- Copilot usa funções de consulta com allowlist; não recebe credenciais nem SQL arbitrário.

## 8. Critérios de aceite das oito fases

1. **Auditoria e consolidação:** inventário real de aplicações, serviços, tabelas, RLS, deploys, riscos e arquitetura oficial documentados; conflitos entre documentação e implementação identificados.
2. **Plataforma de dados:** ingestão transacional/idempotente, consentimento e revogação testados, validação e trilha de auditoria funcionando.
3. **Centro de comando e mapa:** filtros regionais, lojas verificadas, Google Maps configurado com segurança e indicadores agregados com data de atualização.
4. **Inteligência por supermercado:** perfil de rede/unidade com dados reais, preços e produtos, sem inferência indevida.
5. **Histórico e análises:** séries temporais, filtros e gráficos conferidos contra consultas SQL de referência.
6. **Copilot comercial:** perguntas respondidas usando dados disponíveis, referências de período/origem e recusa de métricas sem amostra.
7. **Relatórios e comercialização:** PDF/planilha consistentes, exportação auditada e acesso empresarial limitado por contrato.
8. **Validação final:** testes automatizados e manuais, segurança, privacidade, backup/restore, monitoramento e teste em dispositivos reais; nenhuma fase é declarada pronta sem evidências.

## 9. Auditoria inicial — 06/12/2026

- Repositório: abrahamjosuejosue043-a11y/Nexuscore-, branch feature/justpay-foundation.
- Backend FastAPI no Render: serviço ativo; deploy mais recente da rota de histórico marcado como live; logs recentes mostram respostas HTTP 200 em /health.
- Workflow Android do Manager: execução 47730064641 concluída com sucesso; etapas de testes Flutter, build APK e upload do artefato passaram.
- Manager Web React: existe, mas é apenas shell de login e módulos planejados; não é ainda a aplicação comercial funcional.
- Manager Android Flutter: existe e contém telas administrativas em evolução.
- Supabase: RLS habilitado nas tabelas Manager/JustPay examinadas.
- Contagens no momento da auditoria: 1 membership; 0 consentimentos; 0 lojas; 0 eventos de compra; 0 itens; 0 parceiros; 2 snapshots; 2 logs de auditoria.
- O endpoint de histórico operacional e o fluxo de ingestão ainda precisam de testes de integração e revisão de privacidade antes de serem considerados prontos.
- A documentação anterior descrevia o Manager como React Web e o consumidor como Flutter, mas também existe um app Flutter específico do Manager; esta arquitetura passa a reconhecer explicitamente os dois shells e exige consolidar a experiência principal nas próximas fases.

Nenhuma compra, consumidor, loja, preço ou relatório comercial deve ser simulado como dado real.
