import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";

const EXAMPLES = [
  {
    label: "EU chat, survive a zone failure, low cost",
    text: "Serve a 7B chat model to 200 employees in the EU, survive a zone failure, keep cost low.",
  },
  {
    label: "Same, cut the cost: no zone requirement",
    text: "Serve a 7B chat model to 200 employees in the EU, keep cost low.",
  },
  {
    label: "Survive a region outage",
    text: "Serve a 7B chat model to 200 employees in the EU, survive a region outage.",
  },
  {
    label: "Own weights on GPU, bursts",
    text: "Run my own 8B model on GPU for bursts of 30 users, low cost.",
  },
  {
    label: "Fine-tune on a private network",
    text: "Fine-tune a 7B model on 50,000 support tickets in the EU, private network.",
  },
  {
    label: "HIPAA API in the US",
    text: "Build a HIPAA compliant API for 2000 users in the US with private network.",
  },
];

const IMPACT_CLASS = { low: "pill-ok", medium: "pill-warn", high: "pill-danger" };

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

function CopyIcon({ done }) {
  return (
    <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      {done ? (
        <path d="M3.5 8.5 6.5 11.5 12.5 4.5" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
      ) : (
        <path
          d="M6 5.5V4a1 1 0 0 1 1-1h4.5a1 1 0 0 1 1 1V9a1 1 0 0 1-1 1H10M4.5 6h4.5a1 1 0 0 1 1 1v5a1 1 0 0 1-1 1H4.5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1Z"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.4"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      )}
    </svg>
  );
}

function DecisionCard({ decision }) {
  return (
    <article className="plan-card">
      <span className="plan-area">{decision.title}</span>
      <h3>{decision.choice}</h3>
      <p className="plan-sku">{decision.sku}</p>
      <p className="plan-why">{decision.why}</p>
      {decision.rejected && decision.rejected.length > 0 && (
        <ul className="plan-rejected">
          {decision.rejected.map((item) => (
            <li key={item.option}>
              <strong>Not {item.option}:</strong> {item.why_not}
            </li>
          ))}
        </ul>
      )}
      {decision.caveat && <p className="plan-caveat">{decision.caveat}</p>}
    </article>
  );
}

export default function PlannerPanel({ tenant, user, showToast }) {
  const [text, setText] = useState(EXAMPLES[0].text);
  const [plan, setPlan] = useState(null);
  const [receipt, setReceipt] = useState(null);
  const [running, setRunning] = useState(false);
  const [approving, setApproving] = useState(false);
  const [error, setError] = useState("");
  const [approver, setApprover] = useState("manager_01");
  const [reason, setReason] = useState("");
  const [copied, setCopied] = useState("");
  const copyTimer = useRef(null);

  useEffect(() => () => clearTimeout(copyTimer.current), []);

  async function buildPlan(requestText) {
    const value = (requestText ?? text).trim();
    if (!value || running) return;
    setRunning(true);
    setError("");
    try {
      const data = await api("/v1/cloud/plan", { tenant, user, method: "POST", body: { request: value } });
      setPlan(data);
      setReceipt(null);
      showToast("Plan ready. A second user must approve it.", "ok");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setRunning(false);
    }
  }

  async function decide(decision) {
    if (!plan || approving) return;
    setApproving(true);
    try {
      const data = await api("/v1/cloud/plan/approve", {
        tenant,
        user,
        method: "POST",
        body: { plan_hash: plan.plan_hash, approver: approver.trim(), decision, reason: reason.trim() },
      });
      setReceipt(data);
      showToast(decision === "approve" ? "Plan approved and written to the audit chain" : "Plan rejected and written to the audit chain", "ok");
    } catch (err) {
      setError(err.message);
      showToast(err.message, "error");
    } finally {
      setApproving(false);
    }
  }

  async function onCopy() {
    if (!plan) return;
    const ok = await copyText(plan.bicepparam);
    setCopied(ok ? "ok" : "error");
    clearTimeout(copyTimer.current);
    copyTimer.current = setTimeout(() => setCopied(""), 1800);
  }

  return (
    <section className="panel active" id="panel-planner" role="tabpanel" aria-labelledby="tab-planner">
      <div className="card" data-reveal>
        <div className="card-head">
          <div>
            <h2>Cloud planner: plain English to a deployment plan</h2>
            <p className="hint">
              Write what the workload must do. A deterministic rule engine (no model call) fills the plan: compute,
              storage redundancy, region, network, policies, Bicep parameters, and open questions. It never deploys
              anything. A second user approves the plan, and the approval goes into the audit hash chain.
            </p>
          </div>
          <span className="pill pill-type">no deploy · human approval</span>
        </div>

        <div className="chips-row">
          <span className="chips-label">Examples</span>
          <div className="chips">
            {EXAMPLES.map((example) => (
              <button
                key={example.label}
                type="button"
                className="chip"
                disabled={running}
                onClick={() => {
                  setText(example.text);
                  buildPlan(example.text);
                }}
              >
                {example.label}
              </button>
            ))}
          </div>
        </div>

        <form
          className="planner-form"
          onSubmit={(event) => {
            event.preventDefault();
            buildPlan();
          }}
        >
          <label className="planner-label" htmlFor="plan-request">
            Requirement
          </label>
          <textarea
            id="plan-request"
            rows="3"
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="Serve a 7B chat model to 200 employees in the EU, survive a zone failure, keep cost low."
          />
          <div className="planner-actions">
            <button type="submit" id="build-plan" className="btn primary" disabled={running}>
              {running ? "Building plan…" : "Build plan"}
            </button>
            <span className="hint planner-tip">
              Try cutting a constraint: remove “survive a zone failure” and watch storage move from ZRS to LRS.
            </span>
          </div>
        </form>
        {error && (
          <p className="planner-error" role="alert">
            {error}
          </p>
        )}
      </div>

      <div className="planner-result" aria-live="polite" aria-busy={running}>
        {!plan && (
          <div className="card" data-reveal>
            <p className="empty">No plan yet. Pick an example, or write your own requirement, and press Build plan.</p>
          </div>
        )}

        {plan && (
          <>
            <div className="card plan-summary" data-reveal>
              <div className="plan-summary-head">
                <div>
                  <span className="plan-area">Plan {plan.id}</span>
                  <h3>{plan.summary}</h3>
                </div>
                <div className="plan-pills">
                  <span className={"pill " + (receipt && receipt.status === "approved" ? "pill-ok" : "pill-warn")}>
                    {receipt ? receipt.status : plan.status}
                  </span>
                  <span className="pill" title={plan.plan_hash}>
                    hash {plan.plan_hash.slice(0, 12)}…
                  </span>
                </div>
              </div>
              <p className="hint">
                Same text gives the same plan hash. The plan is a proposal: review it, approve it, then export the
                parameters and run <code>azd up</code> yourself.
              </p>
            </div>

            <div className="plan-grid">
              {plan.decisions.map((decision) => (
                <DecisionCard key={decision.area} decision={decision} />
              ))}
            </div>

            <div className="plan-two">
              <div className="card" data-reveal>
                <h3>Cost drivers</h3>
                <ul className="plan-list">
                  {plan.cost_drivers.map((item) => (
                    <li key={item.driver}>
                      <span className={"pill " + (IMPACT_CLASS[item.impact] || "pill")}>{item.impact}</span>
                      <span>
                        <strong>{item.driver}.</strong> {item.note}
                      </span>
                    </li>
                  ))}
                </ul>
                <p className="plan-caveat">{plan.cost_note}</p>
              </div>
              <div className="card" data-reveal>
                <h3>Open questions</h3>
                <ul className="plan-questions">
                  {plan.questions.map((question) => (
                    <li key={question}>{question}</li>
                  ))}
                </ul>
                <h3 className="plan-subhead">Assumptions</h3>
                <ul className="plan-questions">
                  {plan.assumptions.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>

            <div className="card plan-params" data-reveal>
              <div className="qs-code-head">
                <div>
                  <h3>Bicep parameters for this plan</h3>
                  <p className="hint">Copy into a new <code>.bicepparam</code> file next to your environment parameters.</p>
                </div>
                <button
                  type="button"
                  id="copy-plan-params"
                  className={"btn ghost small qs-copy" + (copied === "ok" ? " is-copied" : "")}
                  onClick={onCopy}
                  aria-label="Copy the Bicep parameters"
                >
                  <CopyIcon done={copied === "ok"} />
                  <span className="btn-label" aria-live="polite">
                    {copied === "error" ? "Copy failed" : copied === "ok" ? "Copied" : "Copy"}
                  </span>
                </button>
              </div>
              <pre className="qs-code" tabIndex={0} aria-label="Bicep parameters for this plan">
                <code>
                  {plan.bicepparam.split("\n").map((line, index) => (
                    <span key={index} className={"qs-line" + (line.startsWith("//") ? " is-comment" : "")}>
                      {line || " "}
                    </span>
                  ))}
                </code>
              </pre>
            </div>

            <div className="card plan-approval" data-reveal>
              <h3>Human approval</h3>
              <p className="hint">
                The approver must be a different user id from the requester (<code>{user}</code>). The decision is
                written to the audit hash chain. No deployment runs from Ecosphere.
              </p>
              <div className="plan-approval-row">
                <label>
                  Approver id
                  <input id="plan-approver" value={approver} onChange={(event) => setApprover(event.target.value)} autoComplete="off" spellCheck="false" />
                </label>
                <label className="plan-reason">
                  Reason (optional)
                  <input id="plan-reason" value={reason} onChange={(event) => setReason(event.target.value)} placeholder="Budget checked for Q1" autoComplete="off" />
                </label>
                <div className="plan-approval-buttons">
                  <button type="button" id="approve-plan" className="btn primary" onClick={() => decide("approve")} disabled={approving}>
                    {approving ? "Recording…" : "Approve plan"}
                  </button>
                  <button type="button" id="reject-plan" className="btn ghost danger" onClick={() => decide("reject")} disabled={approving}>
                    Reject
                  </button>
                </div>
              </div>
              {receipt && (
                <div className={"plan-receipt " + (receipt.status === "approved" ? "is-approved" : "is-rejected")} role="status">
                  <strong>{receipt.status === "approved" ? "Approved" : "Rejected"}</strong> by {receipt.approver} · requester{" "}
                  {receipt.requester} · plan hash <code>{receipt.plan_hash.slice(0, 12)}…</code>
                  <br />
                  Audit chain: {receipt.audit_chain_valid ? "valid" : "broken"} · head <code>{String(receipt.audit_chain_head || "").slice(0, 16)}…</code>
                  <br />
                  {receipt.note}
                </div>
              )}
            </div>

            <p className="plan-caveat plan-footnote">{plan.not_verified}</p>
          </>
        )}
      </div>
    </section>
  );
}
