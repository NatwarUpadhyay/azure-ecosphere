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
      track: "AZ-305",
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
      track: "AZ-305",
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
    {
      id: "L11",
      type: "drill",
      track: "AZ-104",
      title: "Assign least-privilege access",
      exam: "AZ-104 (prerequisite)",
      domain: "Manage Azure identities and governance",
      minutes: 5,
      summary: "Pick the role and scope for one web app.",
      scenario: "A developer must restart one web app in one resource group.",
      steps: [{ step: 1, action: "Pick the role and scope.", expected: "The check explains least privilege." }],
      options: [
        { id: "owner", label: "Owner at the subscription scope" },
        { id: "contrib", label: "Website Contributor at the resource group scope" },
      ],
      doc: "docs/az-305-mapping.md",
    },
    {
      id: "L16",
      type: "case-study",
      track: "AZ-305",
      title: "Contoso payments: EU regulated service",
      exam: "AZ-305",
      domain: "Design infrastructure solutions",
      domains: [
        "Design identity, governance, and monitoring solutions",
        "Design data storage solutions",
        "Design business continuity solutions",
        "Design infrastructure solutions",
      ],
      minutes: 15,
      summary: "Read one case story and answer linked design questions.",
      scenario: "Contoso runs a payments portal for 2,000 staff in the EU.",
      steps: [
        {
          step: 1,
          action: "Read the case story and answer all questions.",
          expected: "Each question gets a check and a short reason.",
        },
      ],
      questions: [
        {
          id: "Q1",
          domain: "Design identity, governance, and monitoring solutions",
          prompt: "How should staff sign in and how should the API reach data services?",
          options: [
            { id: "managed", label: "API Management validates Entra tokens; managed identity with RBAC" },
            { id: "headers", label: "The API trusts X-User and X-Tenant headers" },
          ],
        },
        {
          id: "Q2",
          domain: "Design business continuity solutions",
          prompt: "Which region and storage choice fits EU residency and a zone failure?",
          options: [
            { id: "zrs_eu", label: "swedencentral with Standard_ZRS storage" },
            { id: "lrs_eu", label: "swedencentral with Standard_LRS storage" },
          ],
        },
      ],
      doc: "docs/learning-labs.md",
    },
  ],
  mock: {
    id: "mock-az305-01",
    title: "Tailwind Health timed mock",
    summary: "Six mixed AZ-305 questions across all four domains in 15 minutes.",
    scenario: "Tailwind Health is moving a patient portal to Azure.",
    minutes: 15,
    time_limit_seconds: 900,
    question_count: 6,
  },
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

const L11_PASS = {
  lab_id: "L11",
  title: "Assign least-privilege access",
  type: "drill",
  track: "AZ-104",
  passed: true,
  score: 100,
  checks: [{ item: "Choose the best design option", ok: true, hint: "Smallest role, smallest scope." }],
  feedback: "Smallest role, smallest scope.",
  explanation: "Smallest role, smallest scope.",
  expected: "contrib",
  doc: "docs/az-305-mapping.md",
};

const CASE_STUDY_PASS = {
  lab_id: "L16",
  title: "Contoso payments: EU regulated service",
  type: "case-study",
  track: "AZ-305",
  passed: true,
  score: 100,
  checks: [
    {
      question_id: "Q1",
      domain: "Design identity, governance, and monitoring solutions",
      item: "Q1 (Design identity, governance, and monitoring solutions): How should staff sign in?",
      ok: true,
      selected: "managed",
      expected: "managed",
      hint: "Managed identity removes secrets to rotate or leak.",
    },
    {
      question_id: "Q2",
      domain: "Design business continuity solutions",
      item: "Q2 (Design business continuity solutions): Which region and storage choice fits?",
      ok: true,
      selected: "zrs_eu",
      expected: "zrs_eu",
      hint: "swedencentral keeps the data in the EU, and ZRS survives a zone failure.",
    },
  ],
  feedback: "Case study score: 2 of 2 correct (100%). All checks passed.",
  explanation: "Case study score: 2 of 2 correct (100%). All checks passed.",
  expected: { Q1: "managed", Q2: "zrs_eu" },
  doc: "docs/learning-labs.md",
};

const MOCK_START = {
  mock_id: "mock_test",
  id: "mock-az305-01",
  title: "Tailwind Health timed mock",
  summary: "Six mixed AZ-305 questions across all four domains in 15 minutes.",
  scenario: "Tailwind Health is moving a patient portal to Azure.",
  minutes: 15,
  time_limit_seconds: 900,
  started_at: "2027-01-01T00:00:00+00:00",
  expires_at: "2027-01-01T00:15:00+00:00",
  question_count: 2,
  questions: [
    {
      id: "Q1",
      domain: "Design identity, governance, and monitoring solutions",
      prompt: "Clinicians must see only their department records. What do you design?",
      options: [
        { id: "rbac_ca", label: "Entra ID groups, MFA, and scoped RBAC" },
        { id: "shared", label: "One shared admin account" },
      ],
    },
    {
      id: "Q2",
      domain: "Design data storage solutions",
      prompt: "Telemetry is read often for 30 days and rarely after, but stays online. Which rule fits?",
      options: [
        { id: "hotcool", label: "Hot for 30 days, then Cool" },
        { id: "delete", label: "Delete after 30 days" },
      ],
    },
  ],
  caveat:
    "Timed mock runs locally. This is practice, not an official Microsoft exam score. Sessions live in memory and reset when the API restarts.",
};

const MOCK_RESULT = {
  mock_id: "mock_test",
  id: "mock-az305-01",
  title: "Tailwind Health timed mock",
  score: 50,
  correct: 1,
  total: 2,
  answered: 2,
  checks: [
    {
      question_id: "Q1",
      domain: "Design identity, governance, and monitoring solutions",
      item: "Q1 (Design identity, governance, and monitoring solutions): Clinicians must see only their department records. What do you design?",
      ok: true,
      selected: "rbac_ca",
      expected: "rbac_ca",
      hint: "Scoped RBAC and MFA limit access.",
    },
    {
      question_id: "Q2",
      domain: "Design data storage solutions",
      item: "Q2 (Design data storage solutions): Telemetry is read often for 30 days and rarely after, but stays online. Which rule fits?",
      ok: false,
      selected: "delete",
      expected: "hotcool",
      hint: "Cool keeps the data online and lowers cost.",
    },
  ],
  feedback: "1 of 2 correct (50%). Time used: 5s of 900s.",
  elapsed_seconds: 5,
  time_limit_seconds: 900,
  timed_out: false,
  started_at: "2027-01-01T00:00:00+00:00",
  expires_at: "2027-01-01T00:15:00+00:00",
  submitted_at: "2027-01-01T00:00:05+00:00",
  caveat:
    "Timed mock runs locally. This is practice, not an official Microsoft exam score or pass result. Sessions reset when the API restarts.",
};

const PROGRESS = {
  labs_total: 15,
  labs_attempted: 1,
  labs_passed: 0,
  pass_rate_pct: 0,
  tracks: [
    { track: "AZ-104", labs_total: 5, labs_attempted: 1, labs_passed: 0 },
    { track: "AZ-305", labs_total: 10, labs_attempted: 0, labs_passed: 0 },
  ],
  areas: [],
  weak_areas: [
    {
      track: "AZ-104",
      domain: "Manage Azure identities and governance",
      labs_total: 1,
      labs_attempted: 1,
      labs_passed: 0,
      attempts: 1,
      last_passed: false,
      retry_lab: "L11",
      status: "weak",
    },
  ],
  untried_labs: ["L01", "L06"],
  next_lab: "L11",
  summary: "0 of 15 labs passed.",
  caveat: "Progress comes from local audit events.",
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
    expect(screen.getByText("4 labs")).toBeInTheDocument();
    expect(screen.getByText("1 timed mock")).toBeInTheDocument();
    expect(screen.getByText("2 scenarios")).toBeInTheDocument();
    expect(screen.getAllByText("AZ-305").length).toBeGreaterThan(0);
    expect(screen.getByText("AZ-104 prerequisite")).toBeInTheDocument();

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

  it("shows the weak-area tracker from progress and jumps to the retry lab", async () => {
    const user = userEvent.setup();
    const fetchMock = mockFetch([
      ["GET", "/v1/learn", CATALOG],
      ["GET", "/v1/learn/progress", PROGRESS],
      ["POST", "/v1/learn/labs/L11/run", L11_PASS],
    ]);
    render(<LearnPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);

    await screen.findByText("Weak-area tracker");
    expect(screen.getByRole("heading", { name: "0 of 15 labs passed" })).toBeInTheDocument();
    expect(screen.getByText("1 weak area(s)")).toBeInTheDocument();
    expect(screen.getByText("Manage Azure identities and governance")).toBeInTheDocument();
    expect(screen.getByText("L11", { selector: "strong" })).toBeInTheDocument();
    expect(screen.getByText(/Progress comes from local audit events/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Retry L11" }));
    await screen.findByRole("heading", { name: "L11 · Assign least-privilege access" });
    await user.click(screen.getByRole("button", { name: "contrib. Website Contributor at the resource group scope" }));
    await user.click(screen.getByRole("button", { name: "Submit answer" }));
    expect(await screen.findByText(/Passed/)).toBeInTheDocument();
    const progressCalls = fetchMock.mock.calls.filter(([url]) => url === "/v1/learn/progress");
    expect(progressCalls.length).toBeGreaterThanOrEqual(2);
  });

  it("renders a case-study lab, collects one answer per question, and shows checks and a score", async () => {
    const user = userEvent.setup();
    const fetchMock = mockFetch([
      ["GET", "/v1/learn", CATALOG],
      ["POST", "/v1/learn/labs/L16/run", CASE_STUDY_PASS],
    ]);
    render(<LearnPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await screen.findByRole("heading", { name: "L01 · Remember, then recall" });

    await user.click(screen.getByRole("button", { name: "L16 Contoso payments: EU regulated service" }));
    await screen.findByRole("heading", { name: "L16 · Contoso payments: EU regulated service" });
    expect(screen.getByText(/How should staff sign in/)).toBeInTheDocument();
    expect(screen.getByText(/Which region and storage choice fits/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "managed. API Management validates Entra tokens; managed identity with RBAC" }));
    await user.click(screen.getByRole("button", { name: "zrs_eu. swedencentral with Standard_ZRS storage" }));
    await user.click(screen.getByRole("button", { name: "Submit case study" }));

    expect(await screen.findByText(/Passed/)).toBeInTheDocument();
    expect(screen.getAllByText(/Case study score: 2 of 2 correct \(100%\)/).length).toBeGreaterThan(0);
    expect(screen.getByText(/Managed identity removes secrets/)).toBeInTheDocument();
    const call = fetchMock.mock.calls.find(([url]) => url === "/v1/learn/labs/L16/run");
    expect(JSON.parse(call[1].body)).toEqual({ answers: { Q1: "managed", Q2: "zrs_eu" } });
  });

  it("starts the timed mock, submits answers, and shows a score with checks", async () => {
    const user = userEvent.setup();
    const fetchMock = mockFetch([
      ["GET", "/v1/learn", CATALOG],
      ["POST", "/v1/learn/mock/start", MOCK_START],
      ["POST", "/v1/learn/mock/mock_test/submit", MOCK_RESULT],
    ]);
    const toast = vi.fn();
    render(<LearnPanel tenant="contoso" user="u_482" showToast={toast} />);
    await screen.findByRole("heading", { name: "L01 · Remember, then recall" });

    expect(screen.getByText("Tailwind Health timed mock")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Start timed mock" }));
    expect(await screen.findByText("Time left: 15:00")).toBeInTheDocument();
    expect(screen.getByText(/Clinicians must see only their department records/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "rbac_ca. Entra ID groups, MFA, and scoped RBAC" }));
    await user.click(screen.getByRole("button", { name: "delete. Delete after 30 days" }));
    await user.click(screen.getByRole("button", { name: "Submit mock" }));

    expect(await screen.findByText(/Mock score: 50%/)).toBeInTheDocument();
    expect(screen.getAllByText(/1 of 2 correct/).length).toBeGreaterThan(0);
    expect(screen.getByText(/Scoped RBAC and MFA limit access/)).toBeInTheDocument();
    expect(screen.getByText(/Cool keeps the data online and lowers cost/)).toBeInTheDocument();
    expect(toast).toHaveBeenCalledWith("Mock score: 50%", "error");
    const submitCall = fetchMock.mock.calls.find(([url]) => url === "/v1/learn/mock/mock_test/submit");
    expect(JSON.parse(submitCall[1].body)).toEqual({ answers: { Q1: "rbac_ca", Q2: "delete" } });
    expect(screen.getByRole("button", { name: "Start a new mock" })).toBeInTheDocument();
  });

  it("falls back to honest pill counts when the catalog request fails", async () => {
    mockFetch([]);
    render(<LearnPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await waitFor(() => expect(screen.getByText("17 labs")).toBeInTheDocument());
    expect(screen.getByText("1 timed mock")).toBeInTheDocument();
    expect(screen.getByText("4 scenarios")).toBeInTheDocument();
  });
});
