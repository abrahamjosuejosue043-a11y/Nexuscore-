// JustChat configuration. Personalize display names here.
// Never ship a provider API key in the browser bundle; keep it in Render/backend secrets.
export const AVATAR_CONFIG = {
  fox: { id: "fox", name: "Raposa", title: "Raposa Cibernética", accent: "#48d9ff" },
  owl: { id: "owl", name: "Coruja", title: "Coruja Holográfica", accent: "#e9c56e" },
  core: { id: "core", name: "Núcleo", title: "Núcleo de Energia AI", accent: "#56dfff" },
  robot: { id: "robot", name: "Assistente", title: "Robô Assistente Compacto", accent: "#83f0c3" }
};

export const AVATAR_MODEL_CONFIG = {\n  fox: "raposa_cibernetica.glb",\n  owl: "coruja_holografica.glb",\n  core: "nucleo_energia_ai.glb",\n  robot: "robo_assistente.glb"\n};\n\nexport const JUSTCHAT_VOICE_CONFIG = {
  provider: import.meta.env.VITE_JUSTCHAT_TTS_PROVIDER || "",
  voiceId: import.meta.env.VITE_JUSTCHAT_TTS_VOICE_ID || "",
  // Configure this only as a server-side secret in Render, never in VITE_* variables.
  apiKey: "",
  endpoint: "",
  fallback: "browser"
};

export const JUSTCHAT_TOUR = [
  "Olá! Que bom ter você por aqui. Eu sou o seu novo assistente inteligente e vou te acompanhar sempre que precisar no JustPay.",
  "O JustPay foi criado para simplificar e automatizar o seu controle financeiro e operacional. Aqui, você organiza seus recebimentos, acompanha metas, analisa dados com precisão e toma decisões muito mais rápidas, sem planilhas complicadas.",
  "Na tela principal, você terá acesso direto aos seus indicadores, registros e ferramentas do dia a dia, tudo de forma limpa e objetiva. E sempre que quiser tirar dúvidas, pedir análises ou conversar comigo, é só clicar no ícone do JustChat.",
  "Vou ficar guardado ali no chat para não atrapalhar sua tela. Agora, vamos fazer o seu cadastro rápido para liberar todas as funções. Vamos nessa!"
];
