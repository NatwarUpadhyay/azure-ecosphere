import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";

const EXAMPLES = [
  "Which currency should I use?",
  "Help me review a pull request",
  "What do you remember about me?",
];

const SECTION_NOTE = {
  instructions: "Always included. Fixed rules of the harness, not editable by the user.",
  memory: "Recalled memory items, best score first. Items that do not fit the budget are dropped and listed.",
  knowledge: "Retrieved passages with citations, when a knowledge client is configured.",
  user_message: "Always included, even when it pushes the packet past the budget.",
};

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

function SectionCard({ section }) {
  return (
    <article className="card plan-card context-card">
      <span className="plan-area">{section.label}</span>
      <h3>
        {section.included} of {section.total} block{section.total === 1 ? "" : "s"} included
        <span className="context-tokens"> · {section.tokens} tokens</span>
      </h3>
      <p className="plan-why">{SECTION_NOTE[section.kind]}</p>

      {section.kind === "instructions" && <p className="context-block">{section.items[0].content}</p>}

      {section.kind === "knowledge" && !section.configured && (
        <p className="plan-caveat">
          Knowledge is off: no Azure AI Search client is configured in this mode, so nothing enters from documents.
        </p>
      )}
      {section.kind === "knowledge" && section.configured && section.error && (
        <p className="plan-caveat">Knowledge search failed ({section.error}). The packet continued with memory only.</p>
      )}

      {(section.kind === "memory" || section.kind === "knowledge") && section.items.length > 0 && (
        <ul className="context-items">
          {section.items.map((item, index) => (
            <li key={item.id || index} className={"context-item is-" + item.status}>
              <div className="context-item-head">
                {section.kind === "memory" ? (
                  <>
                    <span className="pill pill-type">
                      {item.type}
                      {item.key ? "/" + item.key : ""}
                    </span>
                    <span className="pill pill-score">{Number(item.score).toFixed(2)}</span>
                  </>
                ) : (
                  <span className="pill pill-type">{item.title}</span>
                )}
                <span className={"pill " + (item.status === "included" ? "pill-ok" : "pill-warn")}>
                  {item.status === "included" ? "included" : "dropped"}
                </span>
                <span className="context-tokens">{item.tokens} tok</span>
              </div>
              <p>{item.content}</p>
              {item.status === "dropped" && item.reason && (
                <p className="context-reason">Reason: {item.reason}. It stays out of the model window.</p>
              )}
            </li>
          ))}
        </ul>
      )}

      {section.kind === "memory" && section.items.length === 0 && (
        <p className="empty">No stored memory matched this message, so this block is empty.</p>
      )}
      {section.kind === "knowledge" && section.configured && !section.error && section.items.length === 0 && (
        <p className="empty">No knowledge passage matched this message.</p>
      )}

      {section.kind === "user_message" && <p className="context-block">{section.items[0].content}</p>}
    </article>
  );
}

export default function ContextPanel({ tenant, user, showToast }) {
  const [text, setText] = useState(EXAMPLES[0]);
  const [budget, setBudget] = useState("");
  const [packet, setPacket] = useState(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState("");
  const copyTimer = useRef(null);

  useEffect(() => () => clearTimeout(copyTimer.current), []);

  async function preview(messageText) {
    const value = (messageText ?? text).trim();
    if (!value || running) return;
    setRunning(true);
    setError("");
    try {
      const body = { message: value };
      if (budget !== "" && Number.isFinite(Number(budget))) body.budget_tokens = Number(budget);
      const data = await api("/v1/memory/context", { tenant, user, method: "POST", body });
      setPacket(data);
      showToast("Context packet built. No model call, no memory write.", "ok");
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  }

  async function onCopy() {
    if (!packet) return;
    const ok = await copyText(packet.rendered);
    setCopied(ok ? "ok" : "error");
    clearTimeout(copyTimer.current);
    copyTimer.current = setTimeout(() => setCopied(""), 1600);
  }

  const budgetInfo = packet ? packet.token_budget : null;
  const percent = budgetInfo ? Math.min(100, Math.round((budgetInfo.used_tokens / budgetInfo.limit_tokens) * 100)) : 0;

  return (
    <div id="panel-context" className="planner-panel" role="tabpanel" aria-labelledby="tab-context">
      <div className="card planner-form" data-reveal>
        <span className="eyebrow">Context engineering</span>
        <h3>See what enters the model window.</h3>
        <p className="hint">
          A context packet is the exact set of blocks the agent harness sends to the model for one message:
          instructions, recalled memory, knowledge passages, and the message. Each block is counted against a
          token budget. Blocks that do not fit are listed as dropped. No model is called, and no memory changes.
        </p>
        <div className="planner-chips" role="group" aria-label="Example messages">
          {EXAMPLES.map((example) => (
            <button
              key={example}
              type="button"
              className="chip"
              onClick={() => {
                setText(example);
                preview(example);
              }}
            >
              {example}
            </button>
          ))}
        </div>
        <form
          onSubmit={(event) => {
            event.preventDefault();
            preview();
          }}
        >
          <label htmlFor="context-message">
            User message
            <textarea
              id="context-message"
              rows={2}
              maxLength={4000}
              value={text}
              onChange={(event) => setText(event.target.value)}
              placeholder="Which currency should I use?"
            />
          </label>
          <div className="plan-approval-row plan-approval-buttons-row">
            <label className="context-budget-field">
              Token budget (optional)
              <input
                id="context-budget"
                type="number"
                min="64"
                max="8192"
                inputMode="numeric"
                value={budget}
                onChange={(event) => setBudget(event.target.value)}
                placeholder="1024"
              />
            </label>
            <div className="plan-approval-buttons">
              <button type="submit" id="preview-context" className="btn primary" disabled={running || !text.trim()}>
                {running ? "Assembling…" : "Preview context"}
              </button>
            </div>
          </div>
        </form>
        {error && (
          <p className="planner-error" role="alert">
            {error}
          </p>
        )}
      </div>

      <div className="planner-result" aria-live="polite" aria-busy={running}>
        {!packet && (
          <div className="card" data-reveal>
            <p className="empty">
              No context packet yet. Type a message, or pick an example, and press Preview context.
            </p>
          </div>
        )}

        {packet && (
          <>
            <div className="card plan-summary context-summary" data-reveal>
              <div className="plan-summary-head">
                <div>
                  <span className="plan-area">Context packet</span>
                  <h3>{packet.query}</h3>
                </div>
                <div className="plan-pills">
                  <span className="pill pill-ok">read-only</span>
                  <span className="pill">no model call</span>
                  <span className="pill" title={packet.context_hash}>
                    hash {packet.context_hash.slice(0, 12)}…
                  </span>
                </div>
              </div>
              <p className="hint">
                Assembly order: {packet.assembly_order.join(" → ")}. Same message and memory give the same context
                hash. A different budget or different memory changes the hash.
              </p>
            </div>

            <div className="card context-budget" data-reveal>
              <div className="context-budget-head">
                <div>
                  <span className="plan-area">Token budget</span>
                  <h3>
                    {budgetInfo.used_tokens} of {budgetInfo.limit_tokens} tokens used
                    {budgetInfo.over_budget && <span className="pill pill-danger">over budget</span>}
                  </h3>
                </div>
                <span className="context-tokens">
                  {budgetInfo.remaining_tokens} left · {percent}% used
                </span>
              </div>
              <div
                className="context-meter"
                role="progressbar"
                aria-label="Context token budget used"
                aria-valuemin={0}
                aria-valuemax={budgetInfo.limit_tokens}
                aria-valuenow={Math.min(budgetInfo.used_tokens, budgetInfo.limit_tokens)}
              >
                <span
                  className={"context-meter-fill" + (budgetInfo.over_budget ? " is-over" : "")}
                  style={{ width: percent + "%" }}
                />
              </div>
              <p className="hint">
                Estimator: {budgetInfo.estimator}. Memory included: {packet.counts.memory_included} of{" "}
                {packet.counts.memory_candidates}; dropped: {packet.counts.memory_dropped}.
              </p>
            </div>

            <div className="context-grid">
              {packet.sections.map((section) => (
                <SectionCard key={section.kind} section={section} />
              ))}
            </div>

            <div className="card plan-params context-rendered" data-reveal>
              <div className="qs-code-head">
                <div>
                  <h3>Assembled context window</h3>
                  <p className="hint">This is the text blocks an agent harness would pass to a model, in order.</p>
                </div>
                <button
                  type="button"
                  id="copy-context"
                  className={"btn ghost small qs-copy" + (copied === "ok" ? " is-copied" : "")}
                  onClick={onCopy}
                  aria-label="Copy the assembled context"
                >
                  <CopyIcon done={copied === "ok"} />
                  <span className="btn-label" aria-live="polite">
                    {copied === "error" ? "Copy failed" : copied === "ok" ? "Copied" : "Copy"}
                  </span>
                </button>
              </div>
              <pre className="qs-code" tabIndex={0} aria-label="Assembled context window">
                <code>
                  {packet.rendered.split("\n").map((line, index) => (
                    <span
                      key={index}
                      className={
                        "qs-line" +
                        (/^\[(instructions|memory|knowledge|user_message)/.test(line) ? " is-comment" : "") +
                        (line.startsWith("[memory omitted") || line.startsWith("[knowledge omitted") ? " is-comment" : "")
                      }
                    >
                      {line || " "}
                    </span>
                  ))}
                </code>
              </pre>
            </div>

            <ul className="plan-questions context-notes">
              {packet.notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
            <p className="plan-caveat">
              {packet.not_verified} This is a preview of the harness context: it is not a trace of a live model call.
            </p>
          </>
        )}
      </div>
    </div>
  );
}
