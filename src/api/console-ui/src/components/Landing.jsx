import { useEffect, useRef, useState } from "react";
import { REPO_URL } from "./Topbar.jsx";

const DOCS_URL = REPO_URL + "/blob/main/docs/architecture.md";

function FeatureIcon({ kind }) {
  const common = { fill: "none", stroke: "currentColor", strokeWidth: "1.5", strokeLinecap: "round", strokeLinejoin: "round" };
  if (kind === "memory") {
    return (
      <svg viewBox="0 0 20 20" aria-hidden="true" focusable="false">
        <path {...common} d="M4 6.5c0-1.7 2.7-3 6-3s6 1.3 6 3-2.7 3-6 3-6-1.3-6-3Zm0 0v3.5c0 1.7 2.7 3 6 3s6-1.3 6-3V6.5M4 10v3.5c0 1.7 2.7 3 6 3s6-1.3 6-3V10" />
      </svg>
    );
  }
  if (kind === "shield") {
    return (
      <svg viewBox="0 0 20 20" aria-hidden="true" focusable="false">
        <path {...common} d="M10 2.5 4 5v4.5c0 3.6 2.4 6.4 6 8 3.6-1.6 6-4.4 6-8V5l-6-2.5Zm-2.3 7.6 1.7 1.7 3-3.2" />
      </svg>
    );
  }
  if (kind === "tenant") {
    return (
      <svg viewBox="0 0 20 20" aria-hidden="true" focusable="false">
        <path {...common} d="M10 2.5 17 6v8l-7 3.5L3 14V6l7-3.5Zm0 0v15M3 6l7 3.5L17 6M7.5 4.3l7 3.5v4.4" />
      </svg>
    );
  }
  return (
    <svg viewBox="0 0 20 20" aria-hidden="true" focusable="false">
      <path {...common} d="M10 2.5 12.2 7l4.9.6-3.6 3.4.9 4.9L10 13.5l-4.4 2.4.9-4.9L2.9 7.6 7.8 7 10 2.5Zm-2.3 7.4 1.7 1.7 3-3.2" />
    </svg>
  );
}

function ArrowRight() {
  return (
    <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <path d="M3 8h9M8.5 4.5 12 8l-3.5 3.5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function Stat({ value, suffix = "", label, note }) {
  const ref = useRef(null);
  const [shown, setShown] = useState(0);

  useEffect(() => {
    const el = ref.current;
    const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce || !el || !("IntersectionObserver" in window)) {
      setShown(value);
      return undefined;
    }
    let raf = 0;
    let started = false;
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting || started) return;
          started = true;
          observer.disconnect();
          const startedAt = performance.now();
          const duration = 900;
          const tick = (now) => {
            const progress = Math.min(1, (now - startedAt) / duration);
            setShown(Math.round(value * (1 - Math.pow(1 - progress, 3))));
            if (progress < 1) raf = requestAnimationFrame(tick);
          };
          raf = requestAnimationFrame(tick);
        });
      },
      { threshold: 0.4 }
    );
    observer.observe(el);
    return () => {
      observer.disconnect();
      cancelAnimationFrame(raf);
    };
  }, [value]);

  return (
    <div className="stat" ref={ref}>
      <strong>
        {shown}
        {suffix}
      </strong>
      <span>{label}</span>
      {note && <em>{note}</em>}
    </div>
  );
}

const FEATURES = [
  {
    kind: "memory",
    title: "Remembers across sessions",
    text: "Profile, episode, and procedure memory with TTL and supersede. A new thread recalls the user with only their id and the question — no chat history.",
  },
  {
    kind: "shield",
    title: "Refuses secrets, audits everything",
    text: "Credential-like text gets a 422 and an audit event. Every read, write, forget, export, and refusal is recorded for the tenant, and users can export or forget their data.",
  },
  {
    kind: "tenant",
    title: "Runs inside your Azure tenant",
    text: "Cosmos DB, Container Apps, Microsoft Foundry, Key Vault, and managed identity in 12 Bicep modules. Add private networking, API Management, and Front Door when you need them.",
  },
  {
    kind: "gate",
    title: "Proven by an eval gate",
    text: "Six golden scenarios run in CI on every push. Recall accuracy must stay at or above 0.9, and stale-memory violations must stay at zero, or the build fails.",
  },
];

const STACK = [
  "Microsoft Foundry",
  "Azure Cosmos DB",
  "Azure Container Apps",
  "Microsoft Entra ID",
  "Azure Key Vault",
  "Azure AI Search",
  "Bicep + azd",
  "Model Context Protocol",
];

export default function Landing() {
  return (
    <>
      <section className="hero" id="top">
        <div className="shell hero-grid">
          <div className="hero-copy" data-reveal>
            <span className="eyebrow">Open source · MIT · Azure reference stack</span>
            <h1>
              Memory for <span className="hero-accent">Azure AI agents.</span>
            </h1>
            <p className="hero-tagline">Agents remember. Enterprises scale.</p>
            <p className="hero-text">
              Ecosphere is a governed memory layer for Microsoft Foundry. Your agents recall each user across sessions,
              refuse secrets, audit every read, and ship as Bicep that runs inside your own Azure tenant.
            </p>
            <div className="hero-actions">
              <a className="btn primary lg" href="#demo">
                Try the live demo
                <ArrowRight />
              </a>
              <a className="btn ghost lg" href={REPO_URL} target="_blank" rel="noreferrer">
                Read the code
              </a>
            </div>
            <p className="hero-facts">No Azure account needed · Python 3.11+ · 0 keys, managed identity everywhere</p>
          </div>
          <a className="hero-visual" href="#demo" aria-label="Scroll to the live demo" data-reveal>
            <img
              src="/console/hero-globe.svg"
              alt="Ecosphere animated globe: a wireframe sphere of connected memory nodes with orbiting rings"
              width="700"
              height="540"
            />
          </a>
        </div>
      </section>

      <section className="stats-wrap" aria-label="Verified numbers">
        <div className="shell stats" data-reveal>
          <Stat value={111} label="tests passing" note="unit and API" />
          <Stat value={6} suffix="/6" label="eval gate" note="recall 1.00 · stale 0" />
          <Stat value={12} label="Bicep modules" note="compile with 0 errors" />
          <Stat value={7} label="MCP tools" note="one HTTP endpoint" />
          <Stat value={0} label="keys stored" note="managed identity" />
        </div>
      </section>

      <section className="section" id="why">
        <div className="shell">
          <div className="section-head" data-reveal>
            <span className="eyebrow">Why Ecosphere</span>
            <h2>Memory is a product problem, not a prompt trick.</h2>
            <p>
              Chat history forgets. Prompts leak. Every team rebuilds the same glue. Ecosphere gives your agents a place
              to remember, and your platform team the controls to allow it.
            </p>
          </div>
          <div className="features">
            {FEATURES.map((feature) => (
              <article key={feature.kind} className="feature" data-reveal>
                <span className="feature-icon">
                  <FeatureIcon kind={feature.kind} />
                </span>
                <h3>{feature.title}</h3>
                <p>{feature.text}</p>
              </article>
            ))}
          </div>
          <div className="stack" data-reveal>
            <span className="stack-label">Built for the Azure stack</span>
            <div className="stack-items">
              {STACK.map((name) => (
                <span key={name} className="chip-static">
                  {name}
                </span>
              ))}
            </div>
          </div>
        </div>
      </section>
    </>
  );
}

export function Vision() {
  return (
    <section className="vision" id="vision">
      <div className="shell" data-reveal>
        <span className="eyebrow">The vision</span>
        <h2 className="vision-line">
          Agents remember. <span className="hero-accent">Enterprises scale.</span>
        </h2>
        <p className="vision-text">
          Every company will run many agents. The ones people trust will be the ones that remember them — safely,
          cheaply, inside the company&apos;s own cloud. Ecosphere is our answer: small enough to read in an afternoon,
          complete enough to start a platform on.
        </p>
        <div className="vision-actions">
          <a className="btn primary lg" href="#demo">
            Try the live demo
            <ArrowRight />
          </a>
          <a className="btn ghost lg" href={DOCS_URL} target="_blank" rel="noreferrer">
            Read the architecture
          </a>
        </div>
        <p className="vision-note">Built in the open. Runs in your tenant. Ready for your next review.</p>
      </div>
    </section>
  );
}
