// Small fetch wrapper. Identity always travels in the two Ecosphere headers,
// the same way the gateway injects them in Azure.

async function request(path, { method = "GET", body, tenant, user, headers: extraHeaders = {} } = {}) {
  const headers = {
    "X-Ecosphere-Tenant": tenant,
    "X-Ecosphere-User": user,
    ...extraHeaders,
  };
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const response = await fetch(path, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    // Not JSON: keep null and use the status text.
  }
  if (!response.ok) {
    let detail = data && data.detail ? data.detail : response.statusText;
    if (typeof detail !== "string") detail = JSON.stringify(detail);
    throw new Error(detail);
  }
  return { data, response };
}

export async function api(path, options = {}) {
  return (await request(path, options)).data;
}

// Same call, plus the Idempotent-Replayed flag when the API replays a stored response.
export async function apiWithMeta(path, options = {}) {
  const { data, response } = await request(path, options);
  const replayed = Boolean(response.headers && response.headers.get && response.headers.get("idempotent-replayed") === "true");
  return { data, replayed, status: response.status };
}

export function parseSseBlock(block) {
  let name = "message";
  const lines = [];
  for (const line of block.split(/\r?\n/)) {
    if (line.startsWith("event:")) name = line.slice(6).trim();
    else if (line.startsWith("data:")) lines.push(line.slice(5).trimStart());
  }
  if (lines.length === 0) return null;
  const raw = lines.join("\n");
  try {
    return { name, data: JSON.parse(raw) };
  } catch {
    return { name, data: raw };
  }
}

// POST a JSON body and read an SSE response. Returns [{ name, data }] and calls onEvent per event.
export async function streamSse(path, { tenant, user, body, onEvent } = {}) {
  const response = await fetch(path, {
    method: "POST",
    headers: {
      "X-Ecosphere-Tenant": tenant,
      "X-Ecosphere-User": user,
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    body: JSON.stringify(body ?? {}),
  });
  if (!response.ok) {
    const text = await response.text();
    let detail = response.statusText;
    try {
      const parsed = text ? JSON.parse(text) : null;
      if (parsed && parsed.detail) detail = typeof parsed.detail === "string" ? parsed.detail : JSON.stringify(parsed.detail);
    } catch {
      // Keep the status text.
    }
    throw new Error(detail);
  }
  const events = [];
  const emit = (block) => {
    const parsed = parseSseBlock(block);
    if (!parsed) return;
    events.push(parsed);
    if (onEvent) onEvent(parsed.name, parsed.data);
  };
  if (!response.body || typeof response.body.getReader !== "function") {
    const text = await response.text();
    text.split(/\r?\n\r?\n/).forEach((block) => {
      if (block.trim()) emit(block);
    });
    return events;
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let boundary = buffer.indexOf("\n\n");
    while (boundary !== -1) {
      const block = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);
      if (block.trim()) emit(block);
      boundary = buffer.indexOf("\n\n");
    }
  }
  buffer += decoder.decode();
  if (buffer.trim()) emit(buffer);
  return events;
}

export function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

let counter = 0;
export function nextId() {
  counter += 1;
  return `${Date.now()}-${counter}`;
}

export function daysLeft(expiresAt) {
  if (!expiresAt) return "no expiry";
  const ms = new Date(expiresAt).getTime() - Date.now();
  if (ms <= 0) return "expired";
  return Math.ceil(ms / 86400000) + "d left";
}
