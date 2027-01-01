import { useEffect, useRef, useState } from "react";
import { api, nextId, sleep } from "./api.js";
import Topbar from "./components/Topbar.jsx";
import Landing, { Faq, Vision } from "./components/Landing.jsx";
import FlowStrip, { FLOW_STEPS, initialFlow } from "./components/FlowStrip.jsx";
import ChatPanel from "./components/ChatPanel.jsx";
import MemoryPanel from "./components/MemoryPanel.jsx";
import EvalsPanel from "./components/EvalsPanel.jsx";
import PlannerPanel from "./components/PlannerPanel.jsx";
import ContextPanel from "./components/ContextPanel.jsx";
import TeamPanel from "./components/TeamPanel.jsx";
import VCPanel from "./components/VCPanel.jsx";
import ArchPanel from "./components/ArchPanel.jsx";
import OpsPanel from "./components/OpsPanel.jsx";
import LearnPanel from "./components/LearnPanel.jsx";
import Toast from "./components/Toast.jsx";

const TABS = [
  { id: "chat", label: "Agent demo" },
  { id: "team", label: "Agent team" },
  { id: "memory", label: "Memory & audit" },
  { id: "planner", label: "Cloud planner" },
  { id: "context", label: "Context" },
  { id: "evals", label: "Eval gate" },
  { id: "vc", label: "VC swarm" },
  { id: "arch", label: "Architecture" },
  { id: "ops", label: "Agent ops" },
  { id: "learn", label: "Learn & labs" },
];

const DEMO_SCRIPT = [
  "I prefer EUR currency and short answers.",
  "Which currency should I use?",
  "From now on I prefer USD currency.",
  "Which currency should I use?",
  "Forget my currency preference",
  "Which currency should I use?",
  "To review a pull request, check test coverage first, then new dependencies.",
  "Help me review a pull request",
  "password=hunter2",
];

export default function App() {
  const [tenant, setTenant] = useState("contoso");
  const [user, setUser] = useState("u_482");
  const [health, setHealth] = useState({ ok: false, text: "checking…" });
  const [tab, setTab] = useState("chat");
  // Tabs keep their state once visited: switching is instant and fetches nothing new.
  const [visitedTabs, setVisitedTabs] = useState({ chat: true });
  const [flow, setFlow] = useState(initialFlow);
  const [transcript, setTranscript] = useState([]);
  const [items, setItems] = useState([]);
  const [events, setEvents] = useState([]);
  const [evalResult, setEvalResult] = useState(null);
  const [demoRunning, setDemoRunning] = useState(false);
  const [evalsRunning, setEvalsRunning] = useState(false);
  const [toast, setToast] = useState(null);

  const sessionIdRef = useRef(null);
  const toastTimer = useRef(null);
  const tabRefs = useRef({});
  const identity = useRef({ tenant, user });

  /* ---------- Toast ---------- */
  function showToast(message, kind = "ok") {
    setToast({ message, kind, id: nextId() });
    clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast(null), 3200);
  }
  useEffect(() => () => clearTimeout(toastTimer.current), []);

  /* ---------- Data loaders ---------- */
  async function loadHealth(id = identity.current) {
    try {
      const data = await api("/healthz", id);
      setHealth({
        ok: true,
        text: `api ok · v${data.version} · ${data.store} store · ${data.answer_mode} answers`,
      });
    } catch {
      setHealth({ ok: false, text: "api unreachable" });
    }
  }

  async function loadItems(id = identity.current) {
    try {
      setItems(await api("/v1/memory/items", id));
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  async function loadAudit(id = identity.current) {
    try {
      setEvents(await api("/v1/memory/audit?limit=40", id));
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  useEffect(() => {
    loadHealth();
    loadItems();
    loadAudit();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /* ---------- Scroll reveal ---------- */
  useEffect(() => {
    const revealAll = () => document.querySelectorAll("[data-reveal]").forEach((n) => n.classList.add("is-visible"));
    if (!("IntersectionObserver" in window)) {
      revealAll();
      return undefined;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { rootMargin: "0px 0px -40px 0px", threshold: 0.05 }
    );
    const observeTree = (root) => {
      if (root.matches && root.matches("[data-reveal]:not(.is-visible)")) observer.observe(root);
      root.querySelectorAll("[data-reveal]:not(.is-visible)").forEach((n) => observer.observe(n));
    };
    observeTree(document.body);
    // Cards that render later (a built plan, an audit row) must reveal too, not stay hidden.
    const mutations = new MutationObserver((records) => {
      records.forEach((record) => {
        record.addedNodes.forEach((node) => {
          if (node.nodeType === 1) observeTree(node);
        });
      });
    });
    mutations.observe(document.body, { childList: true, subtree: true });
    return () => {
      observer.disconnect();
      mutations.disconnect();
    };
  }, [tab]);

  /* ---------- Tabs ---------- */
  function selectTab(next) {
    setTab(next);
    setVisitedTabs((current) => (current[next] ? current : { ...current, [next]: true }));
    if (next === "memory") {
      loadItems();
      loadAudit();
    }
  }

  function onTabKeyDown(event) {
    const index = TABS.findIndex((t) => t.id === tab);
    let next = null;
    if (event.key === "ArrowRight") next = (index + 1) % TABS.length;
    else if (event.key === "ArrowLeft") next = (index - 1 + TABS.length) % TABS.length;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = TABS.length - 1;
    if (next === null) return;
    event.preventDefault();
    selectTab(TABS[next].id);
    tabRefs.current[TABS[next].id]?.focus();
  }

  /* ---------- Identity changes ---------- */
  function changeTenant(value) {
    setTenant(value);
    const id = { tenant: value, user };
    identity.current = id;
    resetSession();
    setEvalResult(null);
    loadItems(id);
    loadAudit(id);
  }

  function changeUser(value) {
    setUser(value);
    const id = { tenant, user: value };
    identity.current = id;
    resetSession();
    setEvalResult(null);
    loadItems(id);
    loadAudit(id);
  }

  /* ---------- Flow strip ---------- */
  async function animateFlow(steps) {
    setFlow(initialFlow());
    const seen = new Set();
    for (const step of steps) {
      if (!FLOW_STEPS.some((s) => s.key === step.key)) continue;
      seen.add(step.key);
      setFlow((current) => ({ ...current, [step.key]: { ...current[step.key], status: "active" } }));
      await sleep(140);
      setFlow((current) => ({
        ...current,
        [step.key]: {
          status: step.status === "warn" ? "warn" : step.status === "skip" ? "skip" : "done",
          detail: step.detail,
        },
      }));
    }
    if (!seen.has("knowledge")) {
      setFlow((current) => ({ ...current, knowledge: { ...current.knowledge, status: "skip" } }));
    }
  }

  /* ---------- Turns ---------- */
  function resetSession() {
    sessionIdRef.current = null;
    setTranscript([]);
    setFlow(initialFlow());
  }

  async function sendTurn(message, id = identity.current) {
    const body = { message };
    if (sessionIdRef.current) body.session_id = sessionIdRef.current;
    const turn = await api("/v1/memory/turn", { ...id, method: "POST", body });
    sessionIdRef.current = turn.session_id;
    setTranscript((current) => [...current, { kind: "turn", id: nextId(), message, turn }]);
    await animateFlow(turn.steps);
    loadItems(id);
    loadAudit(id);
    return turn;
  }

  async function handleSend(message) {
    try {
      await sendTurn(message);
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  function handleNewSession() {
    resetSession();
    showToast("Started a new session. Memory is still there.");
  }

  /* ---------- Demo ---------- */
  async function runDemo() {
    if (demoRunning) return;
    setDemoRunning(true);
    const id = { tenant, user };
    try {
      await api("/v1/memory/forget", { ...id, method: "POST", body: { everything: true } });
      sessionIdRef.current = null;
      setTranscript([]);
      setFlow(initialFlow());
      for (const message of DEMO_SCRIPT) {
        if (message === "Which currency should I use?" && sessionIdRef.current) {
          // New session: drop the chat session id, keep the transcript and memory.
          sessionIdRef.current = null;
          setTranscript((current) => [...current, { kind: "break", id: nextId() }]);
          await sleep(200);
        }
        await sendTurn(message, id);
        await sleep(250);
      }
      showToast(`Demo finished for ${id.tenant}/${id.user}`);
      loadItems(id);
      loadAudit(id);
    } catch (error) {
      showToast(error.message, "error");
    } finally {
      setDemoRunning(false);
    }
  }

  /* ---------- Memory actions ---------- */
  async function remember(payload) {
    try {
      await api("/v1/memory/remember", { ...identity.current, method: "POST", body: payload });
      showToast("Remembered");
      await loadItems();
      await loadAudit();
      return true;
    } catch (error) {
      showToast(error.message, "error");
      loadAudit();
      return false;
    }
  }

  async function forget(id) {
    try {
      const data = await api("/v1/memory/forget", {
        ...identity.current,
        method: "POST",
        body: { ids: [id] },
      });
      showToast(data.deleted ? "Forgotten" : "Already gone");
      await loadItems();
      await loadAudit();
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  async function consolidate() {
    try {
      const data = await api("/v1/memory/consolidate", { ...identity.current, method: "POST" });
      showToast(`Consolidated: ${data.expired} expired, ${data.merged} merged, ${data.remaining} active`);
      await loadItems();
      await loadAudit();
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  async function forgetAll() {
    try {
      const data = await api("/v1/memory/forget", {
        ...identity.current,
        method: "POST",
        body: { everything: true },
      });
      showToast(`Forgot ${data.deleted} item(s)`);
      await loadItems();
      await loadAudit();
    } catch (error) {
      showToast(error.message, "error");
    }
  }

  /* ---------- Eval gate ---------- */
  async function runEvals() {
    if (evalsRunning) return;
    setEvalsRunning(true);
    try {
      const data = await api("/v1/evals/run", { ...identity.current, method: "POST" });
      setEvalResult(data);
      showToast(data.gate === "pass" ? "Eval gate passed" : "Eval gate failed", data.gate === "pass" ? "ok" : "error");
    } catch (error) {
      showToast(error.message, "error");
    } finally {
      setEvalsRunning(false);
    }
  }

  return (
    <>
      <a className="skip-link" href="#main">
        Skip to main content
      </a>
      <Topbar />
      <main id="main" tabIndex={-1}>
      <Landing />

      <section className="demo" id="demo">
        <div className="shell demo-head">
          <div className="demo-intro" data-reveal>
            <span className="eyebrow">Live demo</span>
            <h2>Watch an agent remember, then forget on command.</h2>
            <p className="hint">
              Local mode: in-memory store, deterministic answers, no Azure account. Every button below calls the real
              API at <code>/v1/…</code>. Nothing here is a recording.
            </p>
          </div>
          <div className="session demo-controls">
            <label className="field-inline">
              Tenant
              <input value={tenant} onChange={(e) => changeTenant(e.target.value)} spellCheck="false" autoComplete="off" />
            </label>
            <label className="field-inline">
              User
              <input value={user} onChange={(e) => changeUser(e.target.value)} spellCheck="false" autoComplete="off" />
            </label>
            <span id="health" className={"pill pill-status " + (health.ok ? "pill-ok" : "pill-warn")}>
              {health.text}
            </span>
            <button id="run-demo" className="btn primary" onClick={runDemo} disabled={demoRunning}>
              {!demoRunning && (
                <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
                  <path d="M5 3.5v9l7-4.5-7-4.5Z" fill="currentColor" />
                </svg>
              )}
              <span className="btn-label">{demoRunning ? "Running…" : "Run full demo"}</span>
            </button>
          </div>
        </div>

        <FlowStrip flow={flow} />

        <nav className="tabs" aria-label="Console sections">
        <div className="shell tabs-inner" role="tablist">
          {TABS.map((t) => (
            <button
              key={t.id}
              ref={(el) => {
                tabRefs.current[t.id] = el;
              }}
              id={"tab-" + t.id}
              className={"tab" + (tab === t.id ? " active" : "")}
              data-tab={t.id}
              role="tab"
              aria-selected={tab === t.id}
              aria-controls={"panel-" + t.id}
              tabIndex={tab === t.id ? 0 : -1}
              onClick={() => selectTab(t.id)}
              onKeyDown={onTabKeyDown}
            >
              {t.label}
            </button>
          ))}
        </div>
        </nav>

        <div className="shell">
        <div hidden={tab !== "chat"}>
          {visitedTabs.chat && (
            <ChatPanel
              transcript={transcript}
              onSend={handleSend}
              onNewSession={handleNewSession}
              onChip={handleSend}
            />
          )}
        </div>
        <div hidden={tab !== "team"}>
          {visitedTabs.team && (
            <TeamPanel tenant={tenant} user={user} showToast={showToast} onOpenTab={selectTab} />
          )}
        </div>
        <div hidden={tab !== "memory"}>
          {visitedTabs.memory && (
            <MemoryPanel
              items={items}
              events={events}
              tenant={tenant}
              user={user}
              onRemember={remember}
              onForget={forget}
              onConsolidate={consolidate}
              onForgetAll={forgetAll}
              onRefresh={() => {
                loadHealth();
                loadItems();
                loadAudit();
              }}
            />
          )}
        </div>
        <div hidden={tab !== "planner"}>
          {visitedTabs.planner && <PlannerPanel tenant={tenant} user={user} showToast={showToast} />}
        </div>
        <div hidden={tab !== "context"}>
          {visitedTabs.context && <ContextPanel tenant={tenant} user={user} showToast={showToast} />}
        </div>
        <div hidden={tab !== "evals"}>
          {visitedTabs.evals && <EvalsPanel result={evalResult} running={evalsRunning} onRun={runEvals} />}
        </div>
        <div hidden={tab !== "vc"}>
          {visitedTabs.vc && <VCPanel tenant={tenant} user={user} showToast={showToast} />}
        </div>
        <div hidden={tab !== "arch"}>
          {visitedTabs.arch && <ArchPanel tenant={tenant} user={user} showToast={showToast} />}
        </div>
        <div hidden={tab !== "ops"}>
          {visitedTabs.ops && <OpsPanel tenant={tenant} user={user} showToast={showToast} />}
        </div>
        <div hidden={tab !== "learn"}>
          {visitedTabs.learn && <LearnPanel tenant={tenant} user={user} showToast={showToast} />}
        </div>
        </div>
      </section>

      <Faq />

      <Vision />
      </main>

      <footer className="foot">
        <div className="shell">
          MIT licensed &middot; Ecosphere contributors &middot; Local mode: in-memory store, Azure mode: Cosmos DB adapter
        </div>
      </footer>

      <Toast toast={toast} />
    </>
  );
}
