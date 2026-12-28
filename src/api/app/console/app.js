const $ = (id) => document.getElementById(id);

function headers() {
  return {
    "Content-Type": "application/json",
    "X-Ecosphere-Tenant": $("tenant").value.trim() || "contoso",
    "X-Ecosphere-User": $("user").value.trim() || "u_482",
  };
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

let toastTimer;
function toast(message, kind = "ok") {
  const el = $("toast");
  el.textContent = message;
  el.className = "toast " + kind;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 3200);
}

async function api(path, options = {}) {
  const response = await fetch(path, { ...options, headers: headers() });
  const text = await response.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { /* keep null */ }
  if (!response.ok) {
    let detail = data && data.detail ? data.detail : response.statusText;
    if (typeof detail !== "string") detail = JSON.stringify(detail);
    throw new Error(detail);
  }
  return data;
}

/* ---------- Tabs ---------- */
function selectTab(tab, focus = false) {
  document.querySelectorAll(".tab").forEach((t) => {
    const active = t === tab;
    t.classList.toggle("active", active);
    t.setAttribute("aria-selected", active ? "true" : "false");
    if (active && focus) t.focus();
  });
  document.querySelectorAll(".panel").forEach((p) => {
    p.classList.toggle("active", p.id === "panel-" + tab.dataset.tab);
  });
  if (tab.dataset.tab === "memory") { loadItems(); loadAudit(); }
}

const tabButtons = [...document.querySelectorAll(".tab")];
tabButtons.forEach((tab) => {
  tab.addEventListener("click", () => selectTab(tab));
  tab.addEventListener("keydown", (event) => {
    const index = tabButtons.indexOf(tab);
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      const next = (index + (event.key === "ArrowRight" ? 1 : -1) + tabButtons.length) % tabButtons.length;
      selectTab(tabButtons[next], true);
    } else if (event.key === "Home" || event.key === "End") {
      event.preventDefault();
      selectTab(tabButtons[event.key === "Home" ? 0 : tabButtons.length - 1], true);
    }
  });
});

/* ---------- Flow strip ---------- */
function resetFlow() {
  document.querySelectorAll(".flow-node").forEach((node) => {
    node.classList.remove("active", "done", "warn", "skip");
    const step = node.dataset.step;
    const original = {
      receive: "user sends a message",
      extract: "find durable facts",
      remember: "store, supersede, refuse secrets",
      recall: "rank relevant memory",
      knowledge: "optional: sources + citations",
      answer: "reply built from memory",
    }[step];
    node.querySelector("[data-detail]").textContent = original;
  });
}

async function animateFlow(steps) {
  resetFlow();
  const seen = new Set();
  for (const step of steps) {
    const node = document.querySelector(`.flow-node[data-step="${step.key}"]`);
    if (!node) continue;
    seen.add(step.key);
    node.classList.add("active");
    await sleep(140);
    node.classList.remove("active");
    node.classList.add(step.status === "warn" ? "warn" : step.status === "skip" ? "skip" : "done");
    node.querySelector("[data-detail]").textContent = step.detail;
  }
  // Knowledge is optional: show it as skipped when no knowledge client is set.
  if (!seen.has("knowledge")) {
    const node = document.querySelector('.flow-node[data-step="knowledge"]');
    if (node) node.classList.add("skip");
  }
}

/* ---------- Agent demo ---------- */
function itemBadge(item) {
  const slot = item.key ? `/${esc(item.key)}` : "";
  return `<span class="pill pill-type">${esc(item.type)}${slot}</span>`;
}

function turnCard(turn, message) {
  const trace = turn.steps.map((s) => `
    <div class="trace-step status-${esc(s.status)}">
      <span class="trace-dot"></span>
      <strong>${esc(s.title)}</strong>
      <span>${esc(s.detail)}</span>
    </div>`).join("");

  const remembered = turn.remembered.map((item) =>
    `<div class="mini-item">${itemBadge(item)}<span>${esc(item.content)}</span></div>`).join("");
  const recalled = turn.recalled.map((hit) =>
    `<div class="mini-item">${itemBadge(hit.item)}<span class="score">${Number(hit.score).toFixed(2)}</span><span>${esc(hit.item.content)}</span></div>`).join("");
  const citations = (turn.citations || []).map((citation) =>
    `<div class="mini-item"><span class="pill pill-type">${esc(citation.title)}</span><span>${esc(citation.content)}</span></div>`).join("");

  return `
    <article class="turn">
      <div class="bubble user">${esc(message)}</div>
      <div class="bubble answer">${esc(turn.answer)}</div>
      <div class="turn-meta">
        <span class="pill">session ${esc(turn.session_id)}</span>
        ${turn.remembered.length ? `<span class="pill pill-ok">+${turn.remembered.length} stored</span>` : ""}
        ${turn.recalled.length ? `<span class="pill pill-score">${turn.recalled.length} recalled</span>` : ""}
        ${turn.citations && turn.citations.length ? `<span class="pill pill-type">${turn.citations.length} citation(s)</span>` : ""}
        ${turn.forgotten ? `<span class="pill pill-warn">${turn.forgotten} forgotten</span>` : ""}
        ${turn.rejected.length ? `<span class="pill pill-danger">refused (secret)</span>` : ""}
        ${turn.limited && turn.limited.length ? `<span class="pill pill-warn">item limit reached</span>` : ""}
        ${turn.answer_source === "model" ? `<span class="pill pill-ok">${esc(turn.answer_model || "model")}</span>` : ""}
        ${turn.answer_source === "model_fallback" ? `<span class="pill pill-warn">model failed · fallback</span>` : ""}
      </div>
      <div class="trace">${trace}</div>
      ${remembered ? `<div class="turn-items"><span class="turn-items-title">Saved</span>${remembered}</div>` : ""}
      ${recalled ? `<div class="turn-items"><span class="turn-items-title">Recalled</span>${recalled}</div>` : ""}
      ${citations ? `<div class="turn-items"><span class="turn-items-title">Knowledge</span>${citations}</div>` : ""}
    </article>`;
}

let sessionId = null;

async function sendTurn(message, { animate = true, quiet = false } = {}) {
  const body = { message };
  if (sessionId) body.session_id = sessionId;
  const turn = await api("/v1/memory/turn", { method: "POST", body: JSON.stringify(body) });
  sessionId = turn.session_id;
  const transcript = $("transcript");
  const empty = transcript.querySelector(".empty");
  if (empty) empty.remove();
  transcript.insertAdjacentHTML("beforeend", turnCard(turn, message));
  transcript.lastElementChild.scrollIntoView({ behavior: "smooth", block: "nearest" });
  if (animate) await animateFlow(turn.steps);
  else resetFlow();
  if (!quiet) loadItems();
  loadAudit();
  return turn;
}

function newSession() {
  sessionId = null;
  $("transcript").innerHTML = '<p class="empty">New session. No chat history was kept — only stored memory.</p>';
  resetFlow();
}

$("new-session").addEventListener("click", () => {
  newSession();
  toast("Started a new session. Memory is still there.");
});

$("turn-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const input = $("turn-input");
  const message = input.value.trim();
  if (!message) return;
  input.value = "";
  try {
    await sendTurn(message);
  } catch (error) {
    toast(error.message, "error");
  }
});

$("chips").addEventListener("click", async (event) => {
  const chip = event.target.closest(".chip");
  if (!chip) return;
  try {
    await sendTurn(chip.dataset.msg);
  } catch (error) {
    toast(error.message, "error");
  }
});

function setButtonLabel(button, text) {
  const label = button.querySelector(".btn-label");
  if (label) label.textContent = text;
  else button.textContent = text;
}

let demoRunning = false;
$("run-demo").addEventListener("click", async () => {
  if (demoRunning) return;
  demoRunning = true;
  const button = $("run-demo");
  button.disabled = true;
  setButtonLabel(button, "Running…");
  try {
    const tenant = $("tenant").value.trim() || "contoso";
    const user = $("user").value.trim() || "u_482";
    await api("/v1/memory/forget", { method: "POST", body: JSON.stringify({ everything: true }) });
    newSession();
    const script = [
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
    for (const message of script) {
      if (message === "Which currency should I use?" && sessionId) {
        // New session: drop the chat session id, keep the transcript and memory.
        sessionId = null;
        const empty = $("transcript").querySelector(".empty");
        if (empty) empty.remove();
        $("transcript").insertAdjacentHTML(
          "beforeend",
          '<div class="session-break">new session · no chat history, only stored memory</div>'
        );
        await sleep(200);
      }
      await sendTurn(message);
      await sleep(250);
    }
    toast(`Demo finished for ${tenant}/${user}`);
    loadItems();
    loadAudit();
  } catch (error) {
    toast(error.message, "error");
  } finally {
    demoRunning = false;
    button.disabled = false;
    setButtonLabel(button, "Run full demo");
  }
});

/* ---------- Memory ---------- */
function daysLeft(expiresAt) {
  if (!expiresAt) return "no expiry";
  const ms = new Date(expiresAt).getTime() - Date.now();
  if (ms <= 0) return "expired";
  return Math.ceil(ms / 86400000) + "d left";
}

function itemCard(item) {
  return `
    <article class="mem-card type-${esc(item.type)}">
      <div class="mem-head">
        <span class="pill pill-type">${esc(item.type)}</span>
        ${item.key ? `<span class="key">${esc(item.key)}</span>` : ""}
        <span class="pill">${esc(daysLeft(item.expires_at))}</span>
      </div>
      <p class="mem-content">${esc(item.content)}</p>
      <div class="mem-foot">
        <span>confidence ${Number(item.confidence).toFixed(2)}</span>
        <span>used ${item.use_count}&times;</span>
        <button class="btn ghost danger small" data-forget="${esc(item.id)}">Forget</button>
      </div>
    </article>`;
}

async function loadHealth() {
  const el = $("health");
  try {
    const data = await api("/healthz");
    el.textContent = "api ok · v" + data.version + " · " + data.store + " store · " + data.answer_mode + " answers";
    el.className = "pill pill-ok";
  } catch {
    el.textContent = "api unreachable";
    el.className = "pill pill-warn";
  }
}

async function loadItems() {
  try {
    const items = await api("/v1/memory/items");
    $("memory-list").innerHTML = items.length
      ? items.map(itemCard).join("")
      : '<p class="empty">No memory yet. Say a preference in the Agent demo, or use the form.</p>';
  } catch (error) {
    $("memory-list").innerHTML = `<p class="empty">${esc(error.message)}</p>`;
  }
}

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
};

async function loadAudit() {
  try {
    const events = await api("/v1/memory/audit?limit=40");
    $("audit-list").innerHTML = events.length
      ? events.map((event) => {
          const label = AUDIT_LABELS[event.event] || event.event;
          const kind = event.event === "memory.remember.rejected" ? "danger"
            : event.event === "memory.forget" || event.event.startsWith("memory.turn.quota")
              || event.event === "memory.remember.quota_exceeded" ? "warn" : "ok";
          const extra = [];
          if (event.type) extra.push(event.type + (event.key ? "/" + event.key : ""));
          if (event.key && !event.type) extra.push("key " + event.key);
          if (event.deleted !== undefined) extra.push("deleted " + event.deleted);
          if (event.returned) extra.push("returned " + event.returned.length);
          if (event.expired !== undefined) extra.push("expired " + event.expired + ", merged " + event.merged);
          if (event.reason) extra.push(event.reason);
          const time = new Date(event.at).toLocaleTimeString();
          return `<div class="audit-row">
            <span class="pill audit-${kind}">${esc(label)}</span>
            <span class="audit-detail">${esc(extra.join(" · ") || "—")}</span>
            <span class="audit-time">${esc(time)}</span>
          </div>`;
        }).join("")
      : '<p class="empty">No audit events yet.</p>';
  } catch (error) {
    $("audit-list").innerHTML = `<p class="empty">${esc(error.message)}</p>`;
  }
}

$("remember-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const body = {
    type: $("mem-type").value,
    key: $("mem-key").value.trim() || null,
    content: $("mem-content").value.trim(),
    confidence: Number($("mem-confidence").value || 0.8),
  };
  const ttl = $("mem-ttl").value.trim();
  if (ttl) body.ttl_days = Number(ttl);
  try {
    await api("/v1/memory/remember", { method: "POST", body: JSON.stringify(body) });
    $("mem-content").value = "";
    toast("Remembered");
    await loadItems();
    await loadAudit();
  } catch (error) {
    toast(error.message, "error");
    loadAudit();
  }
});

$("memory-list").addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-forget]");
  if (!button) return;
  try {
    const data = await api("/v1/memory/forget", {
      method: "POST",
      body: JSON.stringify({ ids: [button.dataset.forget] }),
    });
    toast(data.deleted ? "Forgotten" : "Already gone");
    await loadItems();
    await loadAudit();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("consolidate").addEventListener("click", async () => {
  try {
    const data = await api("/v1/memory/consolidate", { method: "POST" });
    toast(`Consolidated: ${data.expired} expired, ${data.merged} merged, ${data.remaining} active`);
    await loadItems();
    await loadAudit();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("forget-all").addEventListener("click", async () => {
  try {
    const data = await api("/v1/memory/forget", {
      method: "POST",
      body: JSON.stringify({ everything: true }),
    });
    toast(`Forgot ${data.deleted} item(s)`);
    await loadItems();
    await loadAudit();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("refresh").addEventListener("click", () => {
  loadHealth();
  loadItems();
  loadAudit();
});

["tenant", "user"].forEach((id) => {
  $(id).addEventListener("change", () => {
    newSession();
    loadItems();
    loadAudit();
    $("eval-list").innerHTML = "";
    $("eval-summary").innerHTML = "";
  });
});

/* ---------- Eval gate ---------- */
$("run-evals").addEventListener("click", async () => {
  const button = $("run-evals");
  button.disabled = true;
  setButtonLabel(button, "Running…");
  try {
    const data = await api("/v1/evals/run", { method: "POST" });
    const gateOk = data.gate === "pass";
    $("eval-summary").innerHTML = `
      <div class="eval-tile"><span>Gate</span><strong class="${gateOk ? "ok" : "bad"}">${gateOk ? "PASS" : "FAIL"}</strong></div>
      <div class="eval-tile"><span>Scenarios</span><strong>${data.passed} / ${data.total}</strong></div>
      <div class="eval-tile"><span>Recall accuracy</span><strong>${data.accuracy.toFixed(2)} <small>min ${data.accuracy_min}</small></strong></div>
      <div class="eval-tile"><span>Stale violations</span><strong>${data.stale_violations} <small>max ${data.stale_violations_max}</small></strong></div>`;
    $("eval-list").innerHTML = data.results.map((r) => `
      <div class="eval-row ${r.passed ? "pass" : "fail"}">
        <span class="eval-mark ${r.passed ? "ok" : "bad"}">${r.passed ? "Pass" : "Fail"}</span>
        <div>
          <strong>${esc(r.id)}</strong>
          <span class="eval-comp">${esc(r.competency)}</span>
          ${r.problems.length ? `<span class="eval-problem">${esc(r.problems.join("; "))}</span>` : ""}
        </div>
      </div>`).join("");
    toast(gateOk ? "Eval gate passed" : "Eval gate failed", gateOk ? "ok" : "error");
  } catch (error) {
    toast(error.message, "error");
  } finally {
    button.disabled = false;
    setButtonLabel(button, "Run evals");
  }
});

loadHealth();
loadItems();
loadAudit();
