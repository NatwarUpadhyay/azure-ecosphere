import { useEffect, useRef, useState } from "react";
import { api, daysLeft } from "../api.js";

const AUDIT_LABELS = {
  "memory.remember": "remembered",
  "memory.recall": "recalled",
  "memory.forget": "forgot",
  "memory.consolidate": "consolidated",
  "memory.sweep": "swept",
  "memory.remember.rejected": "refused secret",
  "memory.remember.quota_exceeded": "quota hit",
  "memory.turn.quota_exceeded": "turn quota hit",
  "memory.export": "exported data",
  "cloud.plan.created": "plan created",
  "cloud.plan.approved": "plan approved",
  "cloud.plan.rejected": "plan rejected",
  "cloud.plan.approval_denied": "approval denied",
};

function auditKind(event) {
  if (event.event === "memory.remember.rejected") return "danger";
  if (event.event === "memory.forget" || event.event.startsWith("memory.turn.quota") || event.event === "memory.remember.quota_exceeded") {
    return "warn";
  }
  return "ok";
}

function auditDetail(event) {
  const extra = [];
  if (event.type) extra.push(event.type + (event.key ? "/" + event.key : ""));
  if (event.key && !event.type) extra.push("key " + event.key);
  if (event.plan_hash) extra.push("plan " + event.plan_hash.slice(0, 10));
  if (event.approver) extra.push("approver " + event.approver);
  if (event.deleted !== undefined) extra.push("deleted " + event.deleted);
  if (event.returned) extra.push("returned " + event.returned.length);
  if (event.expired !== undefined) extra.push("expired " + event.expired + ", merged " + event.merged);
  if (event.reason) extra.push(event.reason);
  return extra.join(" · ") || "—";
}

function RefreshIcon() {
  return (
    <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <path d="M13 8a5 5 0 1 1-1.5-3.5M13 3v2.5h-2.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function ConsolidateIcon() {
  return (
    <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <path d="M3 4h10M3 8h10M3 12h6" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function TrashIcon() {
  return (
    <svg className="icon" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <path d="M3 5h10M6.5 5V3.5h3V5M4.5 5l.6 8h5.8l.6-8M4 8h.01M6.5 7.5v3.5M9.5 7.5v3.5" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export default function MemoryPanel({
  items,
  events,
  tenant,
  user,
  onRemember,
  onForget,
  onConsolidate,
  onForgetAll,
  onRefresh,
}) {
  const [chain, setChain] = useState(null);
  const [type, setType] = useState("profile");
  const [key, setKey] = useState("currency");
  const [content, setContent] = useState("");
  const [ttl, setTtl] = useState("");
  const [confidence, setConfidence] = useState("0.9");
  const [confirmForget, setConfirmForget] = useState(false);
  const confirmTimer = useRef(null);

  useEffect(() => () => clearTimeout(confirmTimer.current), []);

  async function verifyChain() {
    try {
      setChain(await api("/v1/memory/audit/verify", { tenant, user }));
    } catch {
      setChain({ valid: false, events: 0, head: null });
    }
  }

  useEffect(() => {
    verifyChain();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tenant, user, events.length]);

  async function forgetAll() {
    if (!confirmForget) {
      setConfirmForget(true);
      clearTimeout(confirmTimer.current);
      confirmTimer.current = setTimeout(() => setConfirmForget(false), 4000);
      return;
    }
    clearTimeout(confirmTimer.current);
    setConfirmForget(false);
    await onForgetAll();
  }

  async function submit(event) {
    event.preventDefault();
    const payload = {
      type,
      key: key.trim() || null,
      content: content.trim(),
      confidence: Number(confidence || 0.8),
    };
    if (ttl.trim()) payload.ttl_days = Number(ttl.trim());
    const ok = await onRemember(payload);
    if (ok) setContent("");
  }

  return (
    <section className="panel active" id="panel-memory" role="tabpanel" aria-labelledby="tab-memory">
      <div className="grid">
        <div className="card" data-reveal>
          <h2>Add memory directly</h2>
          <p className="hint">
            Write with an explicit type, key slot, and time-to-live. A new item with the same type and key supersedes the
            old one.
          </p>
          <form id="remember-form" onSubmit={submit}>
            <div className="row">
              <label>
                Type
                <select value={type} onChange={(e) => setType(e.target.value)}>
                  <option value="profile">profile — preference (180d)</option>
                  <option value="procedure">procedure — how-to (no expiry)</option>
                  <option value="episode">episode — event (30d)</option>
                  <option value="session">session — short-lived (1d)</option>
                </select>
              </label>
              <label>
                Key (slot)
                <input value={key} onChange={(e) => setKey(e.target.value)} placeholder="currency" />
              </label>
            </div>
            <label>
              Content
              <textarea
                rows="3"
                value={content}
                onChange={(e) => setContent(e.target.value)}
                placeholder="I prefer short answers and EUR currency."
              />
            </label>
            <div className="row">
              <label>
                TTL days (optional)
                <input type="number" min="1" max="3650" value={ttl} onChange={(e) => setTtl(e.target.value)} placeholder="policy default" />
              </label>
              <label>
                Confidence
                <input type="number" min="0" max="1" step="0.05" value={confidence} onChange={(e) => setConfidence(e.target.value)} />
              </label>
            </div>
            <button type="submit" className="btn primary">
              Remember this
            </button>
          </form>
          <p className="hint form-note">
            Governance test: content like <code>password=hunter2</code> is refused with 422.
          </p>
          <div className="actions">
            <button id="refresh" className="btn ghost" onClick={onRefresh}>
              <RefreshIcon />
              <span className="btn-label">Refresh</span>
            </button>
            <button id="consolidate" className="btn ghost" onClick={onConsolidate}>
              <ConsolidateIcon />
              <span className="btn-label">Consolidate</span>
            </button>
            <button id="forget-all" className={"btn ghost danger" + (confirmForget ? " is-confirming" : "")} onClick={forgetAll}>
              <TrashIcon />
              <span className="btn-label">{confirmForget ? "Click again to forget all" : "Forget everything"}</span>
            </button>
          </div>
        </div>

        <div className="card" data-reveal>
          <h2>Stored memory</h2>
          <p className="hint">Only active, unexpired items. Superseded and deleted items stay in the audit log.</p>
          <div id="memory-list" className="memory-list">
            {items.length === 0 ? (
              <p className="empty">No memory yet. Say a preference in the Agent demo, or use the form.</p>
            ) : (
              items.map((item) => (
                <article key={item.id} className={"mem-card type-" + item.type}>
                  <div className="mem-head">
                    <span className="pill pill-type">{item.type}</span>
                    {item.key && <span className="key">{item.key}</span>}
                    <span className="pill">{daysLeft(item.expires_at)}</span>
                  </div>
                  <p className="mem-content">{item.content}</p>
                  <div className="mem-foot">
                    <span>confidence {Number(item.confidence).toFixed(2)}</span>
                    <span>used {item.use_count}×</span>
                    <button className="btn ghost danger small" onClick={() => onForget(item.id)}>
                      Forget
                    </button>
                  </div>
                </article>
              ))
            )}
          </div>
        </div>
      </div>

      <div className="card audit-card" data-reveal>
        <h2>Audit trail</h2>
        <p className="hint">
          Every remember, recall, forget, refusal, consolidation, plan, and approval is recorded for this tenant and
          user. Each event carries a hash that links to the event before it; edit or remove one and the chain breaks.
        </p>
        <div className="chain-row">
          <span className={"pill " + (chain ? (chain.valid ? "pill-ok" : "pill-danger") : "")} id="chain-status">
            audit chain {chain ? (chain.valid ? "valid" : "broken") : "checking…"}
          </span>
          {chain && (
            <span className="chain-meta">
              {chain.events} event{chain.events === 1 ? "" : "s"} · head{" "}
              <code>{chain.head ? chain.head.slice(0, 12) + "…" : "—"}</code>
            </span>
          )}
          <button type="button" id="verify-chain" className="btn ghost small" onClick={verifyChain}>
            <span className="btn-label">Verify chain</span>
          </button>
        </div>
        <div id="audit-list" className="audit-list">
          {events.length === 0 ? (
            <p className="empty">No audit events yet.</p>
          ) : (
            events.map((event, index) => (
              <div key={index} className="audit-row">
                <span className={"pill audit-" + auditKind(event)}>{AUDIT_LABELS[event.event] || event.event}</span>
                <span className="audit-detail">{auditDetail(event)}</span>
                <span className="audit-time">{new Date(event.at).toLocaleTimeString()}</span>
              </div>
            ))
          )}
        </div>
      </div>
    </section>
  );
}
