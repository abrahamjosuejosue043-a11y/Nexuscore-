# JustPay Manager — Motor de Inteligência de Consumo (Shopper Insights B2B)

**Status:** especificação oficial de referência, fornecida pelo proprietário em 07/12/2026.  
**Regra:** este é o modelo de relatório comercial que o JustPay Manager deverá gerar. Não substituir por relatório genérico. Os números do JSON são exemplos de estrutura, não dados reais.

## 1. Objetivo
Transformar dados brutos de compras dos usuários finais (notas fiscais/NFC-e/carrinho) em relatórios analíticos B2B de alto valor comercial para redes varejistas e indústrias de bens de consumo.

Três pilares:
1. **Quem compra:** perfil demográfico anonimizado e frequência.
2. **O que compra junto:** afinidade de cesta e Share of Wallet.
3. **Como reage a preços e tempo:** elasticidade, migração para concorrentes e mapas de calor.

## 2. Módulos funcionais do relatório

### A — Visão geral e demografia (Quem)
- Perfil socioeconômico agrupado por faixa etária, gênero e classe social estimada via CEP/bairro.
- Frequência média de visitas mensais por usuário único na rede.
- Ticket médio por cupom fiscal segmentado por cluster demográfico.

### B — Análise de cesta e afinidade (O quê)
- Market Basket Analysis: probabilidade de B ser comprado quando A está no carrinho.
- Share of Wallet: percentual do gasto mensal total do usuário em supermercados destinado à rede-alvo versus concorrentes, com base no histórico completo de notas disponível e autorizado.

### C — Elasticidade de preço e promoção (Quanto)
- Sensibilidade a descontos: percentual de volume vendido quando o item apresenta queda de preço em relação à média histórica.
- Canibalização: impacto da promoção da marca A sobre o volume da marca B, concorrente direta na mesma categoria.

### D — Jornada temporal e geolocalização (Quando e onde)
- Mapa de calor por dia da semana e faixa horária, classificando missão de compra (Reposição Rápida, Abastecimento Mensal etc.).
- Catchment Area: distância média entre residência aproximada (CEP/bairro) e loja, identificando zonas agregadas de evasão para concorrentes próximos.

### E — Risco de churn e fidelidade (Retenção)
- Índice de abandono: usuários recorrentes (mínimo de 2 compras/mês nos últimos 3 meses) sem registros há mais de 30 dias na rede-alvo.
- Inferência de migração: estimar para qual concorrente o gasto migrou, quando o histórico consentido permitir.

## 3. KPIs e fórmulas
| KPI | Fórmula / lógica | Regra |
|---|---|---|
| Lift | P(A ∩ B) / (P(A) × P(B)) | Lift > 1 indica associação positiva entre itens. |
| Confidence | Cupons com A e B / cupons com A | Probabilidade condicional de B dado A. |
| Ticket Médio (ATV) | Faturamento total no período / total de cupons fiscais | Calcular geral e segmentado por dia da semana/cluster. |
| Taxa de Penetração | Usuários únicos que compraram X / total de usuários ativos na rede | Alcance real de marca ou categoria. |
| Índice de Migração | Δ Share of Wallet (Loja A vs. Loja B) | Comparação MoM do gasto do mesmo cluster. |

## 4. Contrato JSON de saída — modelo obrigatório

```json
{
  "report_metadata": {
    "report_id": "REP-2026-Q4-0089",
    "target_retailer_cnpj": "00.000.000/0001-91",
    "region": "São José do Rio Preto - SP",
    "period": "2026-11-01_to_2026-11-30",
    "sample_size_receipts": 45200,
    "lgpd_compliance_hash": "sha256_anonymized_token"
  },
  "executive_kpis": {
    "average_ticket_brl": 142.80,
    "purchase_frequency_monthly": 3.1,
    "share_of_wallet_percent": 34.5,
    "churn_risk_rate_percent": 12.2
  },
  "basket_affinity_rules": [
    {
      "trigger_item": {
        "ean": "7891000100103",
        "normalized_name": "Café Torrado e Moído 500g",
        "category": "Mercearia"
      },
      "associated_item": {
        "ean": "7892004500219",
        "normalized_name": "Filtro de Papel 103 c/ 30un",
        "category": "Utilidades Domésticas"
      },
      "confidence_percent": 64.2,
      "lift_score": 3.85
    },
    {
      "trigger_item": {
        "ean": "7893001200554",
        "normalized_name": "Carne Bovina Contra Filé kg",
        "category": "Açougue"
      },
      "associated_item": {
        "ean": "7894008800991",
        "normalized_name": "Carvão Vegetal 3kg",
        "category": "Bazar"
      },
      "confidence_percent": 51.0,
      "lift_score": 4.12
    }
  ],
  "competitor_benchmark": [
    {
      "competitor_cluster": "Atacarejo Região Norte",
      "category_loss": "Limpeza e Higiene",
      "price_gap_percent": -8.4,
      "migrated_users_percent": 18.5
    }
  ],
  "temporal_heatmap": [
    {
      "day_of_week": "Saturday",
      "peak_hour_range": "10:00-12:00",
      "basket_type": "Abastecimento Mensal"
    },
    {
      "day_of_week": "Wednesday",
      "peak_hour_range": "18:30-20:00",
      "basket_type": "Reposição Rápida / Hortifrúti"
    }
  ]
}
```

Preservar nomes, hierarquia e semântica desses campos. Mudanças futuras devem ser versionadas e manter compatibilidade. `sample_size_receipts` conta somente recibos validados e deduplicados. Hash de conformidade não pode ser hash simples de CPF/e-mail/telefone nem permitir reversão ou identificação de consumidor.

## 5. Arquitetura e diretrizes críticas

### LGPD e anonimização na origem
- Nome, CPF, e-mail e outros dados pessoais ficam isolados em banco/schema transacional restrito.
- O Data Warehouse analítico recebe apenas `user_hash` adequado à finalidade e atributos demográficos agrupados (ex.: faixa etária 30–45, bairro agregado, gênero quando legitimamente coletado).
- **K-anonymity:** nunca exibir métricas de um filtro se a amostra resultante tiver menos de 30 usuários únicos. Aplicar no backend, em todas as consultas, dashboards e exportações.
- Pseudonimização não é automaticamente anonimização. Exigir base legal, finalidade, transparência, minimização, controle de acesso e avaliação de risco de reidentificação. Suprimir também combinações de filtros que permitam inferência por diferença.

### Normalização por EAN/GTIN
- EAN/GTIN é a chave universal preferencial do catálogo para cruzar preços e comportamento entre lojas.
- Validar formato/dígito verificador e manter descrição original separada do nome normalizado.
- Para itens sem EAN (hortifrúti/açougue pesáveis), dicionário versionado por regex/NLP para agrupar descrições equivalentes, com categoria, unidade e trilha de auditoria.

### Deduplicação de notas
- Chave de acesso NFC-e de 44 dígitos com índice/restrição UNIQUE na tabela de recibos.
- Ingestão idempotente: o mesmo cupom não pode ser processado duas vezes nem duplicar valores.
- Registrar origem, validação, processamento e motivo de rejeição. Apenas compras validadas alimentam os KPIs.

## 6. Regras transversais
- Princípio obrigatório do JustPay Manager: **somente compras validadas e grupos com pelo menos 30 consumidores distintos**.
- Separar dados brutos, normalizados, compras validadas, agregados analíticos e relatórios.
- Manter linhagem do KPI até fontes, fórmulas e versão do cálculo.
- Isolar acesso B2B por varejista/cliente e auditar exportações.
- Não inventar métricas. Usar estados como `available`, `empty`, `suppressed`, `insufficient_data` e `error`.
- Declarar cobertura e limitações em Share of Wallet, benchmark e inferência de migração. Correlação não deve ser apresentada como causalidade comprovada.

## 7. Como programar o JustPay Manager para obter os relatórios
1. **Ingestão:** receber notas/NFC-e/carrinhos com origem e autorização verificáveis.
2. **Validação e deduplicação:** validar nota, chave de 44 dígitos, itens e origem; aplicar UNIQUE/idempotência.
3. **Normalização:** EAN/GTIN, dicionário NLP/regex para itens sem EAN, categorias, lojas, marcas, geografia e horário.
4. **Privacidade:** separar PII, gerar identificadores analíticos e impor k-anonymity >= 30 no servidor.
5. **Data Warehouse:** armazenar fatos de compra/itens e dimensões versionadas com proveniência e qualidade.
6. **Motor de analytics:** implementar ATV, frequência, penetração, cesta (support/confidence/lift), Share of Wallet, elasticidade, canibalização, churn, migração e geointeligência.
7. **Agregação segura:** aplicar coorte mínima em cada grupo e cruzamento; suprimir amostras pequenas em todas as rotas.
8. **API de relatórios:** produzir o contrato JSON acima, com versionamento, metadados, estado de disponibilidade e rastreabilidade.
9. **Dashboard/exportação:** exibir e exportar os mesmos dados e indicadores, respeitando o layout/modelo do relatório.
10. **Auditoria/testes:** validar fórmulas, deduplicação, privacidade, permissões, amostras pequenas, consistência e ponta a ponta.

## 8. Critérios de aceite
- Só compras validadas e deduplicadas entram nos relatórios.
- KPIs reproduzíveis e rastreáveis às fontes e fórmulas.
- Nenhum filtro retorna dados com menos de 30 consumidores únicos.
- API, dashboard e exportação seguem o mesmo contrato e valores.
- Sem dados fictícios: amostra insuficiente gera supressão/indisponibilidade.
- Isolamento por varejista e auditoria de acesso/exportação.

**Nota de implementação:** esta especificação registra o resultado desejado e orienta o roadmap. O registro do documento não significa que todos os módulos analíticos estejam implementados. Dados demográficos, geográficos e concorrenciais só podem ser processados dentro da base legal, transparência e permissões adequadas.
