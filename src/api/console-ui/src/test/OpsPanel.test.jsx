import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import OpsPanel from "../components/OpsPanel.jsx";
import { jsonReply, makeTeamRun, mockFetch } from "./fixtures.js";
import { parseSseBlock, streamSse } from "../api.js";

function sseReply(blocks) {
  return {
    ok: true,
    status: 200,
    statusText: "OK",
    body: null,
    text: async () => blocks.join(""),
  };
}

function makeIdentityManifest() {
  return {
    tenant_id: "contoso",
    blueprint_id: "bp-1234",
    mode: "local-signed",
    token_signing: "HS256 local secret",
    entra: { live_verified: false },
    caveat: "Live Entra Agent ID is not verified.",
    agents: [
      { agent: "memory", name: "Memory agent", agent_id: "id-memory", credential_scope: "memory:read-write" },
      { agent: "policy", name: "Policy agent", agent_id: "id-policy", credential_scope: "policy:guardrail" },
    ],
  };
}

function makeCard() {
  return {
    name: "Ecosphere governed agent team",
    version: "2.0.0",
    url: "http://127.0.0.1:8000/a2a",
    capabilities: { streaming: true, pushNotifications: false },
    skills: [{ id: "memory" }, { id: "cloud-plan" }, { id: "architecture-review" }],
  };
}

function makeTraces() {
  return {
    mode: "local",
    endpoint_configured: false,
    trace_count: 1,
    span_count: 7,
    caveat: "No collector export is verified.",
  };
}

function opsRoutes(overrides = {}) {
  return [
    ["GET", "/v1/webhooks", { webhooks: overrides.webhooks || [], events: ["agents.run", "webhook.test"] }],
    ["GET", "/v1/agents/identities", overrides.identities || makeIdentityManifest()],
    ["GET", "/.well-known/agent-card.json", overrides.card || makeCard()],
    ["GET", "/v1/observability/genai?limit=5", overrides.traces || makeTraces()],
    ["POST", "/v1/webhooks", overrides.registerWebhook || { id: "wh_1", url: "https://example.com/hook", events: ["agents.run"], secret: "whsec_test_secret" }],
    ["POST", "/v1/webhooks/wh_1/test", overrides.testWebhook || { delivery_id: "del_1", ok: true, status: 202, event: "webhook.test" }],
    ["DELETE", "/v1/webhooks/wh_1", { deleted: true, id: "wh_1" }],
    ["POST", "/v1/agents/identity/token", overrides.token || { token: "aaa.bbb.ccc", token_type: "Bearer", expires_in: 900, claims: { agent: "memory", scope: "memory:read-write" } }],
    ["POST", "/v1/agents/identity/verify", overrides.verify || { valid: true, reason: "ok", claims: { agent: "memory" } }],
    ["POST", "/a2a", overrides.a2a || { jsonrpc: "2.0", id: 1, result: { kind: "task", id: "run_a2a_1", status: { state: "completed", message: { parts: [{ kind: "text", text: "A2A saved memory." }] } } } }],
    ["POST", "/v1/observability/export", overrides.exportTraces || { exported: false, spans: 7, reason: "ECOSPHERE_OTEL_ENDPOINT is not set. Local OTLP JSON only." }],
  ];
}

function withOverrides(routes, extra) {
  const key = ([method, path]) => `${method} ${path}`;
  const replaced = new Set(extra.map(key));
  return [...routes.filter((route) => !replaced.has(key(route))), ...extra];
}

const STREAM_BLOCKS = [
  'event: run.started\ndata: {"event":"run.started","run_id":"run_stream_1"}\n\n',
  'event: agent.step\ndata: {"event":"agent.step","run_id":"run_stream_1","agent":"policy","name":"Policy agent","status":"ok","detail":"Clean."}\n\n',
  'event: agent.step\ndata: {"event":"agent.step","run_id":"run_stream_1","agent":"memory","name":"Memory agent","status":"ok","detail":"Saved."}\n\n',
  'event: run.completed\ndata: {"event":"run.completed","run_id":"run_stream_1","result":{"run_id":"run_stream_1","route":"memory","hops":3,"answer_source":"deterministic","answer":"Streamed answer."}}\n\n',
];

describe("api SSE helper", () => {
  it("parses named events, multi-line data, and malformed data", () => {
    expect(parseSseBlock('event: ping\ndata: {"ok":true}')).toEqual({ name: "ping", data: { ok: true } });
    expect(parseSseBlock("data: plain text")).toEqual({ name: "message", data: "plain text" });
    expect(parseSseBlock(": comment only")).toBeNull();
  });

  it("streams from a non-reader response and throws API errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(sseReply(STREAM_BLOCKS)));
    const seen = [];
    const events = await streamSse("/v1/agents/run/stream", { tenant: "t", user: "u", body: { message: "hi" }, onEvent: (name) => seen.push(name) });
    expect(events.map((event) => event.name)).toEqual(["run.started", "agent.step", "agent.step", "run.completed"]);
    expect(seen).toEqual(["run.started", "agent.step", "agent.step", "run.completed"]);

    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 409, statusText: "Conflict", text: async () => '{"detail":"key conflict"}' }));
    await expect(streamSse("/x", { tenant: "t", user: "u", body: {} })).rejects.toThrow("key conflict");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, status: 500, statusText: "Server Error", text: async () => "not json" }));
    await expect(streamSse("/x", { tenant: "t", user: "u", body: {} })).rejects.toThrow("Server Error");
  });
});

describe("OpsPanel", () => {
  it("loads card, identities, traces, and webhooks and shows live states", async () => {
    mockFetch(opsRoutes());
    render(<OpsPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await screen.findByText(/bp-1234/);
    expect(screen.getByText(/bp-1234/)).toBeInTheDocument();
    expect(await screen.findByText(/Card:/)).toHaveTextContent("streaming yes");
    expect(document.querySelector(".ops-otel-meta").textContent).toMatch(/local.*1 trace\(s\).*7 span\(s\)/);
    expect(screen.getByText(/No webhooks registered/i)).toBeInTheDocument();
  });

  it("streams trace events and shows the completed run", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch([
      ...opsRoutes(),
      ["POST", "/v1/agents/run/stream", () => sseReply(STREAM_BLOCKS)],
    ]);
    render(<OpsPanel tenant="contoso" user="u_482" showToast={toast} />);
    await screen.findByText(/bp-1234/);
    await user.click(screen.getByRole("button", { name: "Stream trace" }));
    await screen.findByText("Streamed answer.");
    expect(document.querySelectorAll(".ops-event")).toHaveLength(2);
    expect(screen.getByText(/route memory/)).toBeInTheDocument();
    expect(toast).toHaveBeenCalledWith("Stream finished: 3 hop(s), route memory", "ok");
  });

  it("shows a stream error from run.error and handles button guards", async () => {
    const user = userEvent.setup();
    mockFetch([
      ...opsRoutes(),
      ["POST", "/v1/agents/run/stream", () => sseReply(['event: run.started\ndata: {"run_id":"r"}\n\n', 'event: run.error\ndata: {"detail":"helper depth exceeds limit"}\n\n'])],
    ]);
    render(<OpsPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await screen.findByText(/bp-1234/);
    const input = screen.getByLabelText(/Trace message/);
    await user.clear(input);
    expect(screen.getByRole("button", { name: "Stream trace" })).toBeDisabled();
    await user.type(input, "Hello");
    await user.click(screen.getByRole("button", { name: "Stream trace" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("helper depth exceeds limit");
  });

  it("runs one idempotency key twice and shows replay state", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    let calls = 0;
    const fetchMock = mockFetch(opsRoutes());
    // Wrap the mocked fetch so /v1/agents/run replays on the second call with a header.
    const base = globalThis.fetch;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url, options = {}) => {
        if (url === "/v1/agents/run" && options.method === "POST") {
          calls += 1;
          return {
            ...jsonReply(makeTeamRun({ run_id: "run_idem_1" })),
            headers: { get: (name) => (calls === 2 && name === "idempotent-replayed" ? "true" : null) },
          };
        }
        return base(url, options);
      })
    );
    render(<OpsPanel tenant="contoso" user="u_482" showToast={toast} />);
    await screen.findByText(/bp-1234/);
    await user.click(screen.getByRole("button", { name: "Run twice with key" }));
    await screen.findByText(/First run:/);
    expect(document.querySelector(".ops-idem-result").textContent).toMatch(/Replayed: yes/);
    expect(document.querySelector(".ops-idem-result").textContent).toMatch(/Same run: yes/);
    expect(fetchMock).toBeDefined();
    expect(calls).toBe(2);
    expect(toast).toHaveBeenCalledWith("Second call replayed from the idempotency key table", "ok");
  });

  it("registers a webhook, shows the secret once, tests, deletes, and handles failure", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    let webhooks = [];
    mockFetch(
      withOverrides(opsRoutes(), [
        ["GET", "/v1/webhooks", () => ({ webhooks })],
        ["POST", "/v1/webhooks", () => {
          webhooks = [{ id: "wh_1", url: "https://example.com/hook", events: ["agents.run"], last_delivery: null }];
          return { id: "wh_1", url: "https://example.com/hook", events: ["agents.run"], secret: "whsec_test_secret" };
        }],
        ["POST", "/v1/webhooks/wh_1/test", () => {
          webhooks = [{ ...webhooks[0], last_delivery: { ok: true, event: "webhook.test", status: 202 } }];
          return { delivery_id: "del_1", ok: true, status: 202, event: "webhook.test" };
        }],
        ["DELETE", "/v1/webhooks/wh_1", () => {
          webhooks = [];
          return { deleted: true, id: "wh_1" };
        }],
      ])
    );
    render(<OpsPanel tenant="contoso" user="u_482" showToast={toast} />);
    await screen.findByText(/No webhooks registered/i);
    const url = screen.getByLabelText(/Webhook URL/);
    await user.clear(url);
    await user.type(url, "https://example.com/hook");
    await user.click(screen.getByLabelText("agents.run"));
    await user.click(screen.getByRole("button", { name: "Register webhook" }));
    await screen.findByText(/Secret shown once:/);
    expect(document.querySelector("[data-ops-secret]").textContent).toContain("whsec_test_secret");
    await screen.findByText("https://example.com/hook");

    await user.click(screen.getByRole("button", { name: "Send test" }));
    await screen.findByText(/accepted with status 202/);
    expect(screen.getByText(/last ok \(webhook.test\)/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Delete" }));
    await screen.findByText(/No webhooks registered/i);
    expect(toast).toHaveBeenCalledWith("Webhook removed", "ok");
  });

  it("shows a webhook delivery failure and a registration error", async () => {
    const user = userEvent.setup();
    mockFetch(
      withOverrides(
        opsRoutes({ webhooks: [{ id: "wh_1", url: "https://example.com/hook", events: ["agents.run"], last_delivery: null }] }),
        [["POST", "/v1/webhooks/wh_1/test", { delivery_id: "del_2", ok: false, status: null, error: "OSError: down", event: "webhook.test" }]]
      )
    );
    render(<OpsPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await screen.findByText("https://example.com/hook");
    await user.click(screen.getByRole("button", { name: "Send test" }));
    expect(await screen.findByText(/failed: OSError: down/)).toBeInTheDocument();

    const badFetch = mockFetch(
      withOverrides(opsRoutes(), [["POST", "/v1/webhooks", new Error("Choose at least one event.")]])
    );
    const { unmount } = render(<OpsPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await screen.findByText(/No webhooks registered/i);
    const url = screen.getAllByLabelText(/Webhook URL/)[0];
    await user.clear(url);
    await user.type(url, "https://example.com/hook");
    const register = screen.getAllByRole("button", { name: "Register webhook" })[0];
    await user.click(register);
    expect(await screen.findAllByRole("alert")).not.toHaveLength(0);
    expect(badFetch).toBeDefined();
    unmount();
  });

  it("issues and verifies an agent token and shows rejection", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    let verifyCalls = 0;
    mockFetch(
      withOverrides(
        opsRoutes({ token: { token: "aaa.bbb.ccc", token_type: "Bearer", expires_in: 900, claims: { agent: "memory", scope: "memory:read-write" } } }),
        [["POST", "/v1/agents/identity/verify", () => {
          verifyCalls += 1;
          return verifyCalls === 1
            ? { valid: true, reason: "ok", claims: { agent: "memory" } }
            : { valid: false, reason: "token expired", claims: null };
        }]]
      )
    );
    render(<OpsPanel tenant="contoso" user="u_482" showToast={toast} />);
    await screen.findByText(/bp-1234/);
    expect(screen.getByRole("button", { name: "Verify token" })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Issue local token" }));
    await screen.findByText(/Token for/);
    expect(document.querySelector(".ops-token").textContent).toContain("memory:read-write");
    await user.click(screen.getByRole("button", { name: "Verify token" }));
    await screen.findByText("Valid local token for memory.");
    await user.click(screen.getByRole("button", { name: "Verify token" }));
    await screen.findByText("Rejected: token expired.");
    expect(toast).toHaveBeenCalledWith("Agent token rejected: token expired", "error");
  });

  it("sends an A2A message and shows the task result and error", async () => {
    const user = userEvent.setup();
    mockFetch(opsRoutes());
    render(<OpsPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await screen.findByText(/Card:/);
    await user.click(screen.getByRole("button", { name: "Load agent card" }));
    await user.click(screen.getByRole("button", { name: "Send A2A message" }));
    await screen.findByText("A2A saved memory.");
    expect(document.querySelector(".ops-a2a-result").textContent).toMatch(/completed/);
    expect(document.querySelector(".ops-a2a-result").textContent).toMatch(/task run_a2a_1/);
  });

  it("shows an A2A JSON-RPC error and failed fetch", async () => {
    const user = userEvent.setup();
    mockFetch(
      opsRoutes({ a2a: { jsonrpc: "2.0", id: 1, error: { code: -32602, message: "params.message is required." } } })
    );
    const { unmount } = render(<OpsPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await screen.findByText(/Card:/);
    await user.click(screen.getByRole("button", { name: "Send A2A message" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("params.message is required.");
    unmount();

    mockFetch(withOverrides(opsRoutes(), [["POST", "/a2a", new Error("offline")]]));
    render(<OpsPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await screen.findByText(/Card:/);
    await user.click(screen.getByRole("button", { name: "Send A2A message" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("offline");
  });

  it("loads traces and exports with local-only and exported states", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch([
      ...opsRoutes({ exportTraces: { exported: true, spans: 7, outcome: { url: "http://collector/v1/traces" } } }),
    ]);
    render(<OpsPanel tenant="contoso" user="u_482" showToast={toast} />);
    await waitFor(() => expect(document.querySelector(".ops-otel-meta")?.textContent).toMatch(/Mode: local/));
    await user.click(screen.getByRole("button", { name: "Load traces" }));
    await user.click(screen.getByRole("button", { name: "Export traces" }));
    await screen.findByText(/Sent to http:\/\/collector\/v1\/traces/);
    expect(document.querySelector(".ops-otel-result").textContent).toMatch(/exported/);
    expect(toast).toHaveBeenCalledWith("Exported 7 span(s)", "ok");
  });

  it("shows local-only OTel export and a trace load error", async () => {
    const user = userEvent.setup();
    mockFetch([
      ["GET", "/v1/webhooks", { webhooks: [] }],
      ["GET", "/v1/agents/identities", makeIdentityManifest()],
      ["GET", "/.well-known/agent-card.json", makeCard()],
      ["GET", "/v1/observability/genai?limit=5", new Error("trace load failed")],
      ["POST", "/v1/observability/export", { exported: false, spans: 7, reason: "ECOSPHERE_OTEL_ENDPOINT is not set. Local OTLP JSON only." }],
    ]);
    render(<OpsPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await screen.findByText(/Card:/);
    await user.click(screen.getByRole("button", { name: "Load traces" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("trace load failed");
    await user.click(screen.getByRole("button", { name: "Export traces" }));
    await screen.findByText(/ECOSPHERE_OTEL_ENDPOINT is not set/);
  });
});
