export default function EvalsPanel({ result, running, onRun }) {
  return (
    <section className="panel active" id="panel-evals" role="tabpanel" aria-labelledby="tab-evals">
      <div className="card" data-reveal>
        <div className="card-head">
          <div>
            <h2>Golden-set eval gate</h2>
            <p className="hint">
              Runs the real memory service against 6 research-based scenarios: recall, selective forgetting, stale-memory
              rejection, TTL expiry, procedural reuse, and empty recall. The same gate runs in CI on every push.
            </p>
          </div>
          <button id="run-evals" className="btn primary" onClick={onRun} disabled={running}>
            <span className="btn-label">{running ? "Running…" : "Run evals"}</span>
          </button>
        </div>
        <div id="eval-summary" className="eval-summary">
          {result && (
            <>
              <div className="eval-tile">
                <span>Gate</span>
                <strong className={result.gate === "pass" ? "ok" : "bad"}>{result.gate === "pass" ? "PASS" : "FAIL"}</strong>
              </div>
              <div className="eval-tile">
                <span>Scenarios</span>
                <strong>
                  {result.passed} / {result.total}
                </strong>
              </div>
              <div className="eval-tile">
                <span>Recall accuracy</span>
                <strong>
                  {result.accuracy.toFixed(2)} <small>min {result.accuracy_min}</small>
                </strong>
              </div>
              <div className="eval-tile">
                <span>Stale violations</span>
                <strong>
                  {result.stale_violations} <small>max {result.stale_violations_max}</small>
                </strong>
              </div>
            </>
          )}
        </div>
        <div id="eval-list" className="eval-list">
          {result &&
            result.results.map((r) => (
              <div key={r.id} className={"eval-row " + (r.passed ? "pass" : "fail")}>
                <span className={"eval-mark " + (r.passed ? "ok" : "bad")}>{r.passed ? "Pass" : "Fail"}</span>
                <div>
                  <strong>{r.id}</strong>
                  <span className="eval-comp">{r.competency}</span>
                  {r.problems.length > 0 && <span className="eval-problem">{r.problems.join("; ")}</span>}
                </div>
              </div>
            ))}
        </div>
      </div>
    </section>
  );
}
