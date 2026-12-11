import { useEffect, useRef, useState } from "react";
import { ArrowRight, Check, SkipForward, Sparkles } from "lucide-react";
import Avatar3DViewer from "./Avatar3DViewer.jsx";
import { AVATAR_CONFIG, JUSTCHAT_TOUR } from "./justchat.config.js";

export function AvatarFigure({ avatar = "core", state = "idle", size = 112, className = "" }) {
  return <Avatar3DViewer avatar={avatar} state={state} className={className} style={{ width: size, height: size }} />;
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
    setAvatarState(step === 0 ? "greeting" : step === 3 ? "minimize" : "talking");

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
      finishTimer.current = window.setTimeout(() => step < JUSTCHAT_TOUR.length - 1 ? setStep(step + 1) : minimizeAndFinish(), Math.max(3800, JUSTCHAT_TOUR[step].length * 45));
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

  return (
    <div className={`jp-onboarding jp-onboarding-${phase}`}>
      <div className="jp-onboarding-top">
        <span className="jp-brand-mark"><Sparkles size={17}/> JUSTCHAT 3D</span>
        {phase !== "selection" && <button className="jp-skip" onClick={minimizeAndFinish}><SkipForward size={15}/> Pular tour</button>}
      </div>
      {phase === "selection" ? (
        <div className="jp-selection">
          <div className="jp-intro">
            <small>INNOVA XR · JUSTPAY.AI</small>
            <h1>Escolha seu<br/><em>assistente inteligente.</em></h1>
            <p>Selecione o personagem que vai acompanhar você no JustChat. Essa escolha pode ser alterada futuramente.</p>
          </div>
          <div className="jp-avatar-grid">
            {Object.values(AVATAR_CONFIG).map(item => (
              <button key={item.id} className={`jp-avatar-option ${avatar === item.id ? "selected" : ""}`} onClick={() => setAvatar(item.id)}>
                <Avatar3DViewer avatar={item.id} state="idle" className="jp-avatar-card-viewer" />
                <span>{item.title}</span>
                <small>{item.id === "fox" ? "Ágil · Estratégica" : item.id === "owl" ? "Analítica · Confiável" : item.id === "core" ? "Neutra · Adaptável" : "Prático · Acolhedor"}</small>
                {avatar === item.id && <i><Check size={14}/></i>}
              </button>
            ))}
          </div>
          <button className="jp-primary" onClick={() => beginTour(avatar)}>ESCOLHER E CONTINUAR <ArrowRight size={17}/></button>
        </div>
      ) : (
        <div className="jp-tour">
          <div className="jp-tour-avatar">
            <Avatar3DViewer avatar={avatar} state={avatarState} className="jp-avatar-tour-viewer" />
          </div>
          <div className="jp-tour-copy">
            <small>JUSTCHAT · APRESENTAÇÃO {Math.min(step + 1, 4)} / 4</small>
            <div className="jp-tour-bubble">{phase === "minimizing" ? "Indo para o JustChat…" : JUSTCHAT_TOUR[step]}</div>
            {phase === "tour" && <div className="jp-tour-progress"><i style={{ width: ((step + 1) / 4 * 100) + "%" }}/></div>}
          </div>
        </div>
      )}
      <div className="jp-onboarding-footer">INNOVA XR · TECHNOLOGY SOLUTIONS</div>
    </div>
  );
}
