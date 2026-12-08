# JustPay.AI — Consumer Web MVP

Aplicação web independente para consumidores. O Manager não é exposto ao usuário final.

## Identidade
- Nome: JustPay.AI
- Posicionamento: Auditor & Escudo do Consumidor no ponto de venda
- Cores: fundo #0B0F19, verde #00FF66, cards #161E2E
- Marca vetorial própria no componente Brand; não reutiliza a identidade do Manager.

## Desenvolvimento local
1. Copie `.env.example` para `.env.local` e configure as variáveis públicas do Supabase e a URL da API.
2. `npm ci`
3. `npm run dev`

## Escopo presente nesta primeira entrega
- Home, Alerta Antiestouro, Lista Mestra, auditoria por toque/EAN, resumo de carrinho, resultado demonstrativo de conferência, XR chat e configurações.
- Catálogo Sukita, Engov After, Bolo Panco e Rosca com validação matemática de peso ainda identificados como dados de demonstração.
- Layout responsivo e navegação inferior.

## Limites explícitos
- QR/NFC-e, OCR por câmera, geração oficial de prova, geoassinatura e persistência de evidências ainda não estão implementados.
- O fluxo de conferência desta versão é uma simulação; não produz prova fiscal nem documento oficial.
- Login real requer configurar Supabase Auth. Sem credenciais, o acesso é somente demonstração local.
- Consentimentos opcionais não são condição para uso. A contribuição de dados não pode ser ativada pelo aceite obrigatório dos Termos.
- Antes do piloto: implementar eventos de consentimento auditáveis, identificação mascarada no backend, endpoint XR com Context Injection validado no servidor, retenção de evidências de 24h e testes de segurança/LGPD.
\n## Status\nPrimeira estrutura web criada; deploy e integração autenticada ainda dependem da validação do build e dos serviços.\n\nA especificação funcional oficial está em `products/justpay/JUSTPAY_AI_CONSUMER_SPEC_V2.md`.\n\nValidação de CORS do frontend consumidor incluída no backend (origem do app dedicada).\n