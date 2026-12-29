import { useEffect, useState } from "react";
import { api } from "../api.js";

const SEVERITY_CLASS = { high: "pill-danger", medium: "pill-warn", low: "" };

export default function ArchPanel({ tenant, user, showToast }) {
  const [agents, setAgents] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [focus, setFocus] = useState("");
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [showAllAgents, setShowAllAgents] = useState(true);

  useEffect(() => {
    let alive = true;
    api("/v1/arch/swarm", { tenant, user })
      .then((data) => {
        if (!alive) return;
        if (Array.isArray(data.roster)) setAgents(data.roster);
        if (Array.isArray(data.demand_catalog)) setCatalog(data.demand_catalog);
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [tenant, user]);

  async function runSwarm() {
    if (running) return;
    setRunning(true);
    setError("");
    try {
      const data = await api("/v1/arch/review", {
        tenant,
        user,
        method: "POST",
        body: { focus: focus.trim() },
      });
      setResult(data);
      showToast(`${data.agents_total} architecture agents reviewed; ${data.demands.length} demands ranked`, "ok");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setRunning(false);
    }
  }

  const ranked = result ? result.demands : catalog.map((d, i) => ({ ...d, rank: i + 1, demanded_by: [] }));
  const visibleAgents = result ? (showAllAgents ? result.agents : result.agents.slice(0, 12)) : agents;
  const shipped = catalog.filter((d) => d.status === "shipped").length;
  const proposed = catalog.filter((d) => d.status === "proposed").length;

  return (
    <div id="panel-arch" className="planner-panel vc-panel arch-panel" role="tabpanel" aria-labelledby="tab-arch">
      <div className="card planner-form" data-reveal>
        <span className="eyebrow">Architecture swarm</span>
        <h3>60 architecture agents review the HLD, the LLD, and the modern agent stack. Their demands become the design-doc backlog.</h3>
        <p className="hint">
          Every agent has a discipline, a role, a severity, a conviction, one finding about the current build, and two
          architecture demands. The swarm reads live local state and ranks A01–A30 by weighted demand. Shipped demands
          point to real docs or code; proposed demands are not built. Findings are deterministic and advisory. No live
          Azure, failover, cost, or customer claim is verified.
        </p>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            runSwarm();
          }}
          className="vc-focus-row"
        >
          <label htmlFor="arch-focus">
            Focus (optional)
            <input
              id="arch-focus"
              value={focus}
              maxLength={200}
              onChange={(event) => setFocus(event.target.value)}
              placeholder="e.g. memory, a24, protocols, trust boundary"
              disabled={running}
            />
          </label>
          <div className="plan-approval-buttons">
            <button
              type="button"
              className="btn ghost"
              onClick={() => {
                setResult(null);
                setError("");
              }}
              disabled={running || !result}
            >
              Clear
            </button>
            <button type="submit" id="arch-run" className="btn primary" disabled={running}>
              {running ? "Architects reviewing…" : "Run 60 architects"}
            </button>
          </div>
        </form>
        {error && (
          <p className="planner-error" role="alert">
            {error}
          </p>
        )}
        <div className="plan-pills vc-stats">
          <span className="pill">{(result ? result.agents_total : agents.length) || 60} agents</span>
          <span className="pill">{ranked.length || 30} demands</span>
          <span className="pill pill-ok">{shipped} shipped</span>
          <span className="pill pill-warn">{proposed} proposed</span>
          {result && <span className="pill">{result.by_severity.high} high severity</span>}
          {result && <span className="pill">run {result.run_id}</span>}
          {result && result.focus_matches > 0 && <span className="pill pill-warn">{result.focus_matches} focus match(es)</span>}
        </div>
      </div>

      {result && (
        <div className="card plan-summary vc-verdict" data-reveal>
          <span className="plan-area">Swarm verdict</span>
          <p className="vc-verdict-text">{result.verdict}</p>
        </div>
      )}

      <div className="vc-section-head" data-reveal>
        <span className="eyebrow">Architecture demands</span>
        <h3>{result ? "Ranked by architect demand" : "The 30-demand architecture catalog"}</h3>
        <p className="hint">
          Demand score = sum over demanding agents of severity weight (high 3, medium 2, low 1) × conviction. Shipped
          rows were delivered in v1.9.0 docs or code. Proposed rows are honest gaps with no date.
        </p>
      </div>

      <ol className="vc-feature-list" aria-live="polite" aria-busy={running}>
        {ranked.map((demand) => (
          <li key={demand.id} className="vc-feature arch-demand" data-demand={demand.id}>
            <span className="vc-rank">{demand.rank}</span>
            <div className="vc-feature-body">
              <div className="vc-feature-head">
                <strong>
                  {demand.id} · {demand.title}
                </strong>
                <span className="pill pill-type">{demand.area}</span>
                <span className={demand.status === "shipped" ? "pill pill-ok" : "pill pill-warn"}>{demand.status}</span>
                <span className="pill pill-type">{demand.pillar}</span>
                {typeof demand.demand_score === "number" && result && (
                  <span className="pill pill-ok" title="Weighted demand score">
                    demand {demand.demand_score}
                  </span>
                )}
              </div>
              <p className="hint">{demand.why}</p>
              <p className="vc-demanded-by">Doc: {demand.doc}</p>
              {demand.demanded_by && demand.demanded_by.length > 0 && (
                <p className="vc-demanded-by">Demanded by {demand.demanded_by.join(", ")}</p>
              )}
            </div>
          </li>
        ))}
      </ol>

      <div className="vc-section-head" data-reveal>
        <span className="eyebrow">The architects</span>
        <h3>{result ? `${result.agents_total} reviews for this run` : `${agents.length || 60} architecture agents`}</h3>
        {result && (
          <div className="team-actions">
            <button type="button" className="btn ghost small" onClick={() => setShowAllAgents((v) => !v)}>
              {showAllAgents ? "Show top 12" : "Show all 60"}
            </button>
          </div>
        )}
      </div>

      <div className="vc-critic-grid" aria-live="polite">
        {visibleAgents.map((agent) => (
          <article key={agent.id} className={"vc-critic arch-agent" + (agent.focus_match ? " is-focus" : "")} data-arch-agent={agent.id}>
            <div className="vc-critic-head">
              <span className="team-index">{agent.id}</span>
              <strong>{agent.name}</strong>
              <span className={"pill " + (SEVERITY_CLASS[agent.severity] || "")}>{agent.severity}</span>
              <span className="pill">conviction {agent.conviction}</span>
              {agent.focus_match && <span className="pill pill-warn">focus</span>}
            </div>
            <p className="vc-critic-fund">
              {agent.role} · {agent.discipline}
            </p>
            <p className="vc-criticism">“{agent.finding}”</p>
            <div className="vc-demands">
              {agent.demands.map((id) => (
                <span key={id} className="chip vc-demand-chip">
                  {id}
                </span>
              ))}
            </div>
          </article>
        ))}
      </div>

      <p className="plan-caveat">
        Local deterministic architecture review. Live Azure deploy, failover, measured cost, and customer use are not
        verified. See docs/architecture-swarm.md and docs/architecture/agent-concepts.md.
      </p>
    </div>
  );
}
