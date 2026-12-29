import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import TeamPanel from "../components/TeamPanel.jsx";
import { TEAM_ROSTER, makeTeamRun, mockFetch } from "./fixtures.js";

function routes(overrides = {}) {
  return [
    ["GET", "/v1/agents/team", { team: TEAM_ROSTER, max_hops: 5 }],
    ["GET", "/v1/agents/runs?limit=5", { runs: [{ run_id: "run_seed", status: "complete", route: "memory", hops: 4, agents_saved: 4 }] }],
    [
      "POST",
      "/v1/agents/run",
      overrides.run ||
        ((_url, options) => makeTeamRun({ helper_depth: JSON.parse(options.body).helper_depth })),
    ],
    [
      "POST",
      "/v1/agents/tools/check",
      (_url, options) => {
        const body = JSON.parse(options.body);
        const allowed = body.agent === "context" && body.tool === "preview_context";
        return { allowed, agent: body.agent, tool: body.tool, credential: "memory:read-only", detail: allowed ? "Allowed by policy." : "Denied by tool allow-list." };
      },
    ],
    ["POST", "/v1/agents/runs/run_seed/resume", () => makeTeamRun({ run_id: "run_seed", resumed: true })],
  ];
}

describe("TeamPanel", () => {
  it("loads the roster, runs the team, shows the answer and saved run", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    const fetchMock = mockFetch(routes());
    render(<TeamPanel tenant="contoso" user="u_482" showToast={toast} onOpenTab={vi.fn()} />);
    await waitFor(() => expect(document.querySelectorAll(".team-agent").length).toBe(6));
    expect(screen.getByText(/Six agents, one bounded chain/i)).toBeInTheDocument();
    await screen.findByText("run_seed");
    expect(screen.getByRole("button", { name: /Load run/i })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Run team/i }));
    await screen.findByText(/Team answer for contoso\/u_482/);
    const runCall = fetchMock.mock.calls.find(([url]) => url === "/v1/agents/run");
    expect(JSON.parse(runCall[1].body)).toEqual({ message: "We need a chat assistant for 800 users in the EU with private networking", helper_depth: 0 });
    expect(toast).toHaveBeenCalledWith("Team finished: route memory · 4 handoff(s)", "ok");
    expect(screen.getByText(/chain valid/i)).toBeInTheDocument();
  });

  it("sends helper_depth 1 when the helper checkbox is on", async () => {
    const user = userEvent.setup();
    const fetchMock = mockFetch(routes());
    render(<TeamPanel tenant="contoso" user="u_482" showToast={vi.fn()} onOpenTab={vi.fn()} />);
    await waitFor(() => expect(document.querySelectorAll(".team-agent").length).toBe(6));
    await user.click(screen.getByLabelText(/One helper/i));
    await user.click(screen.getByRole("button", { name: /Run team/i }));
    await screen.findByText(/Team answer for contoso\/u_482/);
    const runCall = fetchMock.mock.calls.find(([url]) => url === "/v1/agents/run");
    expect(JSON.parse(runCall[1].body).helper_depth).toBe(1);
  });

  it("checks allowed and denied tool calls", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch(routes());
    render(<TeamPanel tenant="contoso" user="u_482" showToast={toast} onOpenTab={vi.fn()} />);
    await waitFor(() => expect(document.querySelectorAll(".team-agent").length).toBe(6));

    await user.click(screen.getByRole("button", { name: /Test allowed call/i }));
    await screen.findByText(/Allowed by policy\./);
    expect(toast).toHaveBeenCalledWith("Tool allowed", "ok");
    expect(screen.getAllByText("allowed").length).toBeGreaterThan(0);

    await user.click(screen.getByRole("button", { name: /Test denied call/i }));
    await screen.findByText(/Denied by tool allow-list\./);
    expect(toast).toHaveBeenCalledWith("Tool denied and audited", "error");
    expect(screen.getAllByText("denied").length).toBeGreaterThan(0);
  });

  it("loads a saved checkpoint run and shows the resumed pill", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch(routes());
    render(<TeamPanel tenant="contoso" user="u_482" showToast={toast} onOpenTab={vi.fn()} />);
    await screen.findByText("run_seed");
    await user.click(screen.getByRole("button", { name: /Load run/i }));
    await screen.findByText(/Team answer for contoso\/u_482/);
    expect(toast).toHaveBeenCalledWith("Loaded run_seed from its checkpoint", "ok");
    expect(screen.getByText("resumed")).toBeInTheDocument();
  });

  it("shows an alert when the team run fails", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch([
      ["GET", "/v1/agents/team", { team: TEAM_ROSTER, max_hops: 5 }],
      ["GET", "/v1/agents/runs?limit=5", { runs: [] }],
      ["POST", "/v1/agents/run", new Error("offline")],
    ]);
    render(<TeamPanel tenant="contoso" user="u_482" showToast={toast} onOpenTab={vi.fn()} />);
    await waitFor(() => expect(document.querySelectorAll(".team-agent").length).toBe(6));
    await user.click(screen.getByRole("button", { name: /Run team/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("offline");
    expect(document.querySelector(".team-panel").textContent).toContain("offline");
    expect(toast).not.toHaveBeenCalledWith("offline", "error");
  });
});
