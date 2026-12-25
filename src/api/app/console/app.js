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

let toastTimer;
function toast(message, kind = "ok") {
  const el = $("toast");
  el.textContent = message;
  el.className = "toast " + kind;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 3200);
}

async function api(path, options = {}, withIdentity = true) {
  const response = await fetch(path, {
    ...options,
    headers: withIdentity ? headers() : { "Content-Type": "application/json" },
  });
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

function daysLeft(expiresAt) {
  if (!expiresAt) return "no expiry";
  const ms = new Date(expiresAt).getTime() - Date.now();
  if (ms <= 0) return "expired";
  return Math.ceil(ms / 86400000) + "d left";
}

function itemCard(item, score) {
  const scoreBadge = typeof score === "number"
    ? `<span class="pill pill-score">score ${score.toFixed(2)}</span>`
    : "";
  const forgetButton = typeof score === "number"
    ? ""
    : `<button class="ghost danger small" data-forget="${esc(item.id)}">Forget</button>`;
  return `
    <article class="mem-card type-${esc(item.type)}">
      <div class="mem-head">
        <span class="pill pill-type">${esc(item.type)}</span>
        ${item.key ? `<span class="key">${esc(item.key)}</span>` : ""}
        ${scoreBadge}
        <span class="pill">${esc(daysLeft(item.expires_at))}</span>
      </div>
      <p class="mem-content">${esc(item.content)}</p>
      <div class="mem-foot">
        <span>confidence ${Number(item.confidence).toFixed(2)}</span>
        <span>used ${item.use_count}&times;</span>
        ${forgetButton}
      </div>
    </article>`;
}

async function loadHealth() {
  const el = $("health");
  try {
    const data = await api("/healthz", {}, false);
    el.textContent = "api ok · " + data.store + " store";
    el.className = "pill pill-ok";
  } catch (error) {
    el.textContent = "api unreachable";
    el.className = "pill pill-warn";
  }
}

async function loadItems() {
  try {
    const items = await api("/v1/memory/items");
    const el = $("memory-list");
    el.innerHTML = items.length
      ? items.map((item) => itemCard(item)).join("")
      : '<p class="empty">No memory yet. Use Session A to store a fact.</p>';
  } catch (error) {
    toast(error.message, "error");
  }
}

function renderRecall(hits) {
  const el = $("recall-results");
  el.innerHTML = hits.length
    ? hits.map((hit) => itemCard(hit.item, hit.score)).join("")
    : '<p class="empty">Nothing in memory matched.</p>';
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
  } catch (error) {
    toast(error.message, "error");
  }
});

$("recall-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = $("recall-query").value.trim();
  try {
    const data = await api("/v1/memory/recall", {
      method: "POST",
      body: JSON.stringify({ query, limit: 5 }),
    });
    renderRecall(data.hits || []);
    if (!data.hits || data.hits.length === 0) toast("No memory matched", "warn");
  } catch (error) {
    toast(error.message, "error");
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
    $("recall-results").innerHTML = "";
    await loadItems();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("refresh").addEventListener("click", () => {
  loadHealth();
  loadItems();
});

["tenant", "user"].forEach((id) => {
  $(id).addEventListener("change", () => {
    $("recall-results").innerHTML = "";
    loadItems();
  });
});

loadHealth();
loadItems();
