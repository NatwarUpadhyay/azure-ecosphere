import { describe, expect, it, vi } from "vitest";
import { api, daysLeft, nextId, sleep } from "../api.js";

function reply({ ok = true, status = 200, statusText = "OK", body = "" } = {}) {
  return {
    ok,
    status,
    statusText,
    text: async () => (typeof body === "string" ? body : JSON.stringify(body)),
  };
}

describe("api client", () => {
  it("sends tenant and user headers on GET and parses JSON", async () => {
    const fetchMock = vi.fn().mockResolvedValue(reply({ body: { ok: true } }));
    vi.stubGlobal("fetch", fetchMock);
    const data = await api("/healthz", { tenant: "contoso", user: "u_482" });
    expect(data).toEqual({ ok: true });
    const [path, options] = fetchMock.mock.calls[0];
    expect(path).toBe("/healthz");
    expect(options.method).toBe("GET");
    expect(options.headers).toEqual({ "X-Ecosphere-Tenant": "contoso", "X-Ecosphere-User": "u_482" });
    expect(options.body).toBeUndefined();
  });

  it("sends a JSON body and content type on POST", async () => {
    const fetchMock = vi.fn().mockResolvedValue(reply({ body: { remembered: 1 } }));
    vi.stubGlobal("fetch", fetchMock);
    await api("/v1/memory/remember", { tenant: "t", user: "u", method: "POST", body: { content: "x" } });
    const [, options] = fetchMock.mock.calls[0];
    expect(options.method).toBe("POST");
    expect(options.headers["Content-Type"]).toBe("application/json");
    expect(JSON.parse(options.body)).toEqual({ content: "x" });
  });

  it("returns null for an empty success body", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(reply({ body: "" })));
    await expect(api("/empty", { tenant: "t", user: "u" })).resolves.toBeNull();
  });

  it("throws the detail message from a JSON error", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(reply({ ok: false, status: 422, body: { detail: "content looks sensitive" } })));
    await expect(api("/v1/memory/remember", { tenant: "t", user: "u", method: "POST", body: {} })).rejects.toThrow("content looks sensitive");
  });

  it("stringifies a non-string detail and falls back to statusText", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(reply({ ok: false, status: 400, body: { detail: [{ msg: "bad" }] } })));
    await expect(api("/x", { tenant: "t", user: "u" })).rejects.toThrow('{"msg":"bad"}');
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(reply({ ok: false, status: 500, statusText: "Server Error", body: "not-json" })));
    await expect(api("/x", { tenant: "t", user: "u" })).rejects.toThrow("Server Error");
  });

  it("provides sleep, unique ids, and day labels", async () => {
    await expect(sleep(1)).resolves.toBeUndefined();
    expect(nextId()).not.toBe(nextId());
    expect(daysLeft(null)).toBe("no expiry");
    expect(daysLeft(new Date(Date.now() - 1000).toISOString())).toBe("expired");
    expect(daysLeft(new Date(Date.now() + 2 * 86400000).toISOString())).toMatch(/^\d+d left$/);
  });
});
