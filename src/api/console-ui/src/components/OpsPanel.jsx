import { useEffect, useState } from "react";
import { api, apiWithMeta, streamSse } from "../api.js";

const WEBHOOK_EVENTS = ["agents.run", "cloud.plan.created", "cloud.plan.approved", "arch.swarm.run", "webhook.test"];

export default function OpsPanel({ tenant, user, showToast }) {
  /* SSE stream state */
  const [traceMessage, setTraceMessage] = useState("I prefer EUR currency.");
  const [streaming, setStreaming] = useState(false);
  const [streamEvents, setStreamEvents] = useState([]);
  const [streamResult, setStreamResult] = useState(null);
  const [streamError, setStreamError] = useState("");

  /* Idempotency state */
  const [idemKey, setIdemKey] = useState("ops-replay-1");
  const [idemMessage, setIdemMessage] = useState("I prefer EUR currency.");
  const [idemBusy, setIdemBusy] = useState(false);
  const [idemResult, setIdemResult] = useState(null);
  const [idemError, setIdemError] = useState("");

  /* Webhooks state */
  const [webhooks, setWebhooks] = useState([]);
  const [webhookUrl, setWebhookUrl] = useState("https://example.com/hook");
  const [webhookEvents, setWebhookEvents] = useState(["agents.run", "webhook.test"]);
  const [webhookSecret, setWebhookSecret] = useState("");
  const [webhookBusy, setWebhookBusy] = useState(false);
  const [webhookDelivery, setWebhookDelivery] = useState(null);
  const [webhookError, setWebhookError] = useState("");

  /* Identity state */
  const [identities, setIdentities] = useState(null);
  const [agent, setAgent] = useState("memory");
  const [token, setToken] = useState(null);
  const [verifyResult, setVerifyResult] = useState(null);
  const [identityError, setIdentityError] = useState("");

  /* A2A state */
  const [card, setCard] = useState(null);
  const [a2aMessage, setA2aMessage] = useState("I prefer EUR currency.");
  const [a2aResult, setA2aResult] = useState(null);
  const [a2aError, setA2aError] = useState("");

  /* OTel state */
  const [traces, setTraces] = useState(null);
  const [exportResult, setExportResult] = useState(null);
  const [otelError, setOtelError] = useState("");

  async function loadWebhooks() {
    try {
      const data = await api("/v1/webhooks", { tenant, user });
      setWebhooks(Array.isArray(data.webhooks) ? data.webhooks : []);
    } catch {
      setWebhooks([]);
    }
  }

  async function loadIdentities() {
    try {
      const data = await api("/v1/agents/identities", { tenant, user });
      setIdentities(data);
      setIdentityError("");
    } catch (error) {
      setIdentityError(error.message);
    }
  }

  async function loadCard() {
    try {
      setCard(await api("/.well-known/agent-card.json", { tenant, user }));
      setA2aError("");
    } catch (error) {
      setA2aError(error.message);
    }
  }

  async function loadTraces() {
    try {
      const data = await api("/v1/observability/genai?limit=5", { tenant, user });
      setTraces(data);
      setOtelError("");
    } catch (error) {
      setOtelError(error.message);
    }
  }

  useEffect(() => {
    let alive = true;
    Promise.allSettled([
      api("/v1/webhooks", { tenant, user }),
      api("/v1/agents/identities", { tenant, user }),
      api("/.well-known/agent-card.json", { tenant, user }),
      api("/v1/observability/genai?limit=5", { tenant, user }),
    ]).then(([hooks, ids, agentCard, otel]) => {
      if (!alive) return;
      if (hooks.status === "fulfilled") setWebhooks(Array.isArray(hooks.value.webhooks) ? hooks.value.webhooks : []);
      if (ids.status === "fulfilled") setIdentities(ids.value);
      if (agentCard.status === "fulfilled") setCard(agentCard.value);
      if (otel.status === "fulfilled") setTraces(otel.value);
    });
    return () => {
      alive = false;
    };
  }, [tenant, user]);

  /* ---------- SSE stream ---------- */
  async function runStream() {
    if (streaming || !traceMessage.trim()) return;
    setStreaming(true);
    setStreamError("");
    setStreamResult(null);
    setStreamEvents([]);
    try {
      const events = await streamSse("/v1/agents/run/stream", {
        tenant,
        user,
        body: { message: traceMessage.trim() },
        onEvent: (name, data) => {
          if (name === "agent.step") setStreamEvents((current) => [...current, { name, ...data }]);
        },
      });
      const completed = events.find((event) => event.name === "run.completed");
      const failed = events.find((event) => event.name === "run.error");
      if (failed) {
        setStreamError(failed.data.detail || "Run failed.");
        showToast(failed.data.detail || "Run failed", "error");
      } else if (completed) {
        setStreamResult(completed.data.result);
        showToast(`Stream finished: ${completed.data.result.hops} hop(s), route ${completed.data.result.route}`, "ok");
      }
    } catch (error) {
      setStreamError(error.message);
      showToast(error.message, "error");
    } finally {
      setStreaming(false);
    }
  }

  /* ---------- Idempotency ---------- */
  async function runIdempotent() {
    if (idemBusy || !idemKey.trim() || !idemMessage.trim()) return;
    setIdemBusy(true);
    setIdemError("");
    setIdemResult(null);
    const options = {
      tenant,
      user,
      method: "POST",
      body: { message: idemMessage.trim() },
      headers: { "Idempotency-Key": idemKey.trim() },
    };
    try {
      const first = await apiWithMeta("/v1/agents/run", options);
      const second = await apiWithMeta("/v1/agents/run", options);
      const sameRun = first.data.run_id === second.data.run_id;
      setIdemResult({
        firstRun: first.data.run_id,
        secondRun: second.data.run_id,
        replayed: second.replayed,
        sameRun,
      });
      showToast(
        second.replayed && sameRun ? "Second call replayed from the idempotency key table" : "Both calls ran",
        second.replayed && sameRun ? "ok" : "error"
      );
    } catch (error) {
      setIdemError(error.message);
      showToast(error.message, "error");
    } finally {
      setIdemBusy(false);
    }
  }

  /* ---------- Webhooks ---------- */
  function toggleWebhookEvent(eventName) {
    setWebhookEvents((current) =>
      current.includes(eventName) ? current.filter((item) => item !== eventName) : [...current, eventName]
    );
  }

  async function registerWebhook(event) {
    event.preventDefault();
    if (webhookBusy) return;
    setWebhookBusy(true);
    setWebhookError("");
    setWebhookSecret("");
    setWebhookDelivery(null);
    try {
      const data = await api("/v1/webhooks", {
        tenant,
        user,
        method: "POST",
        body: { url: webhookUrl.trim(), events: webhookEvents },
      });
      setWebhookSecret(data.secret);
      await loadWebhooks();
      showToast("Webhook registered. Copy the secret now.", "ok");
    } catch (error) {
      setWebhookError(error.message);
      showToast(error.message, "error");
    } finally {
      setWebhookBusy(false);
    }
  }

  async function testWebhook(id) {
    setWebhookError("");
    setWebhookDelivery(null);
    try {
      const data = await api(`/v1/webhooks/${id}/test`, { tenant, user, method: "POST" });
      setWebhookDelivery(data);
      showToast(data.ok ? `Webhook delivered (${data.status || "ok"})` : "Webhook delivery failed", data.ok ? "ok" : "error");
      await loadWebhooks();
    } catch (error) {
      setWebhookError(error.message);
      showToast(error.message, "error");
    }
  }

  async function deleteWebhook(id) {
    setWebhookError("");
    try {
      await api(`/v1/webhooks/${id}`, { tenant, user, method: "DELETE" });
      await loadWebhooks();
      showToast("Webhook removed", "ok");
    } catch (error) {
      setWebhookError(error.message);
      showToast(error.message, "error");
    }
  }

  /* ---------- Agent identities ---------- */
  async function issueToken() {
    setIdentityError("");
    setVerifyResult(null);
    try {
      const data = await api("/v1/agents/identity/token", {
        tenant,
        user,
        method: "POST",
        body: { agent },
      });
      setToken(data);
      showToast(`Local agent token issued for ${agent} (${data.expires_in}s)`, "ok");
    } catch (error) {
      setIdentityError(error.message);
      showToast(error.message, "error");
    }
  }

  async function verifyToken() {
    if (!token) return;
    setIdentityError("");
    try {
      const data = await api("/v1/agents/identity/verify", {
        tenant,
        user,
        method: "POST",
        body: { token: token.token },
      });
      setVerifyResult(data);
      showToast(data.valid ? "Agent token valid" : `Agent token rejected: ${data.reason}`, data.valid ? "ok" : "error");
    } catch (error) {
      setIdentityError(error.message);
      showToast(error.message, "error");
    }
  }

  /* ---------- A2A ---------- */
  async function sendA2a(event) {
    event.preventDefault();
    if (!a2aMessage.trim()) return;
    setA2aError("");
    setA2aResult(null);
    try {
      const data = await api("/a2a", {
        tenant,
        user,
        method: "POST",
        body: {
          jsonrpc: "2.0",
          id: 1,
          method: "message/send",
          params: {
            message: {
              kind: "message",
              role: "user",
              messageId: "msg_console",
              parts: [{ kind: "text", text: a2aMessage.trim() }],
            },
          },
        },
      });
      if (data.error) {
        setA2aError(data.error.message || "A2A error");
        showToast(data.error.message || "A2A error", "error");
        return;
      }
      setA2aResult(data.result);
      showToast(`A2A task ${data.result.status.state}: ${data.result.id}`, "ok");
    } catch (error) {
      setA2aError(error.message);
      showToast(error.message, "error");
    }
  }

  /* ---------- OTel ---------- */
  async function exportTraces() {
    setOtelError("");
    setExportResult(null);
    try {
      const data = await api("/v1/observability/export", { tenant, user, method: "POST" });
      setExportResult(data);
      showToast(
        data.exported ? `Exported ${data.spans} span(s)` : data.reason || "Local OTLP JSON only",
        data.exported ? "ok" : "ok"
      );
      await loadTraces();
    } catch (error) {
      setOtelError(error.message);
      showToast(error.message, "error");
    }
  }

  const a2aAnswer =
    a2aResult && a2aResult.status && a2aResult.status.message && a2aResult.status.message.parts
      ? a2aResult.status.message.parts.map((part) => part.text || "").join(" ")
      : "";

  return (
    <div id="panel-ops" className="vc-panel planner-panel ops-panel" role="tabpanel" aria-labelledby="tab-ops">
      <div className="card planner-form" data-reveal>
        <span className="eyebrow">Agent ops</span>
        <h3>Five agent-platform controls: stream traces, idempotency, signed webhooks, agent identity, A2A, and OTel.</h3>
        <p className="hint">
          Every control calls the live local API. Entra Agent ID, external A2A clients, real webhook receivers, and an
          OpenTelemetry collector are <strong>not verified</strong>. The UI says which mode each panel is in.
        </p>
      </div>

      <div className="ops-grid">
        {/* SSE stream */}
        <section className="card ops-card" data-ops="stream" data-reveal>
          <span className="eyebrow">A30 · SSE run trace</span>
          <h3>Stream a team run</h3>
          <label htmlFor="ops-trace-message">
            Trace message
            <input
              id="ops-trace-message"
              value={traceMessage}
              maxLength={4000}
              onChange={(event) => setTraceMessage(event.target.value)}
              disabled={streaming}
            />
          </label>
          <div className="team-actions">
            <button type="button" className="btn primary" onClick={runStream} disabled={streaming || !traceMessage.trim()}>
              {streaming ? "Streaming…" : "Stream trace"}
            </button>
          </div>
          {streamError && (
            <p className="planner-error" role="alert">
              {streamError}
            </p>
          )}
          {streamEvents.length > 0 && (
            <ol className="ops-events" aria-label="Live run events">
              {streamEvents.map((event, index) => (
                <li key={`${event.agent}-${index}`} className="ops-event">
                  <strong>{event.agent}</strong> · {event.status} · {event.detail}
                </li>
              ))}
            </ol>
          )}
          {streamResult && (
            <div className="ops-stream-result">
              <div className="plan-pills">
                <span className="pill pill-ok">route {streamResult.route}</span>
                <span className="pill">{streamResult.hops} hop(s)</span>
                <span className="pill">{streamResult.answer_source}</span>
                <span className="pill">run {streamResult.run_id}</span>
              </div>
              <p className="hint">{streamResult.answer}</p>
            </div>
          )}
          {!streamResult && !streamError && streamEvents.length === 0 && (
            <p className="hint">Idle. Press Stream trace to watch run.started, agent.step, and run.completed events.</p>
          )}
        </section>

        {/* Idempotency */}
        <section className="card ops-card" data-ops="idempotency" data-reveal>
          <span className="eyebrow">A27 · Idempotency key</span>
          <h3>Replay one key twice</h3>
          <label htmlFor="ops-idem-key">
            Idempotency key
            <input id="ops-idem-key" value={idemKey} maxLength={80} onChange={(event) => setIdemKey(event.target.value)} disabled={idemBusy} />
          </label>
          <label htmlFor="ops-idem-message">
            Replay message
            <input id="ops-idem-message" value={idemMessage} maxLength={4000} onChange={(event) => setIdemMessage(event.target.value)} disabled={idemBusy} />
          </label>
          <div className="team-actions">
            <button type="button" className="btn primary" onClick={runIdempotent} disabled={idemBusy || !idemKey.trim() || !idemMessage.trim()}>
              {idemBusy ? "Running twice…" : "Run twice with key"}
            </button>
          </div>
          {idemError && (
            <p className="planner-error" role="alert">
              {idemError}
            </p>
          )}
          {idemResult && (
            <div className="ops-idem-result">
              <div className="plan-pills">
                <span className={idemResult.replayed ? "pill pill-ok" : "pill pill-warn"}>Replayed: {idemResult.replayed ? "yes" : "no"}</span>
                <span className={idemResult.sameRun ? "pill pill-ok" : "pill pill-danger"}>Same run: {idemResult.sameRun ? "yes" : "no"}</span>
              </div>
              <p className="hint">
                First run: <code>{idemResult.firstRun}</code>
                <br />
                Second run: <code>{idemResult.secondRun}</code>
              </p>
            </div>
          )}
        </section>

        {/* Signed webhooks */}
        <section className="card ops-card" data-ops="webhooks" data-reveal>
          <span className="eyebrow">A27 · Signed webhooks</span>
          <h3>Register a receiver</h3>
          <form onSubmit={registerWebhook} className="ops-form">
            <label htmlFor="ops-webhook-url">
              Webhook URL
              <input
                id="ops-webhook-url"
                value={webhookUrl}
                maxLength={2048}
                onChange={(event) => setWebhookUrl(event.target.value)}
                disabled={webhookBusy}
              />
            </label>
            <fieldset className="ops-checks">
              <legend>Events</legend>
              {WEBHOOK_EVENTS.map((eventName) => (
                <label key={eventName} className="ops-check">
                  <input
                    type="checkbox"
                    checked={webhookEvents.includes(eventName)}
                    onChange={() => toggleWebhookEvent(eventName)}
                    disabled={webhookBusy}
                  />
                  {eventName}
                </label>
              ))}
            </fieldset>
            <div className="team-actions">
              <button type="submit" className="btn primary" disabled={webhookBusy || !webhookUrl.trim() || webhookEvents.length === 0}>
                {webhookBusy ? "Registering…" : "Register webhook"}
              </button>
            </div>
          </form>
          {webhookError && (
            <p className="planner-error" role="alert">
              {webhookError}
            </p>
          )}
          {webhookSecret && (
            <p className="ops-secret" data-ops-secret>
              Secret shown once: <code>{webhookSecret}</code>
            </p>
          )}
          {webhooks.length === 0 ? (
            <p className="hint">No webhooks registered for this user yet.</p>
          ) : (
            <ul className="ops-list">
              {webhooks.map((hook) => (
                <li key={hook.id} className="ops-row ops-webhook">
                  <div>
                    <strong>{hook.url}</strong>
                    <p className="hint">
                      {hook.events.join(", ")} · {hook.id}
                      {hook.last_delivery ? ` · last ${hook.last_delivery.ok ? "ok" : "failed"} (${hook.last_delivery.event})` : ""}
                    </p>
                  </div>
                  <div className="team-actions">
                    <button type="button" className="btn ghost small" onClick={() => testWebhook(hook.id)}>
                      Send test
                    </button>
                    <button type="button" className="btn ghost small danger" onClick={() => deleteWebhook(hook.id)}>
                      Delete
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
          {webhookDelivery && (
            <p className={webhookDelivery.ok ? "hint ops-delivery" : "planner-error ops-delivery"}>
              {webhookDelivery.ok
                ? `Delivery ${webhookDelivery.delivery_id} accepted with status ${webhookDelivery.status}.`
                : `Delivery ${webhookDelivery.delivery_id} failed: ${webhookDelivery.error}`}
            </p>
          )}
        </section>

        {/* Agent identities */}
        <section className="card ops-card" data-ops="identity" data-reveal>
          <span className="eyebrow">A26 · Agent identity</span>
          <h3>Issue a local agent token</h3>
          <p className="hint">
            Mode: <strong>{identities ? identities.mode : "loading…"}</strong>
            {identities ? (
              <>
                {" "}· blueprint <code>{identities.blueprint_id}</code>
              </>
            ) : null}
          </p>
          <label htmlFor="ops-agent">
            Agent identity
            <select id="ops-agent" value={agent} onChange={(event) => setAgent(event.target.value)}>
              {(identities && identities.agents ? identities.agents : [{ agent: "memory", name: "Memory agent" }]).map((row) => (
                <option key={row.agent} value={row.agent}>
                  {row.agent} · {row.name}
                </option>
              ))}
            </select>
          </label>
          <div className="team-actions">
            <button type="button" className="btn primary" onClick={issueToken}>
              Issue local token
            </button>
            <button type="button" className="btn ghost" onClick={verifyToken} disabled={!token}>
              Verify token
            </button>
          </div>
          {identityError && (
            <p className="planner-error" role="alert">
              {identityError}
            </p>
          )}
          {token && (
            <p className="hint ops-token">
              Token for <strong>{token.claims.agent}</strong> · scope {token.claims.scope} · expires in {token.expires_in}s
              <br />
              <code>{token.token.slice(0, 42)}…</code>
            </p>
          )}
          {verifyResult && (
            <p className={verifyResult.valid ? "hint ops-verify" : "planner-error ops-verify"}>
              {verifyResult.valid ? `Valid local token for ${verifyResult.claims.agent}.` : `Rejected: ${verifyResult.reason}.`}
            </p>
          )}
          <p className="hint">Live Entra Agent ID provisioning and Entra-issued tokens are not verified.</p>
        </section>

        {/* A2A */}
        <section className="card ops-card" data-ops="a2a" data-reveal>
          <span className="eyebrow">A25 · A2A</span>
          <h3>Agent card and message/send</h3>
          <div className="team-actions">
            <button type="button" className="btn ghost small" onClick={loadCard}>
              Load agent card
            </button>
          </div>
          {card && (
            <p className="hint ops-card-json">
              Card: <strong>{card.name}</strong> · v{card.version} · streaming {card.capabilities && card.capabilities.streaming ? "yes" : "no"} ·{" "}
              {card.skills ? card.skills.length : 0} skill(s) · <code>{card.url}</code>
            </p>
          )}
          <form onSubmit={sendA2a} className="ops-form">
            <label htmlFor="ops-a2a-message">
              A2A message
              <input id="ops-a2a-message" value={a2aMessage} maxLength={4000} onChange={(event) => setA2aMessage(event.target.value)} />
            </label>
            <div className="team-actions">
              <button type="submit" className="btn primary" disabled={!a2aMessage.trim()}>
                Send A2A message
              </button>
            </div>
          </form>
          {a2aError && (
            <p className="planner-error" role="alert">
              {a2aError}
            </p>
          )}
          {a2aResult && (
            <div className="ops-a2a-result">
              <div className="plan-pills">
                <span className="pill pill-ok">{a2aResult.kind}</span>
                <span className="pill pill-ok">{a2aResult.status.state}</span>
                <span className="pill">task {a2aResult.id}</span>
              </div>
              <p className="hint">{a2aAnswer}</p>
            </div>
          )}
          <p className="hint">A working A2A-shaped subset. External A2A clients and official conformance are not verified.</p>
        </section>

        {/* OTel */}
        <section className="card ops-card" data-ops="otel" data-reveal>
          <span className="eyebrow">A24 · OTel GenAI</span>
          <h3>OTLP trace export</h3>
          {traces ? (
            <p className="hint ops-otel-meta">
              Mode: <strong>{traces.mode}</strong> · collector {traces.endpoint_configured ? "configured" : "not set"} ·{" "}
              {traces.trace_count} trace(s) · {traces.span_count} span(s)
            </p>
          ) : (
            <p className="hint">Trace summary not loaded yet.</p>
          )}
          <div className="team-actions">
            <button type="button" className="btn ghost small" onClick={loadTraces}>
              Load traces
            </button>
            <button type="button" className="btn primary" onClick={exportTraces}>
              Export traces
            </button>
          </div>
          {otelError && (
            <p className="planner-error" role="alert">
              {otelError}
            </p>
          )}
          {exportResult && (
            <div className="ops-otel-result">
              <div className="plan-pills">
                <span className={exportResult.exported ? "pill pill-ok" : "pill pill-warn"}>
                  {exportResult.exported ? "exported" : "local only"}
                </span>
                <span className="pill">{exportResult.spans} span(s)</span>
              </div>
              <p className="hint">
                {exportResult.exported
                  ? `Sent to ${exportResult.outcome && exportResult.outcome.url ? exportResult.outcome.url : "configured collector"}.`
                  : exportResult.reason}
              </p>
            </div>
          )}
          <p className="hint">A real OTel collector or Azure Monitor export is not verified.</p>
        </section>
      </div>

      <p className="plan-caveat">
        Local mode is verified by tests. Live Entra Agent ID, external A2A conformance, real webhook receivers, a shared
        idempotency store, and a live OTel collector are not verified. See docs/agent-interop-and-ops.md.
      </p>
    </div>
  );
}
