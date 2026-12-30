import { vi } from "vitest";

export function jsonReply(body, { ok = true, status = 200, statusText = "OK" } = {}) {
  return {
    ok,
    status,
    statusText,
    text: async () => (body === undefined ? "" : JSON.stringify(body)),
  };
}

export function mockFetch(routes) {
  const fn = vi.fn(async (url, options = {}) => {
    const method = options.method || "GET";
    for (const route of routes) {
      const [routeMethod, pattern, handler] = route;
      if (routeMethod !== method) continue;
      const match = typeof pattern === "string" ? url === pattern : pattern.test(url);
      if (match) {
        if (handler instanceof Error) throw handler;
        if (typeof handler === "function") {
          const result = handler(url, options);
          // Allow a handler to return a raw response-like object (for SSE tests).
          if (result && typeof result === "object" && typeof result.text === "function" && typeof result.ok === "boolean") return result;
          return jsonReply(result);
        }
        return jsonReply(handler);
      }
    }
    return jsonReply({ detail: `No mock for ${method} ${url}` }, { ok: false, status: 404, statusText: "Not Found" });
  });
  vi.stubGlobal("fetch", fn);
  return fn;
}

export function makeCritic(i, extra = {}) {
  return {
    id: `C${String(i).padStart(2, "0")}`,
    name: `Critic ${i}`,
    fund: `Fund ${i} (seed, Testville)`,
    lens: `Lens ${i}`,
    severity: i % 3 === 0 ? "high" : i % 3 === 1 ? "medium" : "low",
    conviction: 0.8,
    criticism: `This is criticism number ${i} and it is specific enough to be useful.`,
    demands: [`V${String(((i - 1) % 50) + 1).padStart(2, "0")}`, `V${String((i % 50) + 1).padStart(2, "0")}`],
    focus_match: false,
    ...extra,
  };
}

export function makeFeature(i, extra = {}) {
  const id = `V${String(i).padStart(2, "0")}`;
  return {
    id,
    feature_id: `F${50 + i}`,
    title: `Feature ${i}`,
    category: i <= 5 ? "Proof and evidence" : "Product UX",
    pillar: i % 2 === 0 ? "P4" : "P6",
    rationale: `Why feature ${i} matters.`,
    status: "✅ shipped",
    ...extra,
  };
}

export function makeCritiqueResult({ focus = "", match = false } = {}) {
  const critics = Array.from({ length: 50 }, (_, index) => makeCritic(index + 1, index === 49 ? { focus_match: match } : {}));
  const features = Array.from({ length: 50 }, (_, index) =>
    makeFeature(index + 1, {
      rank: index + 1,
      demand_score: Number((10 - index * 0.1).toFixed(2)),
      demanded_by: [`C${String((index % 50) + 1).padStart(2, "0")}`],
      demand_count: 1,
      high_demand: 1,
    })
  );
  return {
    run_id: "vcs_test_run",
    version: "test",
    generated_at: "2026-12-29T00:00:00+00:00",
    focus,
    focus_matches: match ? 1 : 0,
    verdict:
      "50 critics (21 high severity) reviewed vtest: 0 active memory item(s), 0 audit event(s), audit chain valid, 333 tests. Top demands: V01 Feature 1 (10). Not verified: live Azure deploy, measured cost, certifications, paying customers, market size.",
    critics_total: 50,
    by_severity: { high: 17, medium: 17, low: 16 },
    snapshot: {},
    critics,
    features,
    top_features: ["V01", "V02", "V03"],
    caveat: "Advisory output from local product state and repo files. Market, revenue, customer, certification, and Azure claims are not verified.",
  };
}

export function makeFeatureRun(featureId = "V12") {
  return {
    feature: {
      id: featureId,
      feature_id: "F62",
      title: "Data residency guard",
      category: "Security and compliance",
      pillar: "P3",
      rationale: "A plan can name a region outside the customer's area.",
    },
    headline: "Refused: EU data in eastus (use swedencentral)",
    summary: "A residency guard refuses or corrects a plan whose region leaves the named area.",
    items: [{ area: "EU", resolved_region: "swedencentral", allowed: false }],
    metrics: { allowed: false, corrected: true, residency: "EU" },
    artifact: "Allowed regions: swedencentral, westeurope",
    assumptions: [],
    caveat: "Advisory output from local product state and repo files. Market, revenue, customer, certification, and Azure claims are not verified.",
    generated_at: "2026-12-29T00:00:00+00:00",
  };
}

export function makeTeamRun(extra = {}) {
  return {
    run_id: "run_test_1",
    message: "I prefer EUR currency and short answers.",
    route: "memory",
    hops: 4,
    max_hops: 5,
    answer: "Team answer for contoso/u_482: you prefer EUR currency and short answers.",
    answer_source: "deterministic",
    answer_model: null,
    duration_ms: 12,
    audit_chain_valid: true,
    audit_chain_head: "abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
    not_verified: "Local deterministic run. Live Azure is not verified.",
    agents: [
      { agent: "policy", name: "Policy agent", status: "ok", detail: "Clean message.", handoff_to: "router", handoff_summary: "Route this." },
      { agent: "router", name: "Router agent", status: "ok", detail: "Route: memory.", handoff_to: "memory", handoff_summary: "Memory work." },
      { agent: "memory", name: "Memory agent", status: "ok", detail: "Remembered and recalled.", handoff_to: "synthesizer", handoff_summary: "Compose." },
      { agent: "synthesizer", name: "Synthesizer agent", status: "ok", detail: "Composed.", handoff_to: null, handoff_summary: null },
    ],
    handoffs: [
      { from: "policy", to: "router", summary: "Route this." },
      { from: "router", to: "memory", summary: "Memory work." },
      { from: "memory", to: "synthesizer", summary: "Compose." },
    ],
    memory: { remembered: [], recalled: 1, forgotten: 0 },
    context: null,
    plan: null,
    subagents: [],
    fanout: { mode: "sequential" },
    resumed: false,
    ...extra,
  };
}

export const TEAM_ROSTER = [
  { id: "policy", name: "Policy agent", role: "Guardrail check", tools: ["secret_guard"], credential: "policy:guardrail" },
  { id: "router", name: "Router agent", role: "Classifies the request", tools: ["intent_router"], credential: "router:classify-only" },
  { id: "memory", name: "Memory agent", role: "Memory work", tools: ["run_turn"], credential: "memory:read-write" },
  { id: "context", name: "Context agent", role: "Context packet", tools: ["preview_context"], credential: "memory:read-only" },
  { id: "planner", name: "Planner agent", role: "Plan only", tools: ["build_plan"], credential: "planner:propose-only" },
  { id: "synthesizer", name: "Synthesizer agent", role: "Composes the answer", tools: ["compose_answer"], credential: "answer:compose" },
];

export const ARCH_DISCIPLINES = [
  "HLD and C4",
  "LLD and code design",
  "Agentic AI architecture",
  "Memory and data",
  "Context and retrieval",
  "Evals and quality",
  "Security and agent identity",
  "Protocols and interoperability",
  "Reliability and durable execution",
  "Observability and FinOps",
  "Azure and enterprise architecture",
  "Developer experience and docs",
];

export function makeArchAgent(i, extra = {}) {
  const id = `AR${String(i).padStart(2, "0")}`;
  return {
    id,
    name: `Architect ${i}`,
    role: `Role ${i}`,
    discipline: ARCH_DISCIPLINES[Math.floor((i - 1) / 5) % ARCH_DISCIPLINES.length],
    severity: i % 3 === 0 ? "high" : i % 3 === 1 ? "medium" : "low",
    conviction: 0.8,
    finding: `Architecture finding number ${i} points at a real gap in the design.`,
    demands: [`A${String(((i - 1) % 30) + 1).padStart(2, "0")}`, `A${String((i % 30) + 1).padStart(2, "0")}`],
    focus_match: false,
    ...extra,
  };
}

export function makeArchDemand(i, extra = {}) {
  const id = `A${String(i).padStart(2, "0")}`;
  return {
    id,
    title: `Architecture demand ${i}`,
    area: i <= 5 ? "HLD" : i <= 15 ? "LLD" : i <= 20 ? "Agent concepts" : "Context",
    pillar: i % 2 === 0 ? "P2" : "P4",
    status: i <= 20 ? "shipped" : "proposed",
    doc: i <= 20 ? "docs/architecture/hld.md" : "docs/architecture-next.md",
    why: `Why architecture demand ${i} matters.`,
    ...extra,
  };
}

export function makeArchReview({ focus = "", match = false } = {}) {
  const agents = Array.from({ length: 60 }, (_, index) => makeArchAgent(index + 1, index === 59 ? { focus_match: match } : {}));
  const demands = Array.from({ length: 30 }, (_, index) =>
    makeArchDemand(index + 1, {
      rank: index + 1,
      demand_score: Number((10 - index * 0.1).toFixed(2)),
      demanded_by: [`AR${String((index % 60) + 1).padStart(2, "0")}`],
      demand_count: 1,
      high_demand: 1,
    })
  );
  return {
    run_id: "ars_test_run",
    version: "test",
    generated_at: "2026-12-29T00:00:00+00:00",
    focus,
    focus_matches: match ? 1 : 0,
    verdict:
      "60 architecture agents (21 high severity) across 12 disciplines reviewed vtest: 31 API path(s), 106 features, 14 ADRs, 341 tests, audit chain valid. Top demands: A01 Architecture demand 1 (10). Shipped demands point to real docs or code in this release; proposed demands are not built. Not verified: live Azure deploy, failover, measured cost, certifications, paying customers.",
    agents_total: 60,
    demands_total: 30,
    by_severity: { high: 21, medium: 20, low: 19 },
    by_discipline: Object.fromEntries(ARCH_DISCIPLINES.map((d) => [d, 5])),
    snapshot: {},
    agents,
    demands,
    top_demands: ["A01", "A02", "A03"],
    caveat: "Advisory architecture review of local product state and repo files. Live Azure deploy, failover, measured cost, and customer use are not verified.",
  };
}

export function makeArchRoster() {
  return {
    version: "test",
    agents: 60,
    demands: 30,
    shipped_demands: 20,
    proposed_demands: 10,
    roster: Array.from({ length: 60 }, (_, i) => makeArchAgent(i + 1)),
    demand_catalog: Array.from({ length: 30 }, (_, i) => makeArchDemand(i + 1)),
  };
}
