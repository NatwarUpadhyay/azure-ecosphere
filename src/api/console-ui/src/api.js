// Small fetch wrapper. Identity always travels in the two Ecosphere headers,
// the same way the gateway injects them in Azure.

export async function api(path, { method = "GET", body, tenant, user } = {}) {
  const headers = {
    "X-Ecosphere-Tenant": tenant,
    "X-Ecosphere-User": user,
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
  return data;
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
