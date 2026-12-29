import { useEffect, useRef, useState } from "react";
import { REPO_URL } from "./Topbar.jsx";
import Quickstart from "./Quickstart.jsx";
import { Pitch, Customers, Pricing, LoopSection, ForkSection } from "./PitchSections.jsx";

const DOCS_URL = REPO_URL + "/blob/main/docs/architecture.md";
const CHECKLIST_URL = REPO_URL + "/blob/main/docs/release-checklist.md";
const QUICKSTART_CMD = "git clone https://github.com/NatwarUpadhyay/azure-ecosphere.git\ncd azure-ecosphere && make demo";

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    try {
      const area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      const ok = document.execCommand("copy");
      area.remove();
      return ok;
    } catch {
      return false;
    }
  }
}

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

// A soft highlight follows the pointer across a feature card. CSS handles the
// paint; the CSP-safe CSS custom properties only move the light.
function SpotlightCard({ className = "", children }) {
  function onPointerMove(event) {
    if (event.pointerType === "touch") return;
    const el = event.currentTarget;
    const rect = el.getBoundingClientRect();
    el.style.setProperty("--mx", `${event.clientX - rect.left}px`);
    el.style.setProperty("--my", `${event.clientY - rect.top}px`);
  }
  return (
    <article className={"feature spotlight " + className} data-reveal onPointerMove={onPointerMove}>
      {children}
    </article>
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

const PROOF = [
  { label: "Architecture decisions", meta: "13 ADRs", href: REPO_URL + "/tree/main/docs/adr" },
  { label: "Architecture roadmap", meta: "HLD · LLD", href: REPO_URL + "/blob/main/docs/architecture-roadmap.md" },
  { label: "Eval golden set", meta: "6 scenarios", href: REPO_URL + "/tree/main/evals" },
  { label: "Release notes", meta: "v1.8.0", href: REPO_URL + "/releases/tag/v1.8.0" },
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

const BEFORE = [
  "Every new chat starts from zero, so the user repeats themselves.",
  "An old preference outlives the new one, and nobody notices.",
  "A pasted password lands in the message history.",
  "“Delete my data” becomes a support ticket.",
  "No one can say who read a memory, or when.",
];

const AFTER = [
  "A new session recalls the user from their id and the question alone.",
  "A new value supersedes the old one on the same key.",
  "Secret-like text gets a 422 and an audit event.",
  "Forget and export are one API call each, per user.",
  "Every read, write, forget, export, and refusal is in the audit log.",
];

const FAQS = [
  {
    q: "Is this just RAG with a nicer name?",
    a: "No. RAG searches documents. Ecosphere stores small facts about a user over time: what they prefer, what happened last time, how they want a task done. It supersedes old values, expires them, and keeps an audit trail. Search over documents is one optional step, not the product.",
  },
  {
    q: "Do I need an Azure account to try it?",
    a: "No. Local mode runs with an in-memory store and deterministic answers. Every button in the live demo calls the real API at /v1/memory/*. You only need Azure for the cloud deployment and real model answers.",
  },
  {
    q: "Is it production ready?",
    a: "The open-source 1.8.0 release is verified locally: 334 backend tests and 49 frontend tests, 98% branch coverage, memory eval 6/6, planner eval 12/12, and the console checked in a browser. ROI figures in the docs are illustrative assumptions, not measured results. A live Azure deployment is not verified yet. The cloud gates — azd up, Foundry models, Cosmos vector search, failover, cost — are listed in docs/release-checklist.md for your subscription.",
  },
  {
    q: "What does the multi-agent team do?",
    a: "Six agents — policy, router, memory, context, planner, and synthesizer — handle one message in a bounded chain with a visible handoff after each step. The Agent team tab in the demo shows the whole trace. No agent deploys anything: the planner proposes a plan, and a second user approves it. By default every agent is deterministic, so you can test it with no model and no Azure account. v1.6.0 adds an optional Foundry model synthesizer that falls back to the deterministic answer, parallel context and planner workers, per-hop run checkpoints with resume, one depth-1 helper, and per-agent tool allow-lists.",
  },
  {
    q: "What is the VC swarm?",
    a: "A seventh console tab runs 50 venture-capital critic personas (C01–C50). Each gives one criticism and demands two features; the swarm ranks all 50 demanded features by weighted demand, and every row has a Run button that calls the real API. It is a deterministic criticism engine on live local state, not 50 model calls and not real investor feedback. The 50 features are evidence, pricing models, security and compliance maps, reliability runbooks, agent governance checks, memory quality scans, developer snippets, sales drafts, launch assets, and UI checklists. Money and ROI outputs are clearly labeled assumptions; live Azure, cost, certifications, and customer traction are still not verified.",
  },
  {
    q: "How is it priced, and who pays?",
    a: "The MIT core is free. Proposed 2026 list prices (not yet validated; there are zero paying customers today): a $5,000 paid 30-day pilot, $1,500/month Team for up to 500 users, and $40,000+/year Enterprise from 1,500 users. Azure consumption is billed by the customer's own subscription. The buyers are AI-native startups, regulated enterprises, system integrators, and students who fork the repo. See the Pricing section and docs/pitch-and-pricing.md for the full model.",
  },
  {
    q: "Can I call it from Claude, Cursor, VS Code, or Foundry?",
    a: "Yes. The same HTTP endpoint speaks plain REST and Model Context Protocol. Eight MCP tools: remember, recall, forget, list_memories, chat_turn, query_knowledge, review_memory, and plan_deployment. Any client that can call a tool or a URL can use it.",
  },
  {
    q: "Who can use the console, and how is it locked down?",
    a: "In Azure, Container Apps sits behind Microsoft Entra ID sign-in, and every request carries a tenant and a user id. The page itself loads nothing from a CDN: strict content security policy, no inline scripts, system fonts.",
  },
];

export default function Landing() {
  const [copied, setCopied] = useState(false);
  const timer = useRef(null);
  useEffect(() => () => clearTimeout(timer.current), []);

  async function copyQuickstart() {
    const ok = await copyText(QUICKSTART_CMD);
    setCopied(ok ? true : false);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setCopied(false), 2400);
  }

  return (
    <>
      <section className="hero" id="top">
        <div className="shell hero-grid">
          <div className="hero-copy">
            <span className="eyebrow eyebrow-release">
              <span className="release-dot" aria-hidden="true" />
              v1.8.0 · Open source · MIT · Azure reference stack
            </span>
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
              <button type="button" id="copy-quickstart" className="btn ghost lg" onClick={copyQuickstart}>
                <span aria-live="polite">{copied ? "Copied — paste in a terminal" : "Copy the quickstart"}</span>
              </button>
              <a className="btn ghost lg" href={REPO_URL} target="_blank" rel="noreferrer">
                Read the code
              </a>
            </div>
            <p className="hero-facts">No Azure account needed · Python 3.11+ · 0 keys, managed identity everywhere</p>
          </div>
          <a className="hero-visual" href="#demo" aria-label="Scroll to the live demo">
            <img
              src="/console/hero-globe.svg"
              alt="Ecosphere animated globe: a wireframe sphere of connected memory nodes with orbiting rings"
              width="700"
              height="540"
              fetchPriority="high"
              decoding="async"
            />
          </a>
        </div>
      </section>

      <section className="stats-wrap" aria-label="Verified numbers">
        <div className="shell stats" data-reveal>
          <Stat value={383} label="tests passing" note="334 backend · 49 frontend" />
          <Stat value={18} suffix="/18" label="eval scenarios" note="memory 6 · planner 12" />
          <Stat value={12} label="Bicep modules" note="compile with 0 errors" />
          <Stat value={8} label="MCP tools" note="one HTTP endpoint" />
          <Stat value={0} label="keys stored" note="managed identity" />
        </div>
      </section>

      <section className="section pitch-band" aria-label="Before and after Ecosphere">
        <div className="shell">
          <div className="pitch" data-reveal>
            <div className="pitch-col pitch-without">
              <span className="pitch-label">
                <span className="pitch-mark" aria-hidden="true">×</span> Without Ecosphere
              </span>
              <h3>Every new session starts from zero.</h3>
              <ul>
                {BEFORE.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </div>
            <div className="pitch-col pitch-with">
              <span className="pitch-label">
                <span className="pitch-mark" aria-hidden="true">✓</span> With Ecosphere
              </span>
              <h3>The agent remembers, and you can prove it.</h3>
              <ul>
                {AFTER.map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </div>
          </div>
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
            <SpotlightCard className="feature-wide">
              <div className="feature-wide-copy">
                <span className="feature-icon">
                  <FeatureIcon kind="memory" />
                </span>
                <h3>{FEATURES[0].title}</h3>
                <p>{FEATURES[0].text}</p>
              </div>
              <figure className="feature-mock" aria-label="Sample turn from the live demo: the agent recalls a saved currency preference in a new session">
                <div className="mock-head">
                  <span className="pill pill-type">profile / currency</span>
                  <span className="mock-meta">score 0.69</span>
                </div>
                <p className="mock-ask">“Which currency should I use?”</p>
                <p className="mock-answer">
                  “You prefer <strong>EUR</strong> and short answers.”
                </p>
                <div className="mock-foot">
                  <span className="pill pill-ok">recalled from memory</span>
                  <span className="mock-meta">new session · no chat history</span>
                </div>
                <figcaption>Sample turn from the live demo below.</figcaption>
              </figure>
            </SpotlightCard>
            {FEATURES.slice(1).map((feature) => (
              <SpotlightCard key={feature.kind}>
                <span className="feature-icon">
                  <FeatureIcon kind={feature.kind} />
                </span>
                <h3>{feature.title}</h3>
                <p>{feature.text}</p>
              </SpotlightCard>
            ))}
            <article className="feature feature-links" data-reveal>
              <h3>Read the proof</h3>
              <ul className="links-list">
                {PROOF.map((item) => (
                  <li key={item.href}>
                    <a href={item.href} target="_blank" rel="noreferrer">
                      <span>{item.label}</span>
                      <span className="links-meta">{item.meta}</span>
                      <ArrowRight />
                    </a>
                  </li>
                ))}
              </ul>
            </article>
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

      <Pitch />
      <Customers />
      <Pricing />
      <LoopSection />
      <ForkSection />

      <Quickstart />
    </>
  );
}

export function Faq() {
  return (
    <section className="section faq" id="faq">
      <div className="shell faq-grid">
        <div className="section-head faq-head" data-reveal>
          <span className="eyebrow">Questions</span>
          <h2>Straight answers, no fine print.</h2>
          <p>
            What Ecosphere is, what it needs, and what is still open. The release checklist holds the same list in
            full.
          </p>
          <a className="text-link" href={CHECKLIST_URL} target="_blank" rel="noreferrer">
            Read the release checklist
            <ArrowRight />
          </a>
        </div>
        <div className="faq-list" data-reveal>
          {FAQS.map((item) => (
            <details key={item.q} className="faq-item">
              <summary>
                <span>{item.q}</span>
                <span className="faq-plus" aria-hidden="true" />
              </summary>
              <p>{item.a}</p>
            </details>
          ))}
        </div>
      </div>
    </section>
  );
}

export function Vision() {
  return (
    <section className="vision" id="vision">
      <div className="shell" data-reveal>
        <span className="eyebrow">The vision</span>
        <h2 className="vision-line">
          Memory your enterprise can <span className="hero-accent">trust.</span>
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
