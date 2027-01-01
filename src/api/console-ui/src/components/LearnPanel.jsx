import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";

const SEVERITY_CLASS = { high: "pill-danger", medium: "pill-warn", low: "" };

function formatSeconds(total) {
  const safe = Math.max(0, Number(total) || 0);
  const minutes = Math.floor(safe / 60);
  const seconds = safe % 60;
  return `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;
}

export default function LearnPanel({ tenant, user, showToast }) {
  const [catalog, setCatalog] = useState(null);
  const [labId, setLabId] = useState("");
  const [answer, setAnswer] = useState("");
  const [answers, setAnswers] = useState({});
  const [labResult, setLabResult] = useState(null);
  const [labRunning, setLabRunning] = useState(false);
  const [scenario, setScenario] = useState("startup-pilot");
  const [sim, setSim] = useState(null);
  const [simRunning, setSimRunning] = useState(false);
  const [progress, setProgress] = useState(null);
  const [mock, setMock] = useState(null);
  const [mockAnswers, setMockAnswers] = useState({});
  const [mockResult, setMockResult] = useState(null);
  const [mockLoading, setMockLoading] = useState(false);
  const [mockSubmitting, setMockSubmitting] = useState(false);
  const [mockSecondsLeft, setMockSecondsLeft] = useState(0);
  const mockAutoSubmitted = useRef(false);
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

  useEffect(() => {
    let alive = true;
    api("/v1/learn/progress", { tenant, user })
      .then((data) => {
        if (alive) setProgress(data);
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [tenant, user]);

  const labs = (catalog && catalog.labs) || [];
  const scenarios = (catalog && catalog.scenarios) || [];
  const mockInfo = (catalog && catalog.mock) || null;
  const lab = labs.find((item) => item.id === labId) || labs[0];
  const trackNames = [...new Set(labs.map((item) => item.track || "AZ-305"))];
  const findings = (sim && sim.findings) || [];
  const alternatives = (sim && sim.alternatives) || [];

  useEffect(() => {
    if (!mock || mockResult) return undefined;
    if (mockSecondsLeft <= 0) {
      if (!mockSubmitting && !mockAutoSubmitted.current) {
        mockAutoSubmitted.current = true;
        submitMock();
      }
      return undefined;
    }
    const timer = setTimeout(() => setMockSecondsLeft((value) => Math.max(0, value - 1)), 1000);
    return () => clearTimeout(timer);
  }, [mock, mockResult, mockSecondsLeft, mockSubmitting]);

  async function runLab() {
    if (!lab || labRunning) return;
    setLabRunning(true);
    setError("");
    try {
      const body = lab.type === "case-study" ? { answers } : { answer: answer.trim() };
      const data = await api(`/v1/learn/labs/${lab.id}/run`, {
        tenant,
        user,
        method: "POST",
        body,
      });
      setLabResult(data);
      try {
        setProgress(await api("/v1/learn/progress", { tenant, user }));
      } catch {
        // Keep the lab result when the tracker refresh fails.
      }
      showToast(data.passed ? `${lab.id} passed` : `${lab.id} needs another try`, data.passed ? "ok" : "error");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setLabRunning(false);
    }
  }

  async function startMock() {
    if (mockLoading) return;
    setMockLoading(true);
    setError("");
    try {
      const data = await api("/v1/learn/mock/start", { tenant, user, method: "POST" });
      setMock(data);
      setMockAnswers({});
      setMockResult(null);
      setMockSecondsLeft(data.time_limit_seconds || 900);
      mockAutoSubmitted.current = false;
      showToast("Timed mock started", "ok");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setMockLoading(false);
    }
  }

  async function submitMock() {
    if (!mock || mockSubmitting || mockResult) return;
    setMockSubmitting(true);
    setError("");
    try {
      const data = await api(`/v1/learn/mock/${mock.mock_id}/submit`, {
        tenant,
        user,
        method: "POST",
        body: { answers: mockAnswers },
      });
      setMockResult(data);
      showToast(`Mock score: ${data.score}%`, data.score >= 70 ? "ok" : "error");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setMockSubmitting(false);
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
        <h3>Hands-on labs, case studies, a timed mock, and a setup simulator for Azure design study.</h3>
        <p className="hint">
          AZ-304 is retired. The current path is AZ-104 (required) plus AZ-305; AZ-204 helps with application depth but
          is not required. Labs check real local state or grade a design choice. Case studies and the timed mock grade
          each question and show a score at the end. The simulator shows findings, better alternatives, and modeled cost.
          No live Azure check and no quote.
        </p>
        <div className="plan-pills vc-stats">
          <span className="pill">{labs.length || 17} labs</span>
          <span className="pill">1 timed mock</span>
          <span className="pill">{scenarios.length || 4} scenarios</span>
          <span className="pill pill-warn">modeled cost, not a quote</span>
        </div>
      </div>

      {progress && (
        <div className="card plan-summary" data-reveal id="learn-progress">
          <div className="card-head">
            <div>
              <span className="plan-area">Weak-area tracker</span>
              <h3>
                {progress.labs_passed} of {progress.labs_total} labs passed
              </h3>
            </div>
            <div className="plan-pills">
              <span className="pill">{progress.labs_attempted} attempted</span>
              <span className="pill">{progress.pass_rate_pct}% pass rate</span>
              <span className={progress.weak_areas.length > 0 ? "pill pill-warn" : "pill pill-ok"}>
                {progress.weak_areas.length} weak area(s)
              </span>
            </div>
          </div>
          {progress.weak_areas.length > 0 ? (
            <ul className="plan-list">
              {progress.weak_areas.map((area) => (
                <li key={area.track + area.domain}>
                  <span>
                    <strong>{area.domain}</strong> ({area.track}): {area.labs_passed}/{area.labs_total} labs passed ·{" "}
                    {area.attempts} attempt(s)
                  </span>
                  {area.retry_lab && (
                    <button
                      type="button"
                      className="btn ghost small"
                      onClick={() => {
                        setLabId(area.retry_lab);
                        setLabResult(null);
                        setAnswer("");
                        setAnswers({});
                      }}
                    >
                      Retry {area.retry_lab}
                    </button>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <p className="hint">{progress.summary}</p>
          )}
          {progress.next_lab && (
            <p className="hint">
              Next lab: <strong>{progress.next_lab}</strong>
            </p>
          )}
          <p className="plan-caveat">{progress.caveat}</p>
        </div>
      )}

      {error && (
        <p className="planner-error" role="alert">
          {error}
        </p>
      )}

      <div className="vc-section-head" data-reveal>
        <span className="eyebrow">Hands-on labs</span>
        <h3>{lab ? `${lab.id} · ${lab.title}` : "Labs"}</h3>
        {trackNames.map((track) => (
          <div key={track} className="chips-row">
            <span className="chips-label">{track === "AZ-104" ? "AZ-104 prerequisite" : track}</span>
            <div className="chips">
              {labs
                .filter((item) => (item.track || "AZ-305") === track)
                .map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className="chip"
                    aria-pressed={lab && item.id === lab.id}
                    onClick={() => {
                      setLabId(item.id);
                      setLabResult(null);
                      setAnswer("");
                      setAnswers({});
                    }}
                  >
                    {item.id} {item.title}
                  </button>
                ))}
            </div>
          </div>
        ))}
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
            {lab.type === "case-study" && (
              <div className="learn-case-study">
                {(lab.questions || []).map((question) => (
                  <div key={question.id} className="learn-question">
                    <p className="vc-verdict-text">
                      <strong>{question.id}.</strong> {question.prompt}
                    </p>
                    <span className="pill">{question.domain}</span>
                    <div className="chips">
                      {(question.options || []).map((option) => (
                        <button
                          key={option.id}
                          type="button"
                          className="chip"
                          aria-pressed={answers[question.id] === option.id}
                          onClick={() => setAnswers((prev) => ({ ...prev, [question.id]: option.id }))}
                        >
                          {option.id}. {option.label}
                        </button>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
            <div className="planner-actions">
              <button type="button" id="learn-run-lab" className="btn primary" onClick={runLab} disabled={labRunning}>
                {labRunning
                  ? "Checking…"
                  : lab.type === "drill"
                    ? "Submit answer"
                    : lab.type === "case-study"
                      ? "Submit case study"
                      : "Check lab"}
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

      <div className="vc-section-head" data-reveal id="learn-mock">
        <span className="eyebrow">Timed mock scenario</span>
        <h3>{mock ? mock.title : (mockInfo && mockInfo.title) || "Tailwind Health timed mock"}</h3>
        <p className="hint">
          {mock
            ? mock.scenario
            : (mockInfo && mockInfo.summary) || "Six mixed AZ-305 questions across all four domains in 15 minutes."}
        </p>
        {!mock && (
          <div className="planner-actions">
            <button type="button" id="learn-start-mock" className="btn primary" onClick={startMock} disabled={mockLoading}>
              {mockLoading ? "Starting…" : "Start timed mock"}
            </button>
          </div>
        )}
        {mock && !mockResult && (
          <>
            <div className="plan-pills vc-stats">
              <span className="pill">{(mock.questions || []).length} questions</span>
              <span className="pill">{mock.minutes} min</span>
              <span className="pill pill-warn" id="learn-mock-timer">
                Time left: {formatSeconds(mockSecondsLeft)}
              </span>
            </div>
            {(mock.questions || []).map((question) => (
              <div key={question.id} className="learn-question">
                <p className="vc-verdict-text">
                  <strong>{question.id}.</strong> {question.prompt}
                </p>
                <span className="pill">{question.domain}</span>
                <div className="chips">
                  {(question.options || []).map((option) => (
                    <button
                      key={option.id}
                      type="button"
                      className="chip"
                      aria-pressed={mockAnswers[question.id] === option.id}
                      onClick={() => setMockAnswers((prev) => ({ ...prev, [question.id]: option.id }))}
                    >
                      {option.id}. {option.label}
                    </button>
                  ))}
                </div>
              </div>
            ))}
            <div className="planner-actions">
              <button
                type="button"
                id="learn-submit-mock"
                className="btn primary"
                onClick={submitMock}
                disabled={mockSubmitting}
              >
                {mockSubmitting ? "Submitting…" : "Submit mock"}
              </button>
            </div>
          </>
        )}
        {mockResult && (
          <div className={"plan-receipt " + (mockResult.score >= 70 ? "is-approved" : "is-rejected")} role="status">
            <strong>Mock score: {mockResult.score}%</strong> · {mockResult.correct} of {mockResult.total} correct ·{" "}
            {mockResult.elapsed_seconds}s used
            {mockResult.timed_out ? " · time limit reached" : ""}
            <p>{mockResult.feedback}</p>
            <ul className="plan-questions">
              {(mockResult.checks || []).map((check, index) => (
                <li key={check.question_id || index}>
                  {check.ok ? "✅" : "⬜"} {check.item}
                  {check.hint ? ` — ${check.hint}` : ""}
                </li>
              ))}
            </ul>
            <p className="plan-caveat">{mockResult.caveat}</p>
            <div className="planner-actions">
              <button type="button" className="btn ghost" onClick={startMock} disabled={mockLoading}>
                {mockLoading ? "Starting…" : "Start a new mock"}
              </button>
            </div>
          </div>
        )}
        {!mockResult && (
          <p className="plan-caveat">
            The server records your start time. The timer runs in this browser and submits when it reaches zero. This is
            practice, not an official Microsoft exam score. Sessions reset when the API restarts.
          </p>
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
