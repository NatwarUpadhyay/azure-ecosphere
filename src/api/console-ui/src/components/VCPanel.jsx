import { useEffect, useState } from "react";
import { api } from "../api.js";

const SEVERITY_CLASS = { high: "pill-danger", medium: "pill-warn", low: "" };

export default function VCPanel({ tenant, user, showToast }) {
  const [critics, setCritics] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [focus, setFocus] = useState("");
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [featureResult, setFeatureResult] = useState(null);
  const [featureRunning, setFeatureRunning] = useState("");
  const [showAllCritics, setShowAllCritics] = useState(true);

  useEffect(() => {
    let alive = true;
    api("/v1/vc/swarm", { tenant, user })
      .then((data) => {
        if (alive && Array.isArray(data.roster)) setCritics(data.roster);
      })
      .catch(() => {});
    api("/v1/vc/features", { tenant, user })
      .then((data) => {
        if (alive && Array.isArray(data.features)) setCatalog(data.features);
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
    setFeatureResult(null);
    try {
      const data = await api("/v1/vc/critique", {
        tenant,
        user,
        method: "POST",
        body: { focus: focus.trim() },
      });
      setResult(data);
      showToast(`${data.critics_total} critics reviewed; ${data.features.length} demands ranked`, "ok");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setRunning(false);
    }
  }

  async function runFeature(featureId) {
    if (featureRunning) return;
    setFeatureRunning(featureId);
    setError("");
    try {
      const data = await api(`/v1/vc/features/${featureId}/run`, {
        tenant,
        user,
        method: "POST",
        body: { inputs: {} },
      });
      setFeatureResult(data);
      showToast(`${featureId} ${data.feature.title}: run complete`, "ok");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setFeatureRunning("");
    }
  }

  const ranked = result ? result.features : catalog.map((f, i) => ({ ...f, rank: i + 1, demanded_by: [] }));
  const visibleCritics = result ? (showAllCritics || focus.trim() ? result.critics : result.critics.slice(0, 12)) : critics;

  return (
    <div id="panel-vc" className="planner-panel vc-panel" role="tabpanel" aria-labelledby="tab-vc">
      <div className="card planner-form" data-reveal>
        <span className="eyebrow">VC swarm</span>
        <h3>50 venture-capital critics review the product. Their demands become 50 runnable features.</h3>
        <p className="hint">
          Every critic has a lens, a fund archetype, a severity, a conviction, and two feature demands. The swarm reads
          live local state (memory, audit chain, counters, routes, checkpoints) and ranks the 50 demanded features by
          weighted demand. Criticisms are deterministic and advisory. No market, revenue, customer, certification, or
          live Azure claim is verified.
        </p>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            runSwarm();
          }}
          className="vc-focus-row"
        >
          <label htmlFor="vc-focus">
            Focus (optional)
            <input
              id="vc-focus"
              value={focus}
              maxLength={200}
              onChange={(event) => setFocus(event.target.value)}
              placeholder="e.g. traction, security, pricing, residency"
              disabled={running}
            />
          </label>
          <div className="plan-approval-buttons">
            <button
              type="button"
              className="btn ghost"
              onClick={() => {
                setResult(null);
                setFeatureResult(null);
                setError("");
              }}
              disabled={running || !result}
            >
              Clear
            </button>
            <button type="submit" id="vc-run" className="btn primary" disabled={running}>
              {running ? "Critics reviewing…" : "Run 50 critics"}
            </button>
          </div>
        </form>
        {error && (
          <p className="planner-error" role="alert">
            {error}
          </p>
        )}
        <div className="plan-pills vc-stats">
          <span className="pill">{(result ? result.critics_total : critics.length) || 50} critics</span>
          <span className="pill">{ranked.length || 50} demanded features</span>
          {result && <span className="pill pill-ok">{result.by_severity.high} high severity</span>}
          {result && <span className="pill">run {result.run_id}</span>}
          {result && result.focus_matches > 0 && <span className="pill pill-warn">{result.focus_matches} focus match(es)</span>}
        </div>
      </div>

      {featureResult && (
        <div className="card vc-feature-result" role="status" aria-live="polite" data-reveal>
          <div className="plan-summary-head">
            <div>
              <span className="plan-area">
                {featureResult.feature.id} · {featureResult.feature.feature_id} · {featureResult.feature.category} ·{" "}
                {featureResult.feature.pillar}
              </span>
              <h3>{featureResult.feature.title}</h3>
            </div>
            <button type="button" className="btn ghost small" onClick={() => setFeatureResult(null)}>
              Close result
            </button>
          </div>
          <p className="plan-why">{featureResult.headline}</p>
          <p className="hint">{featureResult.summary}</p>
          {featureResult.metrics && Object.keys(featureResult.metrics).length > 0 && (
            <div className="plan-pills team-plan-pills">
              {Object.entries(featureResult.metrics).map(([key, value]) => (
                <span key={key} className="pill">
                  {key}: {String(value)}
                </span>
              ))}
            </div>
          )}
          {Array.isArray(featureResult.items) && featureResult.items.length > 0 && (
            <ul className="vc-result-items">
              {featureResult.items.slice(0, 12).map((row, index) => (
                <li key={index}>
                  {Object.entries(row)
                    .map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(", ") : String(value)}`)
                    .join(" · ")}
                </li>
              ))}
            </ul>
          )}
          {featureResult.artifact && (
            <pre className="team-answer vc-artifact" tabIndex={0} aria-label="Feature artifact">
              {featureResult.artifact}
            </pre>
          )}
          {Array.isArray(featureResult.assumptions) && featureResult.assumptions.length > 0 && (
            <p className="hint">Assumptions: {featureResult.assumptions.join("; ")}</p>
          )}
          <p className="plan-caveat">{featureResult.caveat}</p>
        </div>
      )}

      {result && (
        <div className="card plan-summary vc-verdict" data-reveal>
          <span className="plan-area">Swarm verdict</span>
          <p className="vc-verdict-text">{result.verdict}</p>
        </div>
      )}

      <div className="vc-section-head" data-reveal>
        <span className="eyebrow">Top 50 demanded features</span>
        <h3>{result ? "Ranked by critic demand" : "The 50-feature catalog"}</h3>
        <p className="hint">
          Demand score = sum over demanding critics of severity weight (high 3, medium 2, low 1) × conviction. Every row
          is a real endpoint: press Run to execute it against this local instance. Press Run 50 critics first to see
          scores and the critics behind each demand.
        </p>
      </div>

      <ol className="vc-feature-list" aria-live="polite" aria-busy={running}>
        {ranked.map((feature) => (
          <li key={feature.id} className="vc-feature" data-feature={feature.id}>
            <span className="vc-rank">{feature.rank}</span>
            <div className="vc-feature-body">
              <div className="vc-feature-head">
                <strong>
                  {feature.id} · {feature.title}
                </strong>
                <span className="pill pill-type">{feature.feature_id}</span>
                <span className="pill">{feature.category}</span>
                <span className="pill pill-type">{feature.pillar}</span>
                {typeof feature.demand_score === "number" && result && (
                  <span className="pill pill-ok" title="Weighted demand score">
                    demand {feature.demand_score}
                  </span>
                )}
              </div>
              <p className="hint">{feature.rationale}</p>
              {feature.demanded_by && feature.demanded_by.length > 0 && (
                <p className="vc-demanded-by">Demanded by {feature.demanded_by.join(", ")}</p>
              )}
            </div>
            <button
              type="button"
              id={"vc-run-" + feature.id}
              className="btn ghost small vc-run-feature"
              onClick={() => runFeature(feature.id)}
              disabled={Boolean(featureRunning)}
            >
              {featureRunning === feature.id ? "Running…" : "Run"}
            </button>
          </li>
        ))}
      </ol>

      <div className="vc-section-head" data-reveal>
        <span className="eyebrow">The critics</span>
        <h3>
          {result ? `${result.critics_total} reviews for this run` : `${critics.length || 50} VC critic agents`}
        </h3>
        {result && (
          <div className="team-actions">
            <button type="button" className="btn ghost small" onClick={() => setShowAllCritics((v) => !v)}>
              {showAllCritics || focus.trim() ? "Show top 12" : "Show all 50"}
            </button>
          </div>
        )}
      </div>

      <div className="vc-critic-grid" aria-live="polite">
        {visibleCritics.map((critic) => (
          <article key={critic.id} className={"vc-critic" + (critic.focus_match ? " is-focus" : "")} data-critic={critic.id}>
            <div className="vc-critic-head">
              <span className="team-index">{critic.id}</span>
              <strong>{critic.name}</strong>
              <span className={"pill " + (SEVERITY_CLASS[critic.severity] || "")}>{critic.severity}</span>
              <span className="pill">conviction {critic.conviction}</span>
              {critic.focus_match && <span className="pill pill-warn">focus</span>}
            </div>
            <p className="vc-critic-fund">
              {critic.fund} · {critic.lens}
            </p>
            <p className="vc-criticism">“{critic.criticism}”</p>
            <div className="vc-demands">
              {critic.demands.map((id) => (
                <button
                  key={id}
                  type="button"
                  className="chip vc-demand-chip"
                  onClick={() => runFeature(id)}
                  disabled={Boolean(featureRunning)}
                  title={`Run ${id}`}
                >
                  {id}
                </button>
              ))}
            </div>
          </article>
        ))}
      </div>

      <p className="plan-caveat">
        Local deterministic review of local product state. Live Azure deploy, measured cost, certifications, paying
        customers, and market size are not verified. See docs/vc-swarm.md.
      </p>
    </div>
  );
}
