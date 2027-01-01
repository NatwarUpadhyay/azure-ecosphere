import { useEffect, useState } from "react";
import { api } from "../api.js";

const SEVERITY_CLASS = { high: "pill-danger", medium: "pill-warn", low: "" };

export default function LearnPanel({ tenant, user, showToast }) {
  const [catalog, setCatalog] = useState(null);
  const [labId, setLabId] = useState("");
  const [answer, setAnswer] = useState("");
  const [labResult, setLabResult] = useState(null);
  const [labRunning, setLabRunning] = useState(false);
  const [scenario, setScenario] = useState("startup-pilot");
  const [sim, setSim] = useState(null);
  const [simRunning, setSimRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    api("/v1/learn", { tenant, user })
      .then((data) => {
        if (!alive) return;
        setCatalog(data);
        if (Array.isArray(data.labs) && data.labs[0]) setLabId(data.labs[0].id);
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [tenant, user]);

  const labs = (catalog && catalog.labs) || [];
  const scenarios = (catalog && catalog.scenarios) || [];
  const lab = labs.find((item) => item.id === labId) || labs[0];
  const findings = (sim && sim.findings) || [];
  const alternatives = (sim && sim.alternatives) || [];

  async function runLab() {
    if (!lab || labRunning) return;
    setLabRunning(true);
    setError("");
    try {
      const data = await api(`/v1/learn/labs/${lab.id}/run`, {
        tenant,
        user,
        method: "POST",
        body: { answer: answer.trim() },
      });
      setLabResult(data);
      showToast(data.passed ? `${lab.id} passed` : `${lab.id} needs another try`, data.passed ? "ok" : "error");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setLabRunning(false);
    }
  }

  async function runSim() {
    if (simRunning) return;
    setSimRunning(true);
    setError("");
    try {
      const data = await api("/v1/learn/simulate", { tenant, user, method: "POST", body: { scenario } });
      setSim(data);
      showToast((data.sales && data.sales.headline) || "Setup reviewed", "ok");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setSimRunning(false);
    }
  }

  return (
    <div id="panel-learn" className="planner-panel vc-panel learn-panel" role="tabpanel" aria-labelledby="tab-learn">
      <div className="card planner-form" data-reveal>
        <span className="eyebrow">Learn &amp; labs</span>
        <h3>Hands-on labs and a setup simulator for Azure design study.</h3>
        <p className="hint">
          AZ-304 is retired. The current path is AZ-104 (required) plus AZ-305; AZ-204 helps with application depth but
          is not required. Labs check real local state or grade a design choice. The simulator shows findings, better
          alternatives, and modeled cost. No live Azure check and no quote.
        </p>
        <div className="plan-pills vc-stats">
          <span className="pill">{labs.length || 10} labs</span>
          <span className="pill">{scenarios.length || 4} scenarios</span>
          <span className="pill pill-warn">modeled cost, not a quote</span>
        </div>
      </div>

      {error && (
        <p className="planner-error" role="alert">
          {error}
        </p>
      )}

      <div className="vc-section-head" data-reveal>
        <span className="eyebrow">Hands-on labs</span>
        <h3>{lab ? `${lab.id} · ${lab.title}` : "Labs"}</h3>
        <div className="chips">
          {labs.map((item) => (
            <button
              key={item.id}
              type="button"
              className="chip"
              aria-pressed={lab && item.id === lab.id}
              onClick={() => {
                setLabId(item.id);
                setLabResult(null);
                setAnswer("");
              }}
            >
              {item.id} {item.title}
            </button>
          ))}
        </div>
        {lab && (
          <>
            <p className="hint">{lab.summary}</p>
            <div className="plan-pills vc-stats">
              <span className="pill pill-type">{lab.exam}</span>
              <span className="pill">{lab.domain}</span>
              <span className="pill">{lab.minutes} min</span>
              <span className="pill">{lab.type}</span>
            </div>
            <p className="vc-verdict-text">{lab.scenario}</p>
            <ol className="plan-questions">
              {(lab.steps || []).map((step) => (
                <li key={step.step}>
                  <strong>
                    {step.step}. {step.action}
                  </strong>{" "}
                  {step.expected ? `Expected: ${step.expected}` : ""}
                </li>
              ))}
            </ol>
            {lab.type === "drill" && (
              <div className="chips">
                {(lab.options || []).map((option) => (
                  <button
                    key={option.id}
                    type="button"
                    className="chip"
                    aria-pressed={answer === option.id}
                    onClick={() => setAnswer(option.id)}
                  >
                    {option.id}. {option.label}
                  </button>
                ))}
              </div>
            )}
            <div className="planner-actions">
              <button type="button" id="learn-run-lab" className="btn primary" onClick={runLab} disabled={labRunning}>
                {labRunning ? "Checking…" : lab.type === "drill" ? "Submit answer" : "Check lab"}
              </button>
            </div>
            {labResult && (
              <div className={"plan-receipt " + (labResult.passed ? "is-approved" : "is-rejected")} role="status">
                <strong>{labResult.passed ? "Passed" : "Not yet"}</strong> · score {labResult.score}% · {labResult.feedback}
                <ul className="plan-questions">
                  {(labResult.checks || []).map((check, index) => (
                    <li key={index}>
                      {check.ok ? "✅" : "⬜"} {check.item}
                      {check.hint ? ` — ${check.hint}` : ""}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
      </div>

      <div className="vc-section-head" data-reveal>
        <span className="eyebrow">Setup simulator</span>
        <h3>Review a setup for risks, better options, and modeled cost.</h3>
        <div className="chips">
          {scenarios.map((item) => (
            <button
              key={item.id}
              type="button"
              className="chip"
              aria-pressed={scenario === item.id}
              onClick={() => {
                setScenario(item.id);
                setSim(null);
              }}
            >
              {item.title}
            </button>
          ))}
        </div>
        <div className="planner-actions">
          <button type="button" id="learn-run-sim" className="btn primary" onClick={runSim} disabled={simRunning}>
            {simRunning ? "Reviewing…" : "Review setup"}
          </button>
        </div>
        {sim && (
          <>
            <div className="card plan-summary" data-reveal>
              <span className="plan-area">Sales summary</span>
              <h3>{sim.sales && sim.sales.headline}</h3>
              <ul className="plan-questions">
                {(sim.sales && sim.sales.talking_points ? sim.sales.talking_points : []).map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
              <p className="plan-caveat">{sim.sales && sim.sales.disclaimer}</p>
            </div>
            <div className="plan-pills vc-stats">
              <span className="pill">{findings.length} findings</span>
              <span className={sim.cost.modeled_net_saving_usd >= 0 ? "pill pill-ok" : "pill pill-warn"}>
                modeled {sim.cost.modeled_net_saving_usd >= 0 ? "saving" : "added cost"} $
                {Math.abs(sim.cost.modeled_net_saving_usd)}/mo
              </span>
              <span className="pill">current ${sim.cost.current_modeled_monthly}/mo</span>
              <span className="pill">recommended ${sim.cost.recommended_modeled_monthly}/mo</span>
            </div>
            <div className="plan-grid">
              {findings.map((finding) => (
                <article key={finding.id} className="plan-card learn-finding">
                  <span className="plan-area">
                    {finding.id} · {finding.area}
                  </span>
                  <h3>{finding.title}</h3>
                  <span className={"pill " + (SEVERITY_CLASS[finding.severity] || "")}>{finding.severity}</span>
                  <p className="plan-why">{finding.why}</p>
                  <p className="plan-sku">Fix: {finding.fix}</p>
                  <p className="plan-caveat">
                    {finding.exam_domain} · {finding.doc}
                  </p>
                </article>
              ))}
            </div>
            <div className="card" data-reveal>
              <h3>Better alternatives</h3>
              <ul className="plan-list">
                {alternatives.map((alt) => (
                  <li key={alt.id}>
                    <span>
                      <strong>{alt.title}:</strong>{" "}
                      {alt.changes.map((change) => `${change.field} ${String(change.from)} → ${String(change.to)}`).join("; ")}{" "}
                      · modeled {alt.modeled_monthly_delta_usd > 0 ? "+" : ""}${alt.modeled_monthly_delta_usd}/mo
                    </span>
                  </li>
                ))}
              </ul>
              <p className="plan-caveat">{sim.caveat}</p>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
