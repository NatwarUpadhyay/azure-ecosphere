import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import ChatPanel from "../components/ChatPanel.jsx";
import MemoryPanel from "../components/MemoryPanel.jsx";
import PlannerPanel from "../components/PlannerPanel.jsx";
import ContextPanel from "../components/ContextPanel.jsx";
import EvalsPanel from "../components/EvalsPanel.jsx";
import Quickstart from "../components/Quickstart.jsx";
import Toast from "../components/Toast.jsx";
import Logo from "../Logo.jsx";
import Topbar from "../components/Topbar.jsx";
import { mockFetch } from "./fixtures.js";

const PLAN = {
  id: "plan_1",
  summary: "Plan for 200 EU employees",
  status: "proposed",
  plan_hash: "a".repeat(64),
  decisions: [
    {
      area: "compute",
      title: "Compute",
      choice: "Azure OpenAI chat",
      sku: "Standard S0",
      why: "Managed and low ops.",
      rejected: [{ option: "GPU VM", why_not: "Higher fixed cost." }],
      caveat: "Quota must be checked.",
    },
  ],
  cost_drivers: [{ driver: "Token usage", impact: "high", note: "Grows with users." }],
  cost_note: "No live cost is claimed.",
  questions: ["How many peak users?"],
  assumptions: ["Region: swedencentral"],
  bicepparam: "// params\nvar location = 'swedencentral'",
  not_verified: "Not verified: live Azure deployment.",
};

const PACKET = {
  query: "Which currency should I use?",
  context_hash: "b".repeat(64),
  assembly_order: ["instructions", "memory", "knowledge", "user_message"],
  token_budget: { limit_tokens: 1024, used_tokens: 100, remaining_tokens: 924, over_budget: false, estimator: "chars/4" },
  counts: { memory_included: 1, memory_candidates: 2, memory_dropped: 1 },
  sections: [
    { kind: "instructions", label: "Instructions", included: 1, total: 1, tokens: 20, items: [{ content: "System rules." }] },
    {
      kind: "memory",
      label: "Memory",
      included: 1,
      total: 2,
      tokens: 40,
      items: [
        { id: "m1", type: "profile", key: "currency", score: 0.7, status: "included", tokens: 20, content: "I prefer EUR currency." },
        { id: "m2", type: "episode", key: null, score: 0.2, status: "dropped", tokens: 30, content: "Old trip.", reason: "budget" },
      ],
    },
    { kind: "knowledge", label: "Knowledge", included: 0, total: 0, tokens: 0, configured: false, items: [] },
    { kind: "user_message", label: "Message", included: 1, total: 1, tokens: 10, items: [{ content: "Which currency?" }] },
  ],
  rendered: "[instructions]\nSystem rules.\n[memory omitted 1]",
  notes: ["Read-only preview."],
  not_verified: "Not verified: live model call.",
};

const EVAL_RESULT = {
  gate: "pass",
  passed: 6,
  total: 6,
  accuracy: 1,
  accuracy_min: 0.9,
  stale_violations: 0,
  stale_violations_max: 0,
  results: [
    { id: "recall_currency", competency: "recall", passed: true, problems: [] },
    { id: "forget_currency", competency: "forgetting", passed: false, problems: ["returned forgotten item"] },
  ],
};

function setClipboard(impl) {
  Object.defineProperty(navigator, "clipboard", { value: { writeText: impl }, configurable: true });
}

describe("ChatPanel", () => {
  const turn = {
    session_id: "sess_1",
    answer: "You prefer EUR currency and short answers.",
    steps: [
      { key: "remember", title: "Remember", detail: "stored 1 item", status: "ok" },
      { key: "secret", title: "Secret check", detail: "refused", status: "warn" },
    ],
    remembered: [{ type: "profile", key: "currency", content: "I prefer EUR currency." }],
    recalled: [{ item: { type: "profile", key: "currency", content: "I prefer EUR currency." }, score: 0.69 }],
    citations: [{ title: "Policy doc", content: "Short answers are preferred." }],
    forgotten: 1,
    rejected: ["secret"],
    limited: ["cap"],
    answer_source: "model",
    answer_model: "gpt-4o-mini",
  };

  it("shows turns, trace, saved items, recall, citations, and badges", () => {
    render(
      <ChatPanel
        transcript={[
          { kind: "turn", id: "t1", message: "Which currency?", turn },
          { kind: "break", id: "b1" },
        ]}
        onSend={vi.fn()}
        onNewSession={vi.fn()}
        onChip={vi.fn()}
      />
    );
    expect(screen.getByText("Which currency?")).toBeInTheDocument();
    expect(screen.getByText("You prefer EUR currency and short answers.")).toBeInTheDocument();
    expect(screen.getByText("session sess_1")).toBeInTheDocument();
    expect(screen.getByText("+1 stored")).toBeInTheDocument();
    expect(screen.getByText("1 recalled")).toBeInTheDocument();
    expect(screen.getByText("1 citation(s)")).toBeInTheDocument();
    expect(screen.getByText("1 forgotten")).toBeInTheDocument();
    expect(screen.getByText("refused (secret)")).toBeInTheDocument();
    expect(screen.getByText("item limit reached")).toBeInTheDocument();
    expect(screen.getByText("gpt-4o-mini")).toBeInTheDocument();
    expect(screen.getByText("Remember")).toBeInTheDocument();
    expect(screen.getByText("stored 1 item")).toBeInTheDocument();
    expect(screen.getByText("Saved")).toBeInTheDocument();
    expect(screen.getByText("Recalled")).toBeInTheDocument();
    expect(screen.getByText("Knowledge")).toBeInTheDocument();
    expect(screen.getByText(/new session · no chat history, only stored memory/)).toBeInTheDocument();
  });

  it("sends typed messages, handles chips, new session, and empty state", async () => {
    const user = userEvent.setup();
    const onSend = vi.fn().mockResolvedValue(undefined);
    const onChip = vi.fn().mockResolvedValue(undefined);
    const onNewSession = vi.fn();
    render(<ChatPanel transcript={[]} onSend={onSend} onNewSession={onNewSession} onChip={onChip} />);
    expect(screen.getByText(/No messages yet/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText("Message"), "  I prefer EUR currency.  ");
    await user.click(screen.getByRole("button", { name: "Send" }));
    expect(onSend).toHaveBeenCalledWith("I prefer EUR currency.");
    expect(screen.getByLabelText("Message")).toHaveValue("");

    await user.click(screen.getByRole("button", { name: "password=hunter2" }));
    expect(onChip).toHaveBeenCalledWith("password=hunter2");
    await user.click(screen.getByRole("button", { name: /New session/i }));
    expect(onNewSession).toHaveBeenCalled();
  });

  it("shows fallback and model detail variants", () => {
    const fallbackTurn = {
      ...turn,
      remembered: [],
      recalled: [],
      citations: [],
      forgotten: 0,
      rejected: [],
      limited: [],
      answer_source: "model_fallback",
      answer_model: null,
    };
    render(<ChatPanel transcript={[{ kind: "turn", id: "t2", message: "Hi", turn: fallbackTurn }]} onSend={vi.fn()} onNewSession={vi.fn()} onChip={vi.fn()} />);
    expect(screen.getByText("model failed · fallback")).toBeInTheDocument();
    expect(screen.queryByText("Saved")).not.toBeInTheDocument();
  });
});

describe("MemoryPanel", () => {
  const items = [
    {
      id: "mem_1",
      type: "profile",
      key: "currency",
      content: "I prefer EUR currency.",
      confidence: 0.9,
      use_count: 2,
      expires_at: new Date(Date.now() + 86400000 * 30).toISOString(),
    },
  ];
  const events = [
    { event: "memory.remember", at: new Date().toISOString(), type: "profile", key: "currency" },
    { event: "memory.remember.rejected", at: new Date().toISOString(), reason: "sensitive_content" },
    {
      event: "cloud.plan.created",
      at: new Date().toISOString(),
      plan_hash: "abcdef0123456789",
      approver: "u_999",
      deleted: 2,
      returned: [1, 2],
      expired: 1,
      merged: 0,
      reason: "ok",
    },
    { event: "memory.forget", at: new Date().toISOString(), key: "currency" },
    { event: "mystery.event", at: new Date().toISOString() },
  ];

  function renderPanel(overrides = {}) {
    const handlers = {
      onRemember: vi.fn().mockResolvedValue(true),
      onForget: vi.fn(),
      onConsolidate: vi.fn(),
      onForgetAll: vi.fn().mockResolvedValue(undefined),
      onRefresh: vi.fn(),
      ...overrides,
    };
    mockFetch([["GET", "/v1/memory/audit/verify", { valid: true, events: events.length, head: "f".repeat(64) }]]);
    render(<MemoryPanel items={items} events={events} tenant="contoso" user="u_482" {...handlers} />);
    return handlers;
  }

  it("shows items, audit labels, chain status, and verifies on demand", async () => {
    const user = userEvent.setup();
    const handlers = renderPanel();
    await screen.findByText(/audit chain valid/);
    expect(screen.getByText("I prefer EUR currency.")).toBeInTheDocument();
    expect(screen.getByText("profile")).toBeInTheDocument();
    expect(screen.getByText("currency")).toBeInTheDocument();
    expect(screen.getByText(/confidence 0\.90/)).toBeInTheDocument();
    expect(screen.getByText(/used 2×/)).toBeInTheDocument();
    expect(document.querySelector(".chain-meta").textContent).toMatch(/5 events/);
    expect(screen.getByText("remembered")).toBeInTheDocument();
    expect(screen.getByText("refused secret")).toBeInTheDocument();
    expect(screen.getByText("plan created")).toBeInTheDocument();
    expect(screen.getByText("forgot")).toBeInTheDocument();
    expect(screen.getByText("mystery.event")).toBeInTheDocument();
    expect(screen.getByText(/profile\/currency/)).toBeInTheDocument();
    expect(screen.getByText(/plan abcdef0123/)).toBeInTheDocument();
    expect(screen.getByText(/approver u_999/)).toBeInTheDocument();
    expect(screen.getByText(/deleted 2/)).toBeInTheDocument();
    expect(screen.getByText(/returned 2/)).toBeInTheDocument();
    expect(screen.getByText(/expired 1, merged 0/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Verify chain/i }));
    await waitFor(() => expect(handlers.onRefresh).not.toHaveBeenCalled());
    await user.click(document.querySelector(".mem-card button"));
    expect(handlers.onForget).toHaveBeenCalledWith("mem_1");
    await user.click(screen.getByRole("button", { name: /Consolidate/i }));
    expect(handlers.onConsolidate).toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: /Refresh/i }));
    expect(handlers.onRefresh).toHaveBeenCalled();
  });

  it("submits a new memory with type, key, content, ttl, confidence and clears it", async () => {
    const user = userEvent.setup();
    const handlers = renderPanel();
    await screen.findByText(/audit chain valid/);
    await user.selectOptions(screen.getByLabelText(/Type/), "procedure");
    const keyInput = screen.getByLabelText(/Key \(slot\)/);
    await user.clear(keyInput);
    await user.type(keyInput, "review_steps");
    await user.type(screen.getByPlaceholderText(/I prefer short answers/), "Check tests first.");
    await user.type(screen.getByLabelText(/TTL days/), "14");
    await user.click(screen.getByRole("button", { name: /Remember this/i }));
    expect(handlers.onRemember).toHaveBeenCalledWith({
      type: "procedure",
      key: "review_steps",
      content: "Check tests first.",
      confidence: 0.9,
      ttl_days: 14,
    });
    expect(screen.getByPlaceholderText(/I prefer short answers/)).toHaveValue("");
  });

  it("requires two clicks to forget everything", async () => {
    const user = userEvent.setup();
    const handlers = renderPanel();
    await screen.findByText(/audit chain valid/);
    const button = screen.getByRole("button", { name: /Forget everything/i });
    await user.click(button);
    expect(handlers.onForgetAll).not.toHaveBeenCalled();
    expect(button).toHaveTextContent(/Click again to forget all/i);
    await user.click(button);
    expect(handlers.onForgetAll).toHaveBeenCalled();
  });

  it("handles empty memory, empty audit, and a failed chain verify", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("offline")));
    render(<MemoryPanel items={[]} events={[]} tenant="contoso" user="u_482" onRemember={vi.fn()} onForget={vi.fn()} onConsolidate={vi.fn()} onForgetAll={vi.fn()} onRefresh={vi.fn()} />);
    await screen.findByText(/audit chain broken/);
    expect(screen.getByText(/No memory yet/)).toBeInTheDocument();
    expect(screen.getByText(/No audit events yet/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /Verify chain/i }));
    expect(screen.getByText(/audit chain broken/)).toBeInTheDocument();
  });
});

describe("PlannerPanel", () => {
  function plannerRoutes(planHandler = PLAN, approveHandler) {
    return [
      ["POST", "/v1/cloud/plan", planHandler],
      [
        "POST",
        "/v1/cloud/plan/approve",
        approveHandler ||
          ((_url, options) => {
            const body = JSON.parse(options.body);
            return {
              status: body.decision === "approve" ? "approved" : "rejected",
              approver: body.approver,
              requester: "u_482",
              plan_hash: body.plan_hash,
              audit_chain_valid: true,
              audit_chain_head: "c".repeat(64),
              note: "Approval is an audit event. No deployment runs.",
            };
          }),
      ],
    ];
  }

  it("builds a plan, shows decisions, copies parameters, approves and rejects", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    const writeText = vi.fn().mockResolvedValue(undefined);
    setClipboard(writeText);
    mockFetch(plannerRoutes());
    render(<PlannerPanel tenant="contoso" user="u_482" showToast={toast} />);
    expect(screen.getByText(/No plan yet/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Build plan/i }));
    await screen.findByText("Plan for 200 EU employees");
    expect(screen.getByText("Azure OpenAI chat")).toBeInTheDocument();
    expect(screen.getByText(/Not GPU VM:/)).toBeInTheDocument();
    expect(screen.getByText(/Quota must be checked/)).toBeInTheDocument();
    expect(screen.getByText("Token usage.")).toBeInTheDocument();
    expect(screen.getByText(/No live cost is claimed/)).toBeInTheDocument();
    expect(screen.getByText("How many peak users?")).toBeInTheDocument();
    expect(screen.getByText("Region: swedencentral")).toBeInTheDocument();
    expect(screen.getByText(/Not verified: live Azure deployment/)).toBeInTheDocument();
    expect(toast).toHaveBeenCalledWith("Plan ready. A second user must approve it.", "ok");

    await user.click(screen.getByRole("button", { name: /Copy the Bicep parameters/i }));
    await waitFor(() => expect(writeText).toHaveBeenCalled());
    expect(screen.getByText("Copied")).toBeInTheDocument();

    const approverInput = screen.getByLabelText(/Approver id/i);
    await user.clear(approverInput);
    await user.type(approverInput, "u_999");
    await user.type(screen.getByLabelText(/Reason \(optional\)/i), "Budget checked");
    await user.click(screen.getByRole("button", { name: /Approve plan/i }));
    await waitFor(() => expect(document.querySelector(".plan-receipt").textContent).toMatch(/Approved by u_999/));
    expect(toast).toHaveBeenCalledWith("Plan approved and written to the audit chain", "ok");
    expect(screen.getByText(/Approval is an audit event/)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Reject/i }));
    await waitFor(() => expect(document.querySelector(".plan-receipt.is-rejected").textContent).toMatch(/Rejected by u_999/));
    expect(toast).toHaveBeenCalledWith("Plan rejected and written to the audit chain", "ok");
  });

  it("runs an example chip and shows a plan error", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    mockFetch(plannerRoutes(new Error("requirement is unsafe")));
    render(<PlannerPanel tenant="contoso" user="u_482" showToast={toast} />);
    await user.click(screen.getByRole("button", { name: /HIPAA API in the US/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("requirement is unsafe");
    expect(toast).toHaveBeenCalledWith("requirement is unsafe", "error");
    expect(screen.getByLabelText(/Requirement/i).value).toMatch(/HIPAA compliant API/);
  });

  it("shows a copy error when clipboard and fallback both fail", async () => {
    const user = userEvent.setup();
    setClipboard(vi.fn().mockRejectedValue(new Error("no clipboard")));
    document.execCommand = () => false;
    mockFetch(plannerRoutes());
    render(<PlannerPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await user.click(screen.getByRole("button", { name: /Build plan/i }));
    await screen.findByText("Plan for 200 EU employees");
    await user.click(screen.getByRole("button", { name: /Copy the Bicep parameters/i }));
    await screen.findByText("Copy failed");
  });
});

describe("ContextPanel", () => {
  it("previews the packet, shows sections and drops, copies, and sends a budget", async () => {
    const user = userEvent.setup();
    const toast = vi.fn();
    const writeText = vi.fn().mockResolvedValue(undefined);
    setClipboard(writeText);
    const fetchMock = mockFetch([["POST", "/v1/memory/context", PACKET]]);
    render(<ContextPanel tenant="contoso" user="u_482" showToast={toast} />);
    expect(screen.getByText(/No context packet yet/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/Token budget/i), "100");
    await user.click(screen.getByRole("button", { name: /Preview context/i }));
    await screen.findByRole("heading", { name: "Which currency should I use?" });
    const call = fetchMock.mock.calls.find(([url]) => url === "/v1/memory/context");
    expect(JSON.parse(call[1].body)).toEqual({ message: "Which currency should I use?", budget_tokens: 100 });
    expect(screen.getByText(/100 of 1024 tokens used/)).toBeInTheDocument();
    expect(screen.getByText(/924 left · 10% used/)).toBeInTheDocument();
    expect(screen.getByText(/Estimator: chars\/4/)).toBeInTheDocument();
    expect(screen.getAllByText("System rules.").length).toBeGreaterThan(0);
    expect(screen.getByText("I prefer EUR currency.")).toBeInTheDocument();
    expect(screen.getByText("dropped")).toBeInTheDocument();
    expect(screen.getByText(/Reason: budget\. It stays out of the model window/)).toBeInTheDocument();
    expect(screen.getByText(/Knowledge is off/)).toBeInTheDocument();
    expect(screen.getByText("Read-only preview.")).toBeInTheDocument();
    expect(screen.getByText(/Not verified: live model call/)).toBeInTheDocument();
    expect(toast).toHaveBeenCalledWith("Context packet built. No model call, no memory write.", "ok");

    await user.click(screen.getByRole("button", { name: /Copy the assembled context/i }));
    await waitFor(() => expect(writeText).toHaveBeenCalledWith(PACKET.rendered));
    expect(screen.getByText("Copied")).toBeInTheDocument();
  });

  it("renders the configured knowledge, empty memory, and over-budget variants", async () => {
    const user = userEvent.setup();
    let mode = "configured";
    const configured = {
      ...PACKET,
      token_budget: { limit_tokens: 96, used_tokens: 120, remaining_tokens: 0, over_budget: true, estimator: "chars/4" },
      sections: [
        PACKET.sections[0],
        { kind: "memory", label: "Memory", included: 0, total: 0, tokens: 0, items: [] },
        { kind: "knowledge", label: "Knowledge", included: 0, total: 1, tokens: 10, configured: true, error: "timeout", items: [] },
        PACKET.sections[3],
      ],
    };
    const emptyKnowledge = {
      ...configured,
      sections: [
        PACKET.sections[0],
        configured.sections[1],
        { kind: "knowledge", label: "Knowledge", included: 0, total: 0, tokens: 0, configured: true, items: [] },
        PACKET.sections[3],
      ],
    };
    mockFetch([["POST", "/v1/memory/context", () => (mode === "configured" ? configured : emptyKnowledge)]]);
    render(<ContextPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await user.click(screen.getByRole("button", { name: /Preview context/i }));
    await screen.findByText(/over budget/);
    expect(screen.getByText(/Knowledge search failed \(timeout\)/)).toBeInTheDocument();
    expect(screen.getByText(/No stored memory matched this message/)).toBeInTheDocument();
    expect(screen.getByText(/120 of 96 tokens used/)).toBeInTheDocument();
    mode = "empty";
    await user.click(screen.getByRole("button", { name: /What do you remember about me\?/i }));
    await screen.findByText(/No knowledge passage matched this message/);
  });

  it("shows an inline error when the preview fails", async () => {
    const user = userEvent.setup();
    mockFetch([["POST", "/v1/memory/context", new Error("message looks sensitive")]]);
    render(<ContextPanel tenant="contoso" user="u_482" showToast={vi.fn()} />);
    await user.click(screen.getByRole("button", { name: /Preview context/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("message looks sensitive");
  });
});

describe("EvalsPanel, Quickstart, Toast, Logo, Topbar", () => {
  it("renders eval results, running state, and calls onRun", async () => {
    const user = userEvent.setup();
    const onRun = vi.fn();
    const { rerender } = render(<EvalsPanel result={null} running={false} onRun={onRun} />);
    await user.click(screen.getByRole("button", { name: /Run evals/i }));
    expect(onRun).toHaveBeenCalled();
    rerender(<EvalsPanel result={EVAL_RESULT} running={false} onRun={onRun} />);
    expect(screen.getByText("PASS")).toBeInTheDocument();
    expect(screen.getByText("6 / 6")).toBeInTheDocument();
    expect(screen.getByText(/min 0\.9/)).toBeInTheDocument();
    expect(screen.getAllByText("Pass")).toHaveLength(1);
    expect(screen.getByText("Fail")).toBeInTheDocument();
    expect(screen.getByText("returned forgotten item")).toBeInTheDocument();
    rerender(<EvalsPanel result={{ ...EVAL_RESULT, gate: "fail" }} running={true} onRun={onRun} />);
    expect(screen.getByText("FAIL")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Running…/i })).toBeDisabled();
  });

  it("switches quickstart tabs by click and keyboard and copies commands", async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    setClipboard(writeText);
    render(<Quickstart />);
    expect(screen.getByText(/uvicorn app.main:app --reload --port 8000/)).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Docker" }));
    expect(screen.getByText(/docker build -t ecosphere-api src\/api/)).toBeInTheDocument();
    await user.keyboard("{ArrowRight}");
    expect(screen.getByRole("tab", { name: "Azure" })).toHaveAttribute("aria-selected", "true");
    expect(document.querySelector(".qs-code").textContent).toContain("azd up");
    fireEvent.keyDown(screen.getByRole("tab", { name: "Azure" }), { key: "Home" });
    expect(screen.getByRole("tab", { name: "Local" })).toHaveAttribute("aria-selected", "true");
    fireEvent.keyDown(screen.getByRole("tab", { name: "Local" }), { key: "End" });
    expect(screen.getByRole("tab", { name: "Azure" })).toHaveAttribute("aria-selected", "true");

    await user.click(screen.getByRole("button", { name: /Copy the Azure commands/i }));
    await waitFor(() => expect(writeText).toHaveBeenCalled());
    expect(screen.getByText("Copied")).toBeInTheDocument();
  });

  it("shows a quickstart copy error when copy fails", async () => {
    const user = userEvent.setup();
    setClipboard(vi.fn().mockRejectedValue(new Error("no clipboard")));
    document.execCommand = () => false;
    render(<Quickstart />);
    await user.click(screen.getByRole("button", { name: /Copy the Local commands/i }));
    await screen.findByText(/Copy failed — select the text/);
  });

  it("renders toast states, logo, and topbar navigation", () => {
    const { rerender, container } = render(<Toast toast={null} />);
    expect(document.querySelector("#toast")).toHaveAttribute("hidden");
    rerender(<Toast toast={{ message: "Saved", kind: "ok" }} />);
    expect(screen.getByText("Saved")).toBeInTheDocument();
    expect(document.querySelector("#toast")).toHaveClass("toast", "ok");

    const { container: logoBox } = render(<Logo />);
    expect(logoBox.querySelector("svg")).toBeTruthy();

    render(<Topbar />);
    const links = screen.getAllByRole("link", { name: "Pricing" });
    expect(links[0]).toHaveAttribute("href", "#pricing");
    expect(screen.getAllByRole("link", { name: "Customers" }).length).toBeGreaterThan(0);
    expect(screen.getByRole("link", { name: "GitHub" })).toHaveAttribute("href", expect.stringContaining("github.com"));
    fireEvent.scroll(window);
    expect(container.ownerDocument.querySelector(".topbar")).toBeTruthy();
  });
});
