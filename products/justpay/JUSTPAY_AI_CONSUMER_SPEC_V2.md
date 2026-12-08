# JUSTPAY.AI — Especificação oficial do consumidor
**Produto:** JustPay.AI  
**Empresa:** Innova XR — Technology Solutions  
**Versão:** V2 — base de desenvolvimento do MVP  
**Data de referência:** 07/12/2026  
**Piloto planejado:** 1 semana · 20 participantes · São José do Rio Preto/SP

## 1. Posicionamento e limites
O JustPay.AI é o **Auditor & Escudo do Consumidor no ponto de venda (PDV)**. Seu núcleo é auditar preço de gôndola, conferir o valor do cupom e organizar informação/evidência para o consumidor.

Não é banco, carteira, app de finanças pessoais, controle de salário, extrato ou orçamento mensal. O Alerta Antiestouro é uma referência de valor para o carrinho durante aquela compra, nunca um orçamento mensal.

## 2. Arquitetura do produto
- **Cliente consumidor:** JustPay.AI Web responsivo primeiro; APK Android próprio posteriormente, com identidade visual distinta do JustPay Manager.
- **API central JustPay:** autenticação, validação de consentimentos, auditoria de compra, IA XR e integração de dados.
- **Supabase:** Auth e PostgreSQL com RLS; dados pessoais separados de eventos analíticos.
- **JustPay Manager:** aplicação exclusivamente administrativa/B2B. Não há telas ou credenciais do Manager no app consumidor.
- Dados enviados ao Manager devem ser minimizados, anonimizados/agregados e protegidos por regras de coorte. Indicadores comerciais não devem expor grupos com menos de 30 consumidores distintos.

## 3. Fluxo de produto
1. Splash com marca Innova XR + JustPay.AI e assinatura “Auditor & Escudo do Consumidor”.
2. Onboarding: Bipar Gôndola; Conferir Caixa; Organizar informação para defesa do consumidor.
3. Cadastro/login: nome, e-mail e senha com mínimo de 8 caracteres. A opção de piloto sem conta é ambiente de demonstração e não deve sincronizar dados pessoais.
4. Alerta Antiestouro de Carrinho: sugestão inicial de R$ 700, editável; CTA “ATIVAR ESCUDO”.
5. Home: progresso do alerta, iniciar auditoria, novidades, Lista Mestra, Auditoria Caixa, Prova Legal CDC e atalho XR.
6. Lista Mestra: adicionar, marcar, excluir; aviso de itens faltantes antes de seguir.
7. Auditoria: bipagem por toque e EAN no MVP; catálogo de teste claramente identificado; quantidade e total parcial.
8. Resumo: itens, total e percentual do alerta; reabrir compra.
9. Conferência de cupom: no MVP, fluxo demonstrativo por botão; QR/NFC-e real fica para fase posterior.
10. Resultado: sem divergência ou divergência candidata, com explicação, dados comparados e próximos passos. Não prometer reembolso.
11. Configurações: privacidade, consentimentos opcionais, valor do alerta, nome da XR e status de voz “Em breve / Laboratório Innova XR”.

## 4. Regras de negócio
### Alerta Antiestouro
- Verde: 0–79%; amarelo: 80–94%; vermelho: 95% ou mais.
- Textos: “80% DO ALERTA ANTIESTOURO” e “95% DO ALERTA ANTIESTOURO”.
- Evitar os termos “orçamento mensal”, “teto mensal” e “extrato”.

### Trava de balança
Preço calculado = peso em kg × preço por kg. Arredondar para centavos e comparar com o valor esperado. Diferença superior a R$ 0,01 rejeita o item com a mensagem “Trava de Balança — Validação falhou. Item não aceito.”

### Casos de teste
- Sukita Laranja 2L PET: gôndola R$ 5,49; cupom de teste R$ 6,90; diferença R$ 1,41. Rótulo de cenário: “CASE OFICIAL • Promoção 06/11 até 09/11/2026”. Deve produzir divergência no cenário controlado, mas precisa estar marcado como simulação e não como compra real.
- Engov After 250ml Tangerina: EAN 7896094919709; R$ 7,59 em ambos os lados.
- Bolo Panco Bebezinho 210g: R$ 13,78 em ambos os lados.
- Rosca Recheada Chocolate: EAN 2810768010764; 0,360 kg × R$ 29,90/kg = R$ 10,76 após arredondamento.

## 5. XR AI
- Conversa livre sobre qualquer assunto, respeitando padrões legais e éticos.
- Gatilhos de varejo incluem preço, mercado, compra, carrinho, cupom, divergência, economia, gôndola, promoção, oferta, lista e nomes de produtos.
- Quando acionada, receber contexto estruturado da sessão: itens, total, Alerta Antiestouro e preços de gôndola informados pelo usuário.
- Contexto de carrinho é dado declarado pelo usuário, não prova fiscal verificada. A XR deve distinguir simulação, estimativa e dado confirmado.
- A XR explica CDC com precisão; não afirma que o preço de gôndola sempre prevalece sem examinar oferta, validade, identificação do produto e circunstâncias.
- Voz permanece “EM BREVE / LABORATÓRIO INNOVA XR”, sem promessa de desempenho em ambiente ruidoso.

## 6. Consentimento, LGPD e dados
- Aceite obrigatório dos Termos de Uso e Política de Privacidade é separado de qualquer consentimento opcional.
- Compartilhamento de dados anonimizados para inteligência coletiva é opcional, específico, informado e revogável.
- Compartilhamento de cópia de cupom, se implementado, exige consentimento específico separado; não pode ser condição para criar conta nem ser ativado pelo aceite genérico dos Termos.
- Não enviar nome, e-mail, CPF ou identificadores diretos aos relatórios B2B. Um ID público mascarado deve ser emitido sem expor o UUID interno de autenticação.
- Localização, se autorizada, só é usada durante a sessão; não armazenar rastreamento em segundo plano.
- Arquivos brutos de evidência ficam em armazenamento temporário e devem ser eliminados em até 24 horas, com política automatizada e verificação. Dados normalizados de compra são uma categoria distinta e só podem ser retidos/processados conforme consentimento, finalidade, base legal e política de retenção publicada.
- Não declarar “LGPD 100%” ou “marca d'água inviolável” sem controles técnicos auditados. A marca d'água é elemento de rastreabilidade, não prova isolada de autenticidade.

## 7. Base legal e linguagem de prova
Referências informativas principais: CDC arts. 6º, III (informação), 30 (vinculação da oferta), 31 (informação clara) e 35 (alternativas diante do descumprimento da oferta), conforme fatos e aplicabilidade. O art. 39 trata de práticas abusivas e não deve ser apresentado como fundamento automático para toda diferença de preço. Procon é órgão de defesa do consumidor, não um artigo legal.
A saída do MVP é uma **notificação demonstrativa**, não documento oficial, laudo ou garantia de reembolso. A prova futura deve preservar original, metadados, cadeia de custódia, integridade e incertezas de leitura.

## 8. Design
- Verde principal #00FF66; fundo #0B0F19; card #161E2E; secundário #0F172A; texto secundário #94A3B8; vermelho #EF4444; amarelo #F59E0B.
- Dark mode, CTAs grandes, cards com borda verde sutil.
- Bottom navigation: Início, Lista, Bipar, Prova, Configurações.
- Botão flutuante XR na Home e carrossel de novidades.

## 9. Escopo MVP e fora de escopo
**MVP:** fluxo consumidor, autenticação, Lista Mestra, Alerta Antiestouro, bipagem por toque/EAN, trava de balança, cenário Sukita, XR com contexto, conferência simulada, resultado demonstrativo, consentimentos e novidades.

**Fora do MVP:** OCR real por câmera, leitura real de QR NFC-e/SAT, voz XR, pagamento dentro do app, integração direta com supermercados, geladeira/carrinho inteligentes. Recursos futuros devem aparecer como novidades, sem sugerir que já funcionam.

## 10. Critérios de aceite
1. Nenhuma tela apresenta orçamento mensal, extrato ou gestão financeira pessoal.
2. XR responde normalmente a uma pergunta sem relação com varejo.
3. XR injeta contexto de sessão quando o usuário menciona assunto de compra.
4. Caso Sukita produz diferença de R$ 1,41 somente no cenário de teste identificado.
5. Trava de balança rejeita divergência superior a R$ 0,01.
6. Nenhum identificador direto aparece em marca d'água ou relatório B2B.
7. Consentimentos opcionais são separados, revogáveis e registrados.
8. Arquivos de evidência expiram em 24h e a expiração é testada.
9. Dados demonstrativos nunca são enviados como compras reais.
10. Testes autenticados, RLS, autorização, retenção e segurança aprovados antes do piloto.

## 11. Sequência de implementação
1. Web responsiva e identidade do consumidor.
2. Integração real com Supabase Auth e API central.
3. Persistência de lista/sessão e consentimentos auditáveis.
4. XR com Context Injection validado no servidor.
5. Ingestão de compras, catálogo e processamento de evidências com expiração de 24h.
6. Testes de segurança, LGPD, acessibilidade e dispositivos.
7. APK Android com a mesma experiência web e ícone/logo próprio.
8. Piloto controlado de 20 usuários em São José do Rio Preto/SP.
