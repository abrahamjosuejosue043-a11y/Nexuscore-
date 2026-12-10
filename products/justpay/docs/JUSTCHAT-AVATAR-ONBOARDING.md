# JustChat — avatares, onboarding e voz

## Integração
- `src/AvatarOnboarding.jsx`: seleção pré-cadastro, tour narrado, SVGs dos quatro arquétipos e estados idle/greeting/talking/minimize.
- `src/justchat.config.js`: nomes, identificadores de avatar e configuração de voz.
- `src/styles.css`: animações CSS leves e responsividade.
- `src/App.jsx`: bloqueia o cadastro até concluir/pular o tour; persiste o avatar e mostra-o somente no ícone JustChat e dentro da conversa.

A conversa continua usando o mesmo endpoint já utilizado pelo assistente do JustPay (`/api/ai/assistant`), com o contexto recente de chat já enviado pelo fluxo atual. Não foi criado um segundo motor de IA nem um histórico paralelo.

## Personalização dos nomes
Edite `AVATAR_CONFIG` em `src/justchat.config.js`:
- `fox.name`: nome exibido para a Raposa.
- `owl.name`: nome exibido para a Coruja.
- `core.name`: nome exibido para o Núcleo.
- `robot.name`: nome exibido para o Robô.

## Voz (TTS)
O tour usa a voz nativa do navegador/Android em pt-BR quando disponível. Se não houver suporte, mantém as legendas e avança automaticamente. A configuração preparada fica em `JUSTCHAT_VOICE_CONFIG`.

Para ativar futuramente um provedor TTS remoto, configure no backend/Render (não em variáveis `VITE_*`):
- `JUSTCHAT_TTS_PROVIDER`
- `JUSTCHAT_TTS_API_KEY`
- `JUSTCHAT_TTS_VOICE_ID`
- `JUSTCHAT_TTS_ENDPOINT`

A chave deve permanecer como segredo de servidor. Não colocar API keys no JavaScript do aplicativo.

## Persistência
- `jp-avatar-selected`: identificador escolhido.
- `jp-avatar-onboarding-complete`: indica que o tour foi concluído ou pulado.
A escolha é local ao dispositivo. Para permitir redefinir o onboarding no futuro, limpar essas duas chaves ou adicionar uma ação em Configurações.

## Roteiro
As quatro falas estão em `JUSTCHAT_TOUR` e foram mantidas literalmente conforme a OS-JUSTPAY-AVATAR-04. O conteúdo da etapa 2 descreve controle financeiro; revisar a redação antes de publicação comercial do JustPay.AI, cuja proposta de produto é auditoria de preços e proteção do consumidor.


## V2 — personagens articulados
A versão V2 substitui os retratos vetoriais simples por personagens SVG compostos em camadas, com gradientes, luz, profundidade, grupos móveis e estados expressivos:
- Raposa: orelhas articuladas, olhar digital e braço dianteiro com gesto de saudação.
- Coruja: asas gesticulantes, lentes com foco e animação de inclinação/curiosidade.
- Núcleo: três órbitas e braços energéticos com pulsação e foco.
- Robô: braços, antena e olhos digitais com piscada e expressão curiosa.

Estados CSS aplicados pelo componente: idle, greeting, talking, expressive_cue e minimize. O recolhimento dura aproximadamente 1,05 s e, em seguida, chama onComplete, que preserva a seleção e libera o fluxo de cadastro existente no App.jsx.

Os movimentos são gerados com SVG/CSS, sem imagens externas ou bibliotecas de animação adicionais. prefers-reduced-motion reduz as animações para usuários que solicitam movimento reduzido.

## Configuração de nomes e voz
Os quatro nomes visíveis são editáveis em AVATAR_CONFIG (name e title) no src/justchat.config.js. Os campos provider, voiceId, endpoint e apiKey em JUSTCHAT_VOICE_CONFIG são pontos de configuração. O tour atual usa TTS nativo do navegador/Android; um provedor remoto ainda exige integração no backend. A chave de API deve ser configurada exclusivamente como segredo no Render/backend, nunca no bundle Android ou em variáveis VITE_*.
