import { useEffect, useState } from "react";
import Logo from "../Logo.jsx";

function PlayIcon() {
  return (
    <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <path d="M5 3.5v9l7-4.5-7-4.5Z" fill="currentColor" />
    </svg>
  );
}

export default function Topbar({ tenant, user, onTenant, onUser, health, onRunDemo, demoRunning }) {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header className={"topbar" + (scrolled ? " is-scrolled" : "")}>
      <div className="shell topbar-inner">
        <div className="brand">
          <Logo />
          <div className="brand-text">
            <h1>Ecosphere</h1>
            <p>Personalized Cloud Harness</p>
          </div>
        </div>
        <div className="session">
          <label className="field-inline">
            Tenant
            <input value={tenant} onChange={(e) => onTenant(e.target.value)} spellCheck="false" autoComplete="off" />
          </label>
          <label className="field-inline">
            User
            <input value={user} onChange={(e) => onUser(e.target.value)} spellCheck="false" autoComplete="off" />
          </label>
          <span id="health" className={"pill pill-status " + (health.ok ? "pill-ok" : "pill-warn")}>
            {health.text}
          </span>
          <button id="run-demo" className="btn primary" onClick={onRunDemo} disabled={demoRunning}>
            {!demoRunning && <PlayIcon />}
            <span className="btn-label">{demoRunning ? "Running…" : "Run full demo"}</span>
          </button>
        </div>
      </div>
      <div className="scroll-progress" aria-hidden="true" />
    </header>
  );
}
