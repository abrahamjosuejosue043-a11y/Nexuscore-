import { useEffect, useRef, useState } from "react";
import { ArrowRight, Check, SkipForward, Sparkles } from "lucide-react";
import { AVATAR_CONFIG, JUSTCHAT_TOUR } from "./justchat.config.js";

function AvatarArtwork({ avatar, state }) {
  const common = { className: "jp-avatar-svg", viewBox: "0 0 220 220", role: "img", "aria-label": AVATAR_CONFIG[avatar]?.title || "Assistente JustChat" };
  return <svg {...common}>
    <defs>
      <radialGradient id="jp-shell"><stop stopColor="#f8ffff"/><stop offset=".58" stopColor="#b9d5dc"/><stop offset="1" stopColor="#54717e"/></radialGradient>
      <linearGradient id="jp-fox"><stop stopColor="#263d68"/><stop offset=".5" stopColor="#101c35"/><stop offset="1" stopColor="#080e20"/></linearGradient>
      <linearGradient id="jp-owl"><stop stopColor="#47717c"/><stop offset=".48" stopColor="#1b3545"/><stop offset="1" stopColor="#101c2b"/></linearGradient>
      <linearGradient id="jp-core"><stop stopColor="#f4ffff"/><stop offset=".25" stopColor="#63efff"/><stop offset=".62" stopColor="#3979ff"/><stop offset="1" stopColor="#8c55ff"/></linearGradient>
      <linearGradient id="jp-visor"><stop stopColor="#172a3c"/><stop offset=".5" stopColor="#07121e"/><stop offset="1" stopColor="#263e4d"/></linearGradient>
      <filter id="jp-deep-glow" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="5" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
      <filter id="jp-soft-shadow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7"/></filter>
    </defs>
    <ellipse cx="110" cy="195" rx="61" ry="10" fill="#000" opacity=".32" filter="url(#jp-soft-shadow)"/>
    {avatar === "fox" && <g className="jp-character">
      <g className="jp-fox-ears"><path d="M48 89 42 20 91 58 129 58 178 20 171 91Z" fill="url(#jp-fox)" stroke="#38dfff" strokeWidth="3"/><path d="m52 34 29 29-23 20Z M168 34l-29 29 23 20Z" fill="#7a62df" opacity=".85"/><path d="m58 78 25-16m79 16-25-16" stroke="#9ef5ff" strokeWidth="2"/></g>
      <path d="M35 104Q42 61 110 57q68 4 75 47l-8 53q-25 36-67 39-42-3-67-39Z" fill="url(#jp-fox)" stroke="#3bdcff" strokeWidth="3"/>
      <path d="M44 112q28-31 66-24 38-7 66 24l-20 39q-46 24-92 0Z" fill="#172a4a" stroke="#6b62e9" strokeWidth="2"/>
      <path d="M47 114q26-25 50-13l-8 34q-25 12-42-21m126 0q-26-25-50-13l8 34q25 12 42-21" fill="#0b1529" stroke="#53e8ff" strokeWidth="2"/>
      <g className="jp-fox-eyes"><path d="m65 120 24-7m66 7-24-7" stroke="#b9fbff" strokeWidth="5" strokeLinecap="round"/><circle cx="79" cy="123" r="4" fill="#fff"/><circle cx="141" cy="123" r="4" fill="#fff"/></g>
      <path d="m99 145 11-7 11 7-11 9Z" fill="#8c6dff" stroke="#b4faff" strokeWidth="2"/><path d="M89 164q21 14 42 0" fill="none" stroke="#65eaff" strokeWidth="3" strokeLinecap="round"/>
      <path d="M48 146 24 163l20 19 29-13m99-23 24 17-20 19-29-13" fill="#13223c" stroke="#39dfff" strokeWidth="3"/>
      <g className="jp-fox-arm"><path d="M164 150q22-7 31 10l-7 27q-10 12-23-1l-8-18Z" fill="#172b4c" stroke="#4ce4ff" strokeWidth="3"/><path d="m177 177 9-8m-12 15 10-6" stroke="#b6faff" strokeWidth="3" strokeLinecap="round"/></g>
      <path d="M57 183q53 20 106 0" fill="none" stroke="#8d66ff" strokeWidth="4" opacity=".8"/>
    </g>}
    {avatar === "owl" && <g className="jp-character">
      <g className="jp-owl-wings"><path d="M57 111Q13 91 23 151q9 28 45 20l18-30Zm106 0q44-20 34 40-9 28-45 20l-18-30Z" fill="url(#jp-owl)" stroke="#5bd8e8" strokeWidth="3"/><path d="m34 139 34 12m-28-27 37 20m109-5-34 12m28-27-37 20" stroke="#d9bb71" strokeWidth="3" opacity=".8"/></g>
      <path d="m47 83 7-49 48 32h16l48-32 7 49 4 62q-8 48-67 58-59-10-67-58Z" fill="url(#jp-owl)" stroke="#4cc8dc" strokeWidth="3"/>
      <path d="m57 47 36 23-29 25Zm106 0-36 23 29 25Z" fill="#315564" stroke="#d5b96d" strokeWidth="3"/>
      <path d="M48 117q16-48 62-33 46-15 62 33-9 46-62 48-53-2-62-48Z" fill="#142a37" stroke="#396f83" strokeWidth="2"/>
      <g className="jp-owl-eyes"><ellipse cx="78" cy="111" rx="29" ry="33" fill="#0c1c2a" stroke="#d9bd70" strokeWidth="5"/><ellipse cx="142" cy="111" rx="29" ry="33" fill="#0c1c2a" stroke="#d9bd70" strokeWidth="5"/><circle cx="79" cy="112" r="17" fill="#1c6981" stroke="#5ce8f5" strokeWidth="3"/><circle cx="141" cy="112" r="17" fill="#1c6981" stroke="#5ce8f5" strokeWidth="3"/><circle cx="79" cy="112" r="7" fill="#ffe4a1"/><circle cx="141" cy="112" r="7" fill="#ffe4a1"/><path d="m55 82 39-9m32 0 39 9" stroke="#d9bd70" strokeWidth="5" strokeLinecap="round"/></g>
      <path d="m99 143 11 17 11-17Z" fill="#e8b85f" stroke="#fff0bb" strokeWidth="2"/><path d="M70 174q40 19 80 0" fill="none" stroke="#65cbd9" strokeWidth="4"/>
      <path d="M40 107q-14 30 5 58m135-58q14 30-5 58" fill="none" stroke="#d8b75e" strokeWidth="3"/>
    </g>}
    {avatar === "core" && <g className="jp-character jp-energy-character">
      <circle cx="110" cy="110" r="76" fill="#12315a" opacity=".28" filter="url(#jp-soft-shadow)"/>
      <g className="jp-core-orbit"><ellipse cx="110" cy="110" rx="91" ry="34" fill="none" stroke="#36eaff" strokeWidth="5" transform="rotate(-33 110 110)"/><ellipse cx="110" cy="110" rx="91" ry="34" fill="none" stroke="#8c64ff" strokeWidth="4" transform="rotate(54 110 110)"/><ellipse cx="110" cy="110" rx="69" ry="25" fill="none" stroke="#8defff" strokeWidth="2" transform="rotate(90 110 110)"/></g>
      <circle cx="110" cy="110" r="53" fill="#102d56" stroke="#5ceaff" strokeWidth="4"/><circle cx="110" cy="110" r="42" fill="url(#jp-core)" filter="url(#jp-deep-glow)"/><circle cx="110" cy="110" r="25" fill="#f5ffff" opacity=".94"/><circle cx="110" cy="110" r="13" fill="#75dfff"/>
      <g className="jp-core-arms"><path d="M48 105Q18 70 33 44q23 16 31 42m108 19q30-35 15-61-23 16-31 42" fill="none" stroke="#59e9ff" strokeWidth="9" strokeLinecap="round"/><path d="M53 107Q15 124 34 157m133-50q38 17 19 50" fill="none" stroke="#9c7bff" strokeWidth="7" strokeLinecap="round"/></g>
      <g fill="#d8ffff" filter="url(#jp-deep-glow)"><circle cx="32" cy="69" r="5"/><circle cx="184" cy="69" r="5"/><circle cx="48" cy="176" r="4"/><circle cx="174" cy="174" r="4"/><circle cx="110" cy="17" r="4"/></g>
    </g>}
    {avatar === "robot" && <g className="jp-character">
      <g className="jp-robot-antenna"><path d="M110 39V22" stroke="#a9e8d8" strokeWidth="7" strokeLinecap="round"/><circle cx="110" cy="17" r="9" fill="#9bf2d2" stroke="#e8fff6" strokeWidth="3"/></g>
      <g className="jp-robot-arms"><path d="M48 111q-26 1-27 28l15 14 20-21m116-21q26 1 27 28l-15 14-20-21" fill="none" stroke="url(#jp-shell)" strokeWidth="16" strokeLinecap="round"/><path d="m30 146-7 17m171-17 7 17" stroke="#8debd0" strokeWidth="7" strokeLinecap="round"/></g>
      <rect x="43" y="42" width="134" height="133" rx="42" fill="url(#jp-shell)" stroke="#e7ffff" strokeWidth="3"/><path d="M54 57q56-27 112 0" fill="none" stroke="#fff" strokeWidth="5" opacity=".8"/>
      <rect x="55" y="67" width="110" height="72" rx="25" fill="url(#jp-visor)" stroke="#5b8290" strokeWidth="3"/>
      <g className="jp-robot-eyes"><path d="M77 91q10-15 20 0v15q-10 13-20 0Z" fill="#9af6d7" filter="url(#jp-deep-glow)"/><path d="M123 91q10-15 20 0v15q-10 13-20 0Z" fill="#65dfff" filter="url(#jp-deep-glow)"/><path d="M88 121q22 11 44 0" fill="none" stroke="#a9ffe6" strokeWidth="3" strokeLinecap="round"/></g>
      <rect x="81" y="151" width="58" height="9" rx="4" fill="#769b9c"/><circle cx="68" cy="158" r="4" fill="#a3f6d7"/><circle cx="152" cy="158" r="4" fill="#70dfff"/>
    </g>}
  </svg>;
}

export function AvatarFigure({ avatar = "core", state = "idle", size = 112, className = "" }) {
  return <div className={\`jp-avatar jp-avatar-\${avatar} jp-avatar-\${state} \${className}\`} style={{ width: size, height: size }}>
    <span className="jp-avatar-aura"/><AvatarArtwork avatar={avatar} state={state}/><span className="jp-avatar-spark jp-spark-one"/><span className="jp-avatar-spark jp-spark-two"/>
  </div>;
}

export default function AvatarOnboarding({ initialAvatar = "core", onComplete }) {
  const [avatar, setAvatar] = useState(initialAvatar);
  const [phase, setPhase] = useState("selection");
  const [step, setStep] = useState(0);
  const [avatarState, setAvatarState] = useState("idle");
  const speechRef = useRef(null);
  const finishedRef = useRef(false);
  const finishTimer = useRef(null);
  const minimizeAndFinish = () => {
    if (finishedRef.current) return;
    finishedRef.current = true;
    window.speechSynthesis?.cancel?.();
    setPhase("minimizing");
    setAvatarState("minimize");
    finishTimer.current = window.setTimeout(() => onComplete(avatar), 1050);
  };
  useEffect(() => () => {
    window.speechSynthesis?.cancel?.();
    if (finishTimer.current) window.clearTimeout(finishTimer.current);
  }, []);
  useEffect(() => {
    if (phase !== "tour" || finishedRef.current) return;
    setAvatarState(step === 0 ? "greeting" : step === 1 ? "expressive_cue" : "talking");
    if (!( "speechSynthesis" in window) || !window.SpeechSynthesisUtterance) {
      const timer = window.setTimeout(() => step < JUSTCHAT_TOUR.length - 1 ? setStep(step + 1) : minimizeAndFinish(), Math.max(4200, JUSTCHAT_TOUR[step].length * 48));
      return () => window.clearTimeout(timer);
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(JUSTCHAT_TOUR[step]);
    utterance.lang = "pt-BR"; utterance.rate = 1.02;
    utterance.pitch = avatar === "owl" ? .94 : avatar === "robot" ? 1.08 : 1;
    speechRef.current = utterance;
    utterance.onend = () => {
      if (finishedRef.current) return;
      if (step < JUSTCHAT_TOUR.length - 1) setStep(value => value + 1); else minimizeAndFinish();
    };
    utterance.onerror = () => {
      if (finishedRef.current) return;
      finishTimer.current = window.setTimeout(() => step < JUSTCHAT_TOUR.length - 1 ? setStep(step + 1) : minimizeAndFinish(), Math.max(3800, JUSTCHAT_TOUR[step].length * 45));
    };
    window.speechSynthesis.speak(utterance);
    return () => { utterance.onend = null; utterance.onerror = null; };
  }, [phase, step, avatar]);
  const beginTour = id => {
    setAvatar(id);
    try { localStorage.setItem("jp-avatar-selected", JSON.stringify(id)); } catch {}
    setPhase("tour"); setStep(0);
  };
  return <div className={\`jp-onboarding jp-onboarding-\${phase}\`}>
    <div className="jp-onboarding-top"><span className="jp-brand-mark"><Sparkles size={17}/> JUSTCHAT</span>{phase !== "selection" && <button className="jp-skip" onClick={minimizeAndFinish}><SkipForward size={15}/> Pular tour</button>}</div>
    {phase === "selection" ? <div className="jp-selection">
      <div className="jp-intro"><small>INNOVA XR · JUSTPAY.AI</small><h1>Escolha seu<br/><em>assistente inteligente.</em></h1><p>Selecione o personagem que vai acompanhar você no JustChat. Essa escolha pode ser alterada futuramente.</p></div>
      <div className="jp-avatar-grid">{Object.values(AVATAR_CONFIG).map(item => <button key={item.id} className={\`jp-avatar-option \${avatar === item.id ? "selected" : ""}\`} onClick={() => setAvatar(item.id)}><AvatarFigure avatar={item.id} state="idle" size={124}/><span>{item.title}</span><small>{item.id === "fox" ? "Ágil · Estratégica" : item.id === "owl" ? "Analítica · Confiável" : item.id === "core" ? "Neutra · Adaptável" : "Prático · Acolhedor"}</small>{avatar === item.id && <i><Check size={14}/></i>}</button>)}</div>
      <button className="jp-primary" onClick={() => beginTour(avatar)}>ESCOLHER E CONTINUAR <ArrowRight size={17}/></button>
    </div> : <div className="jp-tour"><div className="jp-tour-avatar"><AvatarFigure avatar={avatar} state={avatarState} size={phase === "minimizing" ? 42 : 190}/></div><div className="jp-tour-copy"><small>JUSTCHAT · APRESENTAÇÃO {Math.min(step + 1, 4)} / 4</small><div className="jp-tour-bubble">{phase === "minimizing" ? "Indo para o JustChat…" : JUSTCHAT_TOUR[step]}</div>{phase === "tour" && <div className="jp-tour-progress"><i style={{ width: ((step + 1) / 4 * 100) + "%" }}/></div>}</div></div>}
    <div className="jp-onboarding-footer">INNOVA XR · TECHNOLOGY SOLUTIONS</div>
  </div>;
}
