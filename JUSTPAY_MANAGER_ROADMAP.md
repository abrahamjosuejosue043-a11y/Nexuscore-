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
- Fase 4.5: iniciada; fundação de dados, endpoint e painel de indicadores específicos em implementação.
- Fases 5–8: permanecem no escopo e serão iniciadas após as dependências anteriores.
- JustPay.AI: aguardará o encerramento do Manager.
