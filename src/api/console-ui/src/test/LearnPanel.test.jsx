import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import LearnPanel from "../components/LearnPanel.jsx";
import { mockFetch } from "./fixtures.js";

const CATALOG = {
  version: "test",
  exam: {
    "az-304": { title: "AZ-304", status: "retired on 2022-03-31", replacement: "AZ-305" },
    "az-305": { title: "AZ-305", status: "live; no retirement date announced" },
  },
  tracks: ["AZ-104 is required; AZ-204 is not required."],
  labs: [
    {
      id: "L01",
      type: "hands-on",
      title: "Remember, then recall",
      exam: "AZ-305",
      domain: "Design data storage solutions",
      minutes: 8,
      summary: "Store one profile fact and recall it in a new session.",
      scenario: "A user says: I prefer EUR currency.",
      steps: [{ step: 1, action: "Send a memory turn.", expected: "Remember shows key currency." }],
      doc: "docs/memory-design.md",
    },
    {
      id: "L06",
      type: "drill",
      title: "Pick storage for a zone failure",
      exam: "AZ-305",
      domain: "Design business continuity solutions",
      minutes: 5,
      summary: "Choose the redundancy that survives a zone failure.",
      scenario: "One region, zone failure requirement.",
      steps: [{ step: 1, action: "Pick one option.", expected: "The check explains why." }],
      options: [
        { id: "lrs", label: "Standard_LRS: one datacenter" },
        { id: "zrs", label: "Standard_ZRS: across zones" },
      ],
      doc: "docs/cloud-planner.md",
    },
  ],
  scenarios: [
    { id: "startup-pilot", title: "Startup pilot", summary: "A public pilot.", setup: {} },
    { id: "over-provisioned", title: "Over-provisioned pilot", summary: "A small pilot with extra cost.", setup: {} },
  ],
  rules: [],
  cost_assumptions: {},
  caveat: "Educational simulation. Cost is modeled, not a quote.",
};

const LAB_PASS = {
  lab_id: "L06",
  title: "Pick storage for a zone failure",
  type: "drill",
  passed: true,
  score: 100,
  checks: [{ item: "Choose the best design option", ok: true, hint: "ZRS spreads copies." }],
  feedback: "ZRS spreads copies across availability zones in one region.",
  explanation: "ZRS spreads copies across availability zones in one region.",
  expected: "zrs",
  doc: "docs/cloud-planner.md",
};

const SIM = {
  id: "sim_test",
  scenario: { id: "startup-pilot", title: "Startup pilot", summary: "A public pilot." },
  findings: [
    {
      id: "S01",
      severity: "high",
      area: "Network",
      title: "Public data access is on",
      why: "Anyone can reach the data plane.",
      fix: "Set allowPublicDataAccess = false.",
      exam_domain: "Design infrastructure solutions",
      doc: "docs/network.md",
    },
  ],
  alternatives: [
    {
      id: "S01",
      title: "Public data access is on",
      changes: [{ field: "public_data_access", from: true, to: false }],
      modeled_monthly_delta_usd: 28,
    },
  ],
  cost: {
    current_modeled_monthly: 145,
    recommended_modeled_monthly: 218,
    modeled_net_saving_usd: -73,
    basis: "illustrative model, not a quote",
  },
  sales: {
    headline: "1 finding(s), 1 high severity. Recommended setup: modeled added cost $73.00/month.",
    talking_points: ["high - Public data access is on: Set allowPublicDataAccess = false."],
    disclaimer: "Modeled from local assumptions. Not a quote.",
  },
  caveat: "Educational simulation. Cost is modeled, not a quote.",
};

describe("LearnPanel", () => {
  it("loads labs and scenarios, switches to a drill, submits an answer, and shows the result", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    const fetchMock = mockFetch([
      ["GET", "/v1/learn", CATALOG],
      ["POST", "/v1/learn/labs/L06/run", LAB_PASS],
    ]);
    render(<LearnPanel tenant="contoso" user="u_482" showToast={toast} />);

    await screen.findByRole("heading", { name: "L01 · Remember, then recall" });
    expect(screen.getByText("2 labs")).toBeInTheDocument();
    expect(screen.getByText("2 scenarios")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "L06 Pick storage for a zone failure" }));
    await screen.findByRole("heading", { name: "L06 · Pick storage for a zone failure" });
    await user.click(screen.getByRole("button", { name: "zrs. Standard_ZRS: across zones" }));
    await user.click(screen.getByRole("button", { name: "Submit answer" }));

    expect(await screen.findByText(/Passed/)).toBeInTheDocument();
    expect(screen.getByText(/ZRS spreads copies across availability zones/)).toBeInTheDocument();
    const call = fetchMock.mock.calls.find(([url]) => url === "/v1/learn/labs/L06/run");
    expect(JSON.parse(call[1].body)).toEqual({ answer: "zrs" });
    expect(toast).toHaveBeenCalledWith("L06 passed", "ok");
  });

  it("runs the setup simulator and shows findings, alternatives, cost, and the sales summary", async () => {
    const user = userEvent.setup();
    const fetchMock = mockFetch([
      ["GET", "/v1/learn", CATALOG],
      ["POST", "/v1/learn/simulate", SIM],
    ]);
    const { container } = render(<LearnPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await screen.findByRole("heading", { name: "L01 · Remember, then recall" });

    await user.click(screen.getByRole("button", { name: "Over-provisioned pilot" }));
    await user.click(screen.getByRole("button", { name: "Review setup" }));
    await screen.findByText("Sales summary");
    expect(screen.getByText(/1 finding\(s\), 1 high severity/)).toBeInTheDocument();
    expect(container.querySelectorAll(".learn-finding")).toHaveLength(1);
    expect(screen.getByText("Public data access is on")).toBeInTheDocument();
    expect(screen.getByText(/modeled added cost \$73\/mo/)).toBeInTheDocument();
    expect(screen.getByText(/public_data_access true → false/)).toBeInTheDocument();
    const call = fetchMock.mock.calls.find(([url]) => url === "/v1/learn/simulate");
    expect(JSON.parse(call[1].body)).toEqual({ scenario: "over-provisioned" });
  });

  it("shows an error when a lab check fails and keeps the catalog usable", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch([
      ["GET", "/v1/learn", CATALOG],
      ["POST", "/v1/learn/labs/L01/run", new Error("lab check failed")],
    ]);
    render(<LearnPanel tenant="contoso" user="u_482" showToast={toast} />);
    await screen.findByRole("heading", { name: "L01 · Remember, then recall" });
    await user.click(screen.getByRole("button", { name: "Check lab" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("lab check failed");
    expect(toast).toHaveBeenCalledWith("lab check failed", "error");
  });

  it("falls back to honest pill counts when the catalog request fails", async () => {
    mockFetch([]);
    render(<LearnPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await waitFor(() => expect(screen.getByText("10 labs")).toBeInTheDocument());
    expect(screen.getByText("4 scenarios")).toBeInTheDocument();
  });
});
