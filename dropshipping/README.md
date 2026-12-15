# Dropshipping multi-loja — AliExpress → Nuvemshop

Worker multi-loja para entrada de produtos, coleta pública, cálculo de preço protegido contra desconto PIX, sincronização de catálogo e auditoria periódica.

## O que esta entrega faz

- Lê CSV local e Google Sheets exportado em CSV.
- Associa cada item ao `store_slug` e ao `store_id` Nuvemshop configurado para a loja.
- Coleta metadados públicos do AliExpress: título, descrição, preço/moeda, imagens, ofertas/indícios de variantes, disponibilidade e frete/estoque quando presentes em dados estruturados.
- Converte custo para BRL usando taxa explicitamente configurada; soma frete estruturado ou fallback fixo configurado.
- Calcula preço de tabela com markup preservado mesmo após o desconto PIX.
- Cria produto na Nuvemshop e salva o ID do produto no banco.
- Atualiza somente preço e estoque em produto já vinculado; não envia título nem descrição nas atualizações.
- Executa auditoria periódica de custo e estoque; registra alterações na tabela `price_audit_log`.
- Respeita rate limit com pausa entre requisições e retry para HTTP 429/5xx.
- Recupera itens abandonados em `processing` após reinício.

## Regra de precificação

Na configuração atual, `margin_rate=0.45` significa **markup de 45% sobre o custo total posto (produto + frete)**, não margem percentual sobre o preço de venda.

A fórmula protege o markup após o desconto PIX:

```
custo_posto_brl = custo_fornecedor_convertido + frete
preco_tabela_base = custo_posto_brl * (1 + markup) / (1 - desconto_pix)
preco_tabela = arredondamento_comercial_para_cima(.90)
preco_pix = preco_tabela * (1 - desconto_pix)
```

Exemplo ilustrativo: custo posto de R$ 100, markup 45% e PIX 5%:
- preço de tabela antes do arredondamento: R$ 152,64
- preço comercial arredondado: R$ 152,90
- preço após PIX: aproximadamente R$ 145,26
- custo: R$ 100,00; markup recebido após PIX: aproximadamente 45,26%.

O arredondamento nunca reduz o preço calculado. O desconto PIX deve ser configurado na loja com o mesmo percentual usado no motor.

## Proteções e limitações

- Custo ausente, zero, inválido ou moeda sem câmbio configurado bloqueia criação/atualização de preço.
- O coletor não burla login, CAPTCHA ou controles anti-bot.
- A taxa USD/BRL não é presumida. Configure a cotação que deseja usar; atualize-a quando necessário.
- Se o AliExpress não expuser frete estruturado, configure `ALIEXPRESS_SHIPPING_BRL` com o custo real médio por unidade. O valor padrão é zero e não estima frete.
- Se não houver quantidade numérica confiável, produto novo é criado com estoque zero e `published=false` (rascunho/oculto). Isso evita venda sem disponibilidade confirmada. Configure `publish_on_create=true` na loja somente depois de validar estoque e política operacional.
- A estrutura de variantes do HTML público do AliExpress nem sempre contém opções/valores. Nesta versão é criada uma variante padrão com SKU derivado do ID do fornecedor; variantes específicas só podem ser sincronizadas quando a fonte fornecer atributos e valores identificáveis. Não inventamos opções.
- Auditoria considera variação de custo superior a 2% em relação ao último custo aplicado; a referência só avança quando o preço é efetivamente atualizado, evitando que pequenas altas sucessivas escapem da tolerância. Falta de estoque zera o estoque imediatamente.
- Falhas de coleta não atualizam preço. O worker não publica produto se custo ou câmbio não puderem ser validados.

## Configuração por loja

Edite `config/stores.json` para adicionar novas lojas. Cada loja precisa de:
- `nuvemshop_store_id_env` e `nuvemshop_token_env` apontando para nomes de variáveis de ambiente.
- `margin_rate`, `pix_discount_rate`, `rounding` e `minimum_price`.
- `exchange_rates` (câmbios explícitos) e, se aplicável, `supplier_shipping_brl`.
- `publish_on_create` deve permanecer `false` até validar dados de estoque.

## Variáveis de ambiente

Obrigatórias para execução:
- `DROPSHIPPING_DATABASE_URL`: PostgreSQL dedicado ao dropshipping.
- `NUVEMSHOP_USER_AGENT`: nome do aplicativo e contato válido.
- `NUVEMSHOP_AMARA_LAR_STORE_ID`
- `NUVEMSHOP_AMARA_LAR_TOKEN`

Conforme fornecedor/configuração:
- `ALIEXPRESS_USD_BRL_RATE`, `ALIEXPRESS_EUR_BRL_RATE`: câmbio aplicado quando a página retorna moeda estrangeira.
- `ALIEXPRESS_SHIPPING_BRL`: fallback de frete por unidade quando o AliExpress não expõe frete estruturado.
- `GOOGLE_SHEETS_CSV_URL`: URL de exportação CSV pública/legível.
- `INPUT_CSV_PATH`, `DEFAULT_STORE_SLUG`, `POLL_INTERVAL_SECONDS`, `MAX_ITEMS_PER_CYCLE`.
- `AUDIT_INTERVAL_SECONDS` (padrão 21600 = 6h), `MAX_AUDIT_ITEMS_PER_CYCLE` (50), `PRICE_CHANGE_TOLERANCE` (0.02 = 2%).
- `NUVEMSHOP_API_BASE` (padrão `https://api.nuvemshop.com/v1`).

Nunca salve tokens ou URLs de banco com senha no GitHub. Cadastre os segredos diretamente no ambiente do Render. A API Admin da Nuvemshop exige app autorizado/OAuth, token válido, ID da loja e User-Agent de contato.

## Testes locais e teste ponta a ponta com 1 produto

Execute os testes unitários de precificação e bloqueio de custo zero com `python -m unittest discover -s tests`.

Para o teste ponta a ponta:

1. Configure PostgreSQL dedicado em `DROPSHIPPING_DATABASE_URL`; não reutilize o banco de outro serviço.
2. Cadastre no Render os dois segredos da Amara Lar, `NUVEMSHOP_USER_AGENT`, câmbio USD/BRL atual e frete real quando aplicável.
3. Mantenha `publish_on_create=false` no primeiro teste: o produto será criado sem exposição pública e com estoque zero se a fonte não informar quantidade.
4. Coloque um link público válido no CSV:
   ```csv
   store_slug,url
   amara-lar,https://www.aliexpress.com/item/ID_DO_PRODUTO.html
   ```
5. Execute `python -m dropshipping.worker` no ambiente de worker.
6. Verifique no banco `product_queue`: status `completed`, `store_id`, `nuvemshop_product_id`, `last_cost_brl` e `last_retail_price`.
7. Verifique o produto no painel Nuvemshop. Confirme título, imagens, preço e variante padrão; revise frete, estoque e descrição antes de publicar.
8. Para testar auditoria, ajuste temporariamente o preço de custo/frete na origem ou use uma URL de teste controlada. Aguarde `AUDIT_INTERVAL_SECONDS` ou execute `audit_linked_products()` em uma sessão de manutenção. Consulte `price_audit_log`.

## Render sem alterar serviços existentes

O worker não exige porta HTTP. Para cumprir a diretriz de não alterar serviços atuais, esta entrega não cria nem modifica serviço Render, banco, plano ou recurso pago. O código está pronto para ser ligado a um Background Worker e PostgreSQL já provisionados/isolados; sem esses recursos e sem as credenciais, o ciclo não pode rodar em produção. A implantação não foi disparada.

## API Nuvemshop

Integração baseada na Admin API REST: `POST /products`, `GET /products/{id}/variants`, `PUT /products/{id}/variants/{variant_id}` e `PUT /products/{id}`. A documentação oficial exige Bearer token e User-Agent identificável, e aplica limite padrão aproximado de 2 requisições por segundo por loja/app.
