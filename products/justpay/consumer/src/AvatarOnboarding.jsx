import { useEffect, useRef, useState } from "react";
import { ArrowRight, Check, ChevronLeft, SkipForward, Sparkles } from "lucide-react";
import { AVATAR_CONFIG, JUSTCHAT_TOUR } from "./justchat.config.js";

export function AvatarFigure({ avatar = "core", state = "idle", size = 112, className = "" }) {
  const common = { className: "jp-avatar-svg", viewBox: "0 0 180 180", role: "img", "aria-label": AVATAR_CONFIG[avatar]?.title || "Assistente JustChat" };
  return <div className={`jp-avatar jp-avatar-${avatar} jp-avatar-${state} ${className}`} style={{ width: size, height: size }}>
    <svg {...common}>
      <defs>
        <linearGradient id={`jp-grad-${avatar}`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={AVATAR_CONFIG[avatar]?.accent || "#56dfff"}/><stop offset="1" stopColor="#6558f5"/></linearGradient>
        <filter id={`jp-glow-${avatar}`} x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
      </defs>
      {avatar === "fox" && <g filter="url(#jp-glow-fox)">
        <path d="M39 68 49 18 82 43 98 43 131 18 141 68 151 102 132 145 90 160 48 145 29 102Z" fill="#101d35" stroke="#35d9ff" strokeWidth="3"/>
        <path d="m49 25 27 23-24 30Z M131 25 104 48l24 30Z" fill="#263d62" stroke="#7b67f4" strokeWidth="2"/>
        <path d="M45 83 79 67 89 96 70 111Z M135 83 101 67 91 96 110 111Z" fill="#0b1224" stroke="#45e2ff" strokeWidth="2"/>
        <path d="M73 117 90 109 107 117 90 137Z" fill="#243a5b" stroke="#8c6cff" strokeWidth="2"/>
        <path d="m57 91 21-9m45 9-21-9M65 132l20 9m30-9-20 9" stroke="#38dcff" strokeWidth="3" strokeLinecap="round"/>
        <path d="M81 103h5m8 0h5" stroke="#e8fbff" strokeWidth="4" strokeLinecap="round"/>
      </g>}
      {avatar === "owl" && <g filter="url(#jp-glow-owl)">
        <path d="m38 70 7-42 36 25h18l36-25 7 42 3 38q-7 43-55 52-48-9-55-52Z" fill="#1b2c3a" stroke="#4cbad0" strokeWidth="3"/>
        <path d="m45 34 29 22-23 24Z M135 34l-29 22 23 24Z" fill="#294353" stroke="#d8b45e" strokeWidth="3"/>
        <ellipse cx="66" cy="88" rx="29" ry="32" fill="#13202b" stroke="#d6b85d" strokeWidth="4"/>
        <ellipse cx="114" cy="88" rx="29" ry="32" fill="#13202b" stroke="#d6b85d" strokeWidth="4"/>
        <circle cx="67" cy="89" r="16" fill="#164a64" stroke="#53d5ed" strokeWidth="3"/><circle cx="113" cy="89" r="16" fill="#164a64" stroke="#53d5ed" strokeWidth="3"/>
        <circle cx="67" cy="89" r="6" fill="#e9c56e"/><circle cx="113" cy="89" r="6" fill="#e9c56e"/>
        <path d="m81 111 9 14 9-14Z" fill="#e9b85e"/><path d="M54 136q36 17 72 0" fill="none" stroke="#3d879a" strokeWidth="4" strokeLinecap="round"/>
      </g>}
      {avatar === "core" && <g filter="url(#jp-glow-core)">
        <ellipse cx="90" cy="90" rx="68" ry="27" fill="none" stroke="#3bdbff" strokeWidth="4" transform="rotate(-28 90 90)"/>
        <ellipse cx="90" cy="90" rx="68" ry="27" fill="none" stroke="#7968ff" strokeWidth="3" transform="rotate(52 90 90)"/>
        <circle cx="90" cy="90" r="40" fill="#102b50" stroke="#7deaff" strokeWidth="4"/>
        <circle cx="90" cy="90" r="27" fill="url(#jp-grad-core)" opacity=".85"/><circle cx="90" cy="90" r="13" fill="#f4ffff"/>
        <path d="M90 28v15m0 94v15M28 90h15m94 0h15" stroke="#8eefff" strokeWidth="3" strokeLinecap="round"/>
        <circle cx="35" cy="55" r="4" fill="#8e7aff"/><circle cx="145" cy="125" r="4" fill="#51e4ff"/>
      </g>}
      {avatar === "robot" && <g filter="url(#jp-glow-robot)">
        <path d="M90 20v17" stroke="#9beed0" strokeWidth="5" strokeLinecap="round"/><circle cx="90" cy="16" r="7" fill="#8cf0c6"/>
        <rect x="34" y="42" width="112" height="105" rx="32" fill="#e7f0ed" stroke="#8bd8c5" strokeWidth="3"/>
        <rect x="47" y="60" width="86" height="57" rx="20" fill="#101d2a" stroke="#456a76" strokeWidth="3"/>
        <ellipse cx="70" cy="87" rx="8" ry="11" fill="#83f0c3"/><ellipse cx="110" cy="87" rx="8" ry="11" fill="#63cfff"/>
        <path d="M75 105q15 9 30 0" fill="none" stroke="#a8f7df" strokeWidth="3" strokeLinecap="round"/>
        <path d="M22 83h12m112 0h12M57 147v12m66-12v12" stroke="#8bd8c5" strokeWidth="6" strokeLinecap="round"/>
        <rect x="66" y="126" width="48" height="9" rx="4" fill="#a8c8c4"/>
      </g>}
    </svg>
    <span className="jp-avatar-aura"/>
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
    finishTimer.current = window.setTimeout(() => onComplete(avatar), 720);
  };

  useEffect(() => () => {
    window.speechSynthesis?.cancel?.();
    if (finishTimer.current) window.clearTimeout(finishTimer.current);
  }, []);

  useEffect(() => {
    if (phase !== "tour" || finishedRef.current) return;
    setAvatarState(step === 0 ? "greeting" : "talking");
    if (!("speechSynthesis" in window) || !window.SpeechSynthesisUtterance) {
      const timer = window.setTimeout(() => step < JUSTCHAT_TOUR.length - 1 ? setStep(step + 1) : minimizeAndFinish(), Math.max(4200, JUSTCHAT_TOUR[step].length * 48));
      return () => window.clearTimeout(timer);
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(JUSTCHAT_TOUR[step]);
    utterance.lang = "pt-BR";
    utterance.rate = 1.02;
    utterance.pitch = avatar === "owl" ? 0.94 : avatar === "robot" ? 1.08 : 1;
    speechRef.current = utterance;
    utterance.onend = () => {
      if (finishedRef.current) return;
      if (step < JUSTCHAT_TOUR.length - 1) setStep(value => value + 1);
      else minimizeAndFinish();
    };
    utterance.onerror = () => {
      if (finishedRef.current) return;
      const timer = window.setTimeout(() => step < JUSTCHAT_TOUR.length - 1 ? setStep(step + 1) : minimizeAndFinish(), Math.max(3800, JUSTCHAT_TOUR[step].length * 45));
      finishTimer.current = timer;
    };
    window.speechSynthesis.speak(utterance);
    return () => { utterance.onend = null; utterance.onerror = null; };
  }, [phase, step, avatar]);

  const beginTour = id => {
    setAvatar(id);
    try { localStorage.setItem("jp-avatar-selected", JSON.stringify(id)); } catch {}
    setPhase("tour");
    setStep(0);
  };

  return <div className={`jp-onboarding jp-onboarding-${phase}`}>
    <div className="jp-onboarding-top"><span className="jp-brand-mark"><Sparkles size={17}/> JUSTCHAT</span>{phase !== "selection" && <button className="jp-skip" onClick={minimizeAndFinish}><SkipForward size={15}/> Pular tour</button>}</div>
    {phase === "selection" ? <div className="jp-selection">
      <div className="jp-intro"><small>INNOVA XR · JUSTPAY.AI</small><h1>Escolha seu<br/><em>assistente inteligente.</em></h1><p>Selecione o personagem que vai acompanhar você no JustChat. Essa escolha pode ser alterada futuramente.</p></div>
      <div className="jp-avatar-grid">
        {Object.values(AVATAR_CONFIG).map(item => <button key={item.id} className={`jp-avatar-option ${avatar === item.id ? "selected" : ""}`} onClick={() => setAvatar(item.id)}>
          <AvatarFigure avatar={item.id} state="idle" size={116}/><span>{item.title}</span><small>{item.id === "fox" ? "Ágil · Estratégica" : item.id === "owl" ? "Analítica · Confiável" : item.id === "core" ? "Neutra · Adaptável" : "Prático · Acolhedor"}</small>
          {avatar === item.id && <i><Check size={14}/></i>}
        </button>)}
      </div>
      <button className="jp-primary" onClick={() => beginTour(avatar)}>ESCOLHER E CONTINUAR <ArrowRight size={17}/></button>
    </div> : <div className="jp-tour">
      <div className="jp-tour-avatar"><AvatarFigure avatar={avatar} state={avatarState} size={phase === "minimizing" ? 42 : 164}/></div>
      <div className="jp-tour-copy"><small>JUSTCHAT · APRESENTAÇÃO {Math.min(step + 1, 4)} / 4</small><div className="jp-tour-bubble">{phase === "minimizing" ? "Indo para o JustChat…" : JUSTCHAT_TOUR[step]}</div>
        {phase === "tour" && <div className="jp-tour-progress"><i style={{ width: ((step + 1) / 4 * 100) + "%" }}/></div>}
      </div>
    </div>}
    <div className="jp-onboarding-footer">INNOVA XR · TECHNOLOGY SOLUTIONS</div>
  </div>;
}
