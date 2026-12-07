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
5. **Histórico, tabelas e gráficos:** consultas temporais, tendências, visualizações e rastreabilidade.
6. **Relatórios comerciais:** modelos B2B, geração, exportação, agendamento e controle de acesso.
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
- Fases 5–8: permanecem no escopo. **Fase 5 iniciada** com inventário técnico e definição da camada de séries temporais.
- JustPay.AI: aguardará o encerramento do Manager.

## Fase 5 — Histórico, tabelas e gráficos (início)

### Estado encontrado na auditoria
- A tabela `manager_commercial_history` e as rotas de captura, listagem e detalhe de snapshots já existem.
- O portal permite registrar uma apuração, listar snapshots e abrir detalhes.
- A interface ainda não apresenta uma série temporal consolidada nem gráficos de evolução entre snapshots.
- O frontend não possui biblioteca de gráficos instalada; a implementação deverá evitar dependências desnecessárias ou adicionar uma biblioteca somente se houver justificativa técnica.

### Entregas previstas
1. **5.1 Contrato de série temporal:** endpoint autenticado que devolva snapshots disponíveis em ordem cronológica, com status e métricas agregadas estritamente permitidas.
2. **5.2 Integridade histórica:** validar períodos, ordenação, duplicidade de capturas e consistência entre metadados e payload; não converter snapshots vazios/suprimidos em pontos de gráfico.
3. **5.3 Gráficos:** evolução de compras validadas, ticket médio e vendas agregadas somente quando a métrica existir no snapshot e passar pelas regras de privacidade.
4. **5.4 Tabelas:** histórico filtrável por período/status, com detalhe da apuração e indicação explícita de cobertura.
5. **5.5 Estados de dados:** diferenciar `available`, `empty`, `suppressed`, `insufficient_coverage` e `not_supported`; gráficos sem pontos suficientes devem explicar a ausência de série.
6. **5.6 Testes:** testes de autorização, ordenação temporal, snapshots indisponíveis, coorte mínima e ausência de vazamento de campos sensíveis.
7. **5.7 Validação visual:** desktop e Android, filtros compartilhados e identidade navy/azul-petróleo preservada.

### Critérios para concluir a Fase 5
- Somente snapshots reais e elegíveis alimentam séries.
- Não há interpolação, projeção ou preenchimento de valores ausentes como se fossem observações.
- Consultas são autenticadas e limitadas ao proprietário autorizado.
- Métricas e períodos apresentados correspondem exatamente aos dados persistidos.
- Testes automatizados e validação funcional autenticada concluídos.
