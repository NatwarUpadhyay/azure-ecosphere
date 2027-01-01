import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../App.jsx";
import { TEAM_ROSTER, makeArchReview, makeArchRoster, makeCritic, makeCritiqueResult, makeFeature, mockFetch } from "./fixtures.js";

function appRoutes() {
  return [
    ["GET", "/healthz", { version: "1.8.0", store: "memory", answer_mode: "deterministic" }],
    ["GET", "/v1/memory/items", []],
    ["GET", "/v1/memory/audit?limit=40", []],
    ["GET", "/v1/agents/team", { team: TEAM_ROSTER, max_hops: 5 }],
    ["GET", "/v1/agents/runs?limit=5", { runs: [] }],
    ["GET", "/v1/vc/swarm", { roster: Array.from({ length: 50 }, (_, i) => makeCritic(i + 1)), critics: 50, features: 50 }],
    ["GET", "/v1/vc/features", { total: 50, features: Array.from({ length: 50 }, (_, i) => makeFeature(i + 1)) }],
    ["POST", "/v1/vc/critique", makeCritiqueResult()],
    ["GET", "/v1/arch/swarm", makeArchRoster()],
    ["POST", "/v1/arch/review", makeArchReview()],
    ["GET", "/v1/webhooks", { webhooks: [], events: ["agents.run"] }],
    ["GET", "/v1/agents/identities", { tenant_id: "contoso", blueprint_id: "bp-1", mode: "local-signed", agents: [{ agent: "memory", name: "Memory agent" }] }],
    ["GET", "/.well-known/agent-card.json", { name: "Ecosphere", version: "2.0.0", url: "http://127.0.0.1:8000/a2a", capabilities: { streaming: true }, skills: [] }],
    ["GET", "/v1/observability/genai?limit=5", { mode: "local", endpoint_configured: false, trace_count: 0, span_count: 0 }],
    ["GET", "/v1/memory/audit/verify", { valid: true, events: 0, head: null }],
    [
      "POST",
      "/v1/evals/run",
      {
        gate: "pass",
        passed: 6,
        total: 6,
        accuracy: 1,
        accuracy_min: 0.9,
        stale_violations: 0,
        stale_violations_max: 0,
        results: [{ id: "recall_currency", competency: "recall", passed: true, problems: [] }],
      },
    ],
  ];
}

describe("App", () => {
  it("renders ten tabs and switches between demo, team, VC swarm, architecture, and agent ops", async () => {
    const user = userEvent.setup();
    mockFetch(appRoutes());
    render(<App />);

    expect(screen.getByRole("heading", { level: 1, name: /Memory for Azure AI agents\./ })).toBeInTheDocument();
    await screen.findByText(/api ok · v1\.8\.0 · memory store · deterministic answers/);
    const tabs = Array.from(document.querySelectorAll('.demo .tabs [role="tab"]'));
    expect(tabs.map((tab) => tab.textContent)).toEqual(["Agent demo", "Agent team", "Memory & audit", "Cloud planner", "Context", "Eval gate", "VC swarm", "Architecture", "Agent ops", "Learn & labs"]);

    await user.click(screen.getByRole("tab", { name: "VC swarm" }));
    await waitFor(() => expect(document.querySelectorAll(".vc-feature")).toHaveLength(50));
    await user.click(screen.getByRole("button", { name: /Run 50 critics/i }));
    await screen.findByText("Swarm verdict");

    await user.click(screen.getByRole("tab", { name: "Agent team" }));
    await waitFor(() => expect(document.querySelectorAll(".team-agent").length).toBe(6));
    expect(screen.getByText(/Six agents, one bounded chain/i)).toBeInTheDocument();

    // Tabs stay mounted: switching back keeps the VC swarm result with no refetch.
    await user.click(screen.getByRole("tab", { name: "VC swarm" }));
    expect(screen.getByText("Swarm verdict")).toBeInTheDocument();
    expect(document.querySelectorAll(".vc-feature")).toHaveLength(50);

    await user.click(screen.getByRole("tab", { name: "Architecture" }));
    await waitFor(() => expect(document.querySelectorAll(".arch-agent")).toHaveLength(60));
    await user.click(screen.getByRole("button", { name: /Run 60 architects/i }));
    await screen.findByText(/60 architecture agents \(21 high severity\)/);

    await user.click(screen.getByRole("tab", { name: "Agent ops" }));
    await waitFor(() => expect(document.querySelector(".ops-grid")).toBeTruthy());
    expect(screen.getByRole("button", { name: "Stream trace" })).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /Run twice with key/ })).toHaveLength(1);

    await user.click(screen.getByRole("tab", { name: "Agent demo" }));
    expect(screen.getByRole("tab", { name: "Agent demo" })).toHaveAttribute("aria-selected", "true");
    expect(document.querySelectorAll(".arch-agent")).toHaveLength(60);
  });

  it("runs the eval gate and visits memory and audit from the tabs", async () => {
    const user = userEvent.setup();
    mockFetch(appRoutes());
    render(<App />);
    await screen.findByText(/api ok · v1\.8\.0/);

    await user.click(screen.getByRole("tab", { name: "Eval gate" }));
    await user.click(screen.getByRole("button", { name: /Run evals/i }));
    expect(await screen.findByText("PASS")).toBeInTheDocument();
    expect(screen.getByText(/6 \/ 6/)).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Memory & audit" }));
    await screen.findByText(/Add memory directly/i);
    await screen.findByText(/audit chain valid/i);
    expect(screen.getByText(/No memory yet/i)).toBeInTheDocument();
  });

  it("keeps panels hidden when not selected and shows an unreachable API health state", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new Error("offline");
      })
    );
    render(<App />);
    await screen.findByText("api unreachable");
    expect(screen.getByRole("tab", { name: "Agent demo" })).toHaveAttribute("aria-selected", "true");
    expect(document.querySelector(".vc-feature")).toBeNull();
  });
});
