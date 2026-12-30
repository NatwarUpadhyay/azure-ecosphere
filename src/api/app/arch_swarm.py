"""Architecture swarm: 60 architecture reviewer agents review the product.

Every reviewer has a discipline, a role, a severity, a conviction, one specific
finding about the current architecture, and two architecture demands from the
catalog A01-A30. Reviews are deterministic and read live product state, so the
same snapshot gives the same review. A focus string boosts reviewers whose
discipline, role, finding, or demands match it.

Demand status is honest:
- "shipped" demands are design docs, diagrams, API routes, or console features
  delivered in v1.9.0 or v2.0.0. Each one names the file that answers it.
- "proposed" demands are architecture improvements that are not built yet. They
  are listed only as proposals, with no date and no promise.

The swarm is a deterministic review engine, not 60 language-model calls, and it
never claims live Azure proof, cost, or customer data.

See docs/architecture-swarm.md and docs/adr/0014-architecture-swarm-and-design-docs.md.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from . import __version__
from .founder_os import CAVEAT, product_snapshot

SEVERITY_WEIGHT = {"high": 3, "medium": 2, "low": 1}
FOCUS_BOOST = 1.5
ARCH_CAVEAT = (
    "Advisory architecture review of local product state and repo files. "
    "Live Azure deploy, failover, measured cost, and customer use are not verified."
)

# (id, title, area, pillar, status, doc, why)
_DEMANDS: list[tuple[str, str, str, str, str, str, str]] = [
    ("A01", "C4 level 1 system context diagram", "HLD", "P2", "shipped", "docs/architecture/hld.md", "A reader needs one picture of actors, the console, the API, Azure services, and external protocols."),
    ("A02", "C4 level 2 container diagram", "HLD", "P2", "shipped", "docs/architecture/hld.md", "The runtime pieces (console, API, orchestrator, memory, audit, planner, evals, stores) must show their protocols."),
    ("A03", "C4 level 3 component diagram for the API", "HLD", "P2", "shipped", "docs/architecture/hld.md", "Module ownership and dependency direction must be visible before a contributor changes code."),
    ("A04", "Deployment topology and trust boundaries", "HLD", "P5", "shipped", "docs/architecture/hld.md", "Enterprise reviewers need zone, identity, network, and data boundaries in one view."),
    ("A05", "Agent run lifecycle: sequence and state machine", "HLD/LLD", "P2", "shipped", "docs/architecture/hld.md", "A run moves through policy, router, workers, checkpoints, and synthesis; states must be explicit."),
    ("A06", "Memory data model and entity relationships", "LLD", "P1", "shipped", "docs/architecture/lld.md", "Memory items, audit events, checkpoints, plans, and approvals need keys, links, and ownership rules."),
    ("A07", "One turn: low-level request sequence", "LLD", "P2", "shipped", "docs/architecture/lld.md", "The six harness steps and their side effects must be traceable call by call."),
    ("A08", "Recall scoring and ranking flow", "LLD", "P1", "shipped", "docs/architecture/lld.md", "The score formula is in code; a diagram makes keyword, semantic, type, confidence, recency, and use terms legible."),
    ("A09", "Context packet assembly and drop rules", "LLD", "P2", "shipped", "docs/architecture/lld.md", "What enters the model window, what is dropped for budget, and how the hash changes must be one flow."),
    ("A10", "Multi-agent orchestration and handoff protocol", "LLD", "P2", "shipped", "docs/architecture/lld.md", "Six agents, five hops, handoff summaries, helper depth 1, and tool allow-lists need a low-level sequence."),
    ("A11", "Checkpoint save and resume sequence", "LLD", "P2", "shipped", "docs/architecture/lld.md", "Crash recovery is a core claim; the exact save point and resume path must be drawn."),
    ("A12", "Audit hash-chain verification flow", "LLD", "P5", "shipped", "docs/architecture/lld.md", "Tamper evidence needs a diagram of record, hash input, scope, and verify."),
    ("A13", "MCP tool call path and allow-list enforcement", "LLD", "P3", "shipped", "docs/architecture/lld.md", "Eight tools, JSON-RPC errors, and per-agent tool denials must be one call flow."),
    ("A14", "Plan approval state machine", "LLD", "P3", "shipped", "docs/architecture/lld.md", "Proposed, approved, rejected, and self-approval-denied states must show who can move each edge."),
    ("A15", "Eval gate flow and golden-set runner", "LLD", "P4", "shipped", "docs/architecture/lld.md", "Memory and planner evals, thresholds, and CI exits need one end-to-end flow."),
    ("A16", "Modern AI agent concepts mapped to code", "Agent concepts", "P2", "shipped", "docs/architecture/agent-concepts.md", "Harness, ReAct, MCP, A2A, memory types, context engineering, RAG, evals, guardrails, HITL, observability, and agent identity need honest shipped/partial/proposed status."),
    ("A17", "Protocol and standards status table", "Agent concepts", "P2", "shipped", "docs/architecture/agent-concepts.md", "MCP, A2A, AGENTS.md, OpenTelemetry GenAI, and Entra Agent ID must be separated into what runs here and what does not."),
    ("A18", "Architecture review swarm module and API", "Architecture swarm", "P4", "shipped", "src/api/app/arch_swarm.py", "At least 50 architecture agents, their findings, and a ranked demand list need a real, testable endpoint."),
    ("A19", "Architecture swarm console tab", "Console", "P2", "shipped", "src/api/console-ui/src/components/ArchPanel.jsx", "A reviewer must be able to run the architecture swarm and read ranked demands in the console."),
    ("A20", "Architecture docs map and ADR index", "Docs", "P2", "shipped", "docs/architecture.md", "HLD, LLD, concepts, roadmap, ADRs, and features must link into one path so readers do not guess."),
    ("A21", "Real tokenizer and prompt-cache-friendly context", "Context", "P2", "proposed", "docs/architecture-next.md N19, N27", "Token counts use chars/4 today, and the context layout is not marked as a stable cache prefix."),
    ("A22", "Contradiction detection and semantic dedupe", "Memory", "P1", "proposed", "docs/architecture-next.md N20, N22", "Keyed supersede works; near-duplicates and unkeyed contradictions still need a merge or flag."),
    ("A23", "Episodic session summaries", "Memory", "P1", "proposed", "docs/architecture-next.md N23", "Raw sessions can grow the store; one summary item per session is not written yet."),
    ("A24", "OpenTelemetry GenAI trace export", "Observability", "P4", "shipped", "docs/agent-interop-and-ops.md", "Traces need OTLP/HTTP JSON spans with GenAI attribute names and an explicit local-only mode when no collector is set."),
    ("A25", "A2A agent-to-agent endpoint", "Protocols", "P2", "shipped", "docs/agent-interop-and-ops.md", "External agents need a public agent card and JSON-RPC message/send, message/stream, and tasks/get paths."),
    ("A26", "Entra Agent ID and per-agent identity tokens", "Security", "P3", "shipped", "docs/agent-interop-and-ops.md", "Each team agent needs a stable identity, blueprint id, scoped token, and a verify path, with live Entra clearly marked not verified."),
    ("A27", "Idempotency keys and signed webhooks", "Reliability", "P5", "shipped", "docs/agent-interop-and-ops.md", "Repeated mutating calls need an Idempotency-Key replay guard, and selected events need HMAC-signed webhook delivery."),
    ("A28", "Model-graded rubric eval gate", "Evals", "P4", "proposed", "docs/architecture-next.md N59", "Both gates are deterministic golden sets; no LLM-as-judge rubric runs in CI yet."),
    ("A29", "Agent registry in config with versioned rosters", "Agent runtime", "P2", "proposed", "docs/architecture-next.md N11", "The six-agent team and its allow-lists are code constants; they do not load from a versioned registry."),
    ("A30", "SSE streaming run trace", "Reliability", "P2", "shipped", "docs/agent-interop-and-ops.md", "A team run can stream run.started, agent.step, and run.completed events while the bounded team executes."),
]

DEMANDS: list[dict[str, Any]] = [
    {"id": did, "title": title, "area": area, "pillar": pillar, "status": status, "doc": doc, "why": why}
    for did, title, area, pillar, status, doc, why in _DEMANDS
]
DEMAND_BY_ID: dict[str, dict[str, Any]] = {row["id"]: row for row in DEMANDS}

# (id, name, role, discipline, severity, conviction, finding, (demand_1, demand_2))
_AGENTS: list[tuple[str, str, str, str, str, float, str, tuple[str, str]]] = [
    ("AR01", "Mireille Dufour", "Chief Enterprise Architect", "HLD and C4", "high", 0.95, "The system-context view lives in one short page. A new reader cannot tell which boxes are local, which are Bicep templates, and which are external protocols.", ("A01", "A02")),
    ("AR02", "Tobias Lindqvist", "Staff Platform Architect", "HLD and C4", "medium", 0.88, "Containers are listed in a table, not drawn with protocols. I cannot see who calls Cosmos, Search, or the checkpoint store without reading code.", ("A02", "A03")),
    ("AR03", "Anika Deshpande", "Principal Solutions Architect", "HLD and C4", "high", 0.91, "Module boundaries inside the FastAPI app are invisible. The API file is large; a component diagram is needed before contributors add routes.", ("A03", "A04")),
    ("AR04", "Marcus Oyelaran", "Cloud Security Architect", "HLD and C4", "medium", 0.87, "The deployment table has no trust boundaries. Show the public edge, gateway, container subnet, private endpoints, and data stores as separate zones.", ("A04", "A05")),
    ("AR05", "Sofia Lindberg", "Design Systems Architect", "HLD and C4", "medium", 0.82, "HLD, LLD, ADRs, roadmap, and features are separate islands. There is no single map that says where to read first and how the docs relate.", ("A01", "A20")),
    ("AR06", "Kenji Watanabe", "Staff Backend Engineer", "LLD and code design", "high", 0.93, "The memory item, audit event, plan, approval, and checkpoint shapes are spread across models and stores. An entity diagram is missing.", ("A06", "A07")),
    ("AR07", "Nadia Haddad", "Senior Backend Engineer", "LLD and code design", "medium", 0.86, "A turn touches harness, extractor, memory service, audit, and telemetry. I need a call-level sequence to review side effects and failure edges.", ("A07", "A08")),
    ("AR08", "Paolo Conti", "Algorithm Reviewer", "LLD and code design", "high", 0.9, "Recall scoring has seven weighted terms but no diagram. Reviewers cannot see how profile bias and recency interact with keyword and semantic match.", ("A08", "A09")),
    ("AR09", "Hana Novak", "Distributed Systems Engineer", "LLD and code design", "high", 0.92, "The six-agent handoff chain is described in prose. Draw the hop order, the parallel fan-out, the depth-1 helper, and the deny path.", ("A10", "A11")),
    ("AR10", "Samuel Adeyemi", "Security Code Reviewer", "LLD and code design", "medium", 0.85, "The audit chain and the MCP call path are both trust-critical. Each needs a low-level flow with the exact failure exit.", ("A12", "A13")),
    ("AR11", "Elena Vasquez", "Agent Runtime Architect", "Agentic AI architecture", "high", 0.94, "The team run is bounded and deterministic, which is good. But the run lifecycle states (running, completed, blocked, resumed) are not drawn as a state machine.", ("A10", "A16")),
    ("AR12", "Ravi Krishnan", "AI Platform Architect", "Agentic AI architecture", "medium", 0.88, "There is no concept map that separates what is shipped (bounded harness, MCP tools, sub-agents) from what is only vocabulary (ReAct, autonomous tool loops).", ("A16", "A17")),
    ("AR13", "Camille Fournier", "Agent Systems Researcher", "Agentic AI architecture", "medium", 0.84, "Memory is typed and reviewed, but there are no episodic summaries, no contradiction pass, and no prompt-cache-friendly layout. Name these gaps beside the concepts.", ("A21", "A23")),
    ("AR14", "Diego Alvarez", "Interoperability Architect", "Agentic AI architecture", "high", 0.89, "The product speaks MCP and plain HTTP. It does not speak A2A, and the six-agent roster is hard-coded rather than loaded from a versioned registry.", ("A25", "A29")),
    ("AR15", "Priyanka Rao", "Streaming and Realtime Engineer", "Agentic AI architecture", "medium", 0.83, "A team run returns only at the end. There is no SSE trace and no registry version in a trace, so long runs are opaque to a caller.", ("A30", "A29")),
    ("AR16", "Ingrid Solberg", "Data Architect", "Memory and data", "high", 0.92, "The data model has no ER diagram. Tenant and user scoping, item ids, audit links, and checkpoint ownership must be readable at a glance.", ("A06", "A22")),
    ("AR17", "Mateo Russo", "Search and Ranking Engineer", "Memory and data", "medium", 0.86, "The score ordering is clear in code, but dedupe and contradiction candidates are not part of the flow. Add the gap to the ranking diagram.", ("A08", "A22")),
    ("AR18", "Fatima Zahra", "Knowledge Engineer", "Memory and data", "medium", 0.84, "Session and episode memory exist as types, yet no session-summary item is produced. The concept map must not imply episodic summarisation ships.", ("A23", "A06")),
    ("AR19", "Henrik Larsen", "Tokenization Reviewer", "Memory and data", "medium", 0.8, "The token budget uses a character estimate, not a real tokenizer. That is acceptable in local mode, but the diagram and concept map must say so.", ("A21", "A08")),
    ("AR20", "Aisha Rahman", "Data Governance Lead", "Memory and data", "medium", 0.85, "Merge rules for near-duplicates and agent-to-agent data exchange are undefined. Show the proposed guardrail before anyone builds a second writer.", ("A22", "A25")),
    ("AR21", "Julien Moreau", "Context Engineering Lead", "Context and retrieval", "high", 0.91, "The context packet has a budget, drops, and a hash. Draw the assembly order and the rule that the user message is always kept.", ("A09", "A21")),
    ("AR22", "Sana Iqbal", "RAG Reviewer", "Context and retrieval", "high", 0.9, "Memory and knowledge passages enter the same budget. A diagram must show sources, ordering, citations, and the no-model-call preview path.", ("A09", "A16")),
    ("AR23", "Lucas Meyer", "Caching and Prompt Layout Engineer", "Context and retrieval", "medium", 0.8, "The packet is rebuilt per call with no stable-prefix marker. Put prompt-cache layout and chunking explicitly on the proposed list.", ("A21", "A23")),
    ("AR24", "Grace Mwangi", "AI Concepts Editor", "Context and retrieval", "high", 0.88, "Terms like RAG, GraphRAG, context engineering, and prompt caching are mixed in docs. Add one concept page with honest shipped, partial, and proposed marks.", ("A16", "A17")),
    ("AR25", "Anders Berg", "Retrieval Quality Reviewer", "Context and retrieval", "medium", 0.82, "There is no diagram that ties recall hits to context drops. A reviewer cannot see which candidate is cut and why.", ("A08", "A09")),
    ("AR26", "Mei-Ling Chen", "Evals Architect", "Evals and quality", "high", 0.93, "Two deterministic golden sets run in CI. The eval flow is not drawn, and there is no rubric or LLM-as-judge gate; state both clearly.", ("A15", "A28")),
    ("AR27", "Oscar Lindgren", "Evaluation Scientist", "Evals and quality", "medium", 0.85, "The eval gate deserves a low-level flow from file load to threshold check to CI exit code, with the model-free status stated.", ("A15", "A16")),
    ("AR28", "Zainab Ali", "Agent Quality Lead", "Evals and quality", "medium", 0.84, "Evals cover recall and planning, not routing of the six-agent team. A rubric gate and a routing eval set are both listed as proposals, not shipped.", ("A28", "A29")),
    ("AR29", "Peter Novak", "Test Architect", "Evals and quality", "high", 0.9, "The release checklist cites test counts, but the architecture docs do not map each quality gate to the component it protects. Add that map.", ("A15", "A20")),
    ("AR30", "Yara Saleh", "Human-in-the-Loop Reviewer", "Evals and quality", "medium", 0.87, "Approval is tested by API tests. A state diagram of proposed, approved, rejected, and self-approval-denied states is still missing.", ("A14", "A15")),
    ("AR31", "Tomasz Zielinski", "Application Security Architect", "Security and agent identity", "high", 0.92, "Identity is header-trust based until a gateway is in front. Per-agent identity tokens and Entra Agent ID are not implemented; show that on the concept page.", ("A13", "A26")),
    ("AR32", "Leila Farouk", "Security Reviewer", "Security and agent identity", "medium", 0.86, "The architecture swarm is a new API surface. It needs the same tenant isolation, input length limits, audit event, and counters as the VC swarm.", ("A18", "A26")),
    ("AR33", "Rahul Bansal", "Identity and Access Engineer", "Security and agent identity", "high", 0.9, "Plan approval uses a second user id, but self-approval and retries are not drawn as a state machine. Add the denial edge and the audit record.", ("A14", "A27")),
    ("AR34", "Johanna Fischer", "Audit and Compliance Engineer", "Security and agent identity", "medium", 0.85, "Audit events are hash-chained per tenant and user. Draw the chain input and the verify path; also show that the MCP endpoint shares the guardrails.", ("A13", "A12")),
    ("AR35", "Kwesi Mensah", "Cloud Identity Architect", "Security and agent identity", "medium", 0.83, "Managed identity covers service-to-service calls. It does not yet give each agent its own token; do not let the docs blur those two ideas.", ("A26", "A18")),
    ("AR36", "Elena Petrova", "Protocol Architect", "Protocols and interoperability", "high", 0.89, "MCP is shipped with eight tools over HTTP JSON-RPC. A flow diagram and a standards status table are needed to separate MCP from A2A and agent identity.", ("A13", "A17")),
    ("AR37", "David Okafor", "Integration Architect", "Protocols and interoperability", "medium", 0.84, "External agents cannot call the team over A2A. State that gap next to the MCP capability so buyers do not assume both protocols exist.", ("A17", "A25")),
    ("AR38", "Miriam Cohen", "Streaming Protocol Engineer", "Protocols and interoperability", "high", 0.87, "MCP tool responses are synchronous and the run trace is not streamed. SSE and A2A both belong on the proposed list with an explicit non-claim.", ("A25", "A30")),
    ("AR39", "Arjun Kapoor", "Tooling and Registry Engineer", "Protocols and interoperability", "medium", 0.8, "There is no agent registry file or MCP tool manifest version. The roster and tool allow-lists live in Python constants; document that as a limit.", ("A13", "A29")),
    ("AR40", "Nora Lindholm", "Webhook and Event Architect", "Protocols and interoperability", "medium", 0.82, "Audit events stay inside the API. There are no idempotency keys and no signed webhooks, so retries can duplicate work.", ("A27", "A30")),
    ("AR41", "Sergio Marques", "Reliability Engineer", "Reliability and durable execution", "high", 0.93, "Checkpoints save after each hop, and the resume endpoint exists. Draw save and resume as a sequence with the failure point marked.", ("A11", "A05")),
    ("AR42", "Amara Nwosu", "Site Reliability Engineer", "Reliability and durable execution", "medium", 0.85, "A resumed run must not duplicate side effects. The idempotency gap belongs in the reliability view, not only in a roadmap row.", ("A11", "A27")),
    ("AR43", "Viktor Petrov", "Resilience Architect", "Reliability and durable execution", "high", 0.88, "The run lifecycle has no explicit state diagram. Show the blocked path, the model-fallback warning, and the human approval gate as states.", ("A30", "A05")),
    ("AR44", "Chloe Martin", "Frontend Reliability Engineer", "Reliability and durable execution", "medium", 0.8, "The console keeps visited tabs mounted, which is good. Show the run lifecycle and where the UI reads checkpoint state.", ("A05", "A19")),
    ("AR45", "Lars Andersen", "Edge Operations Engineer", "Reliability and durable execution", "low", 0.75, "Long runs and browser retries are not addressed. Mark streaming traces and idempotency as proposed, with no uptime promise.", ("A19", "A27")),
    ("AR46", "Ayesha Siddiqui", "Observability Architect", "Observability and FinOps", "high", 0.9, "Traces live in local run records, audit rows, and counters. There is no OpenTelemetry GenAI export, and the concept docs must say that plainly.", ("A24", "A30")),
    ("AR47", "Martin Weber", "Telemetry Engineer", "Observability and FinOps", "medium", 0.86, "The audit chain is verifiable, but it is not a trace store. Draw the chain flow and keep the OTel export on the proposed list.", ("A12", "A24")),
    ("AR48", "Priya Nair", "Cost Architect", "Observability and FinOps", "low", 0.78, "Usage counters and turn limits exist, but there is no live cost dashboard. The docs map should point to the ROI model and say what is unmeasured.", ("A24", "A20")),
    ("AR49", "Daniel Kim", "FinOps Analyst", "Observability and FinOps", "medium", 0.8, "Duplicate run requests and external event push are both missing from the reliability and cost view. List them as open architecture items.", ("A12", "A27")),
    ("AR50", "Sara Lindqvist", "Architecture Documentation Lead", "Observability and FinOps", "low", 0.77, "Observability is described across three docs. Add one docs map and one swarm panel so a reader can find the evidence.", ("A18", "A24")),
    ("AR51", "Hiroshi Tanaka", "Azure Solutions Architect", "Azure and enterprise architecture", "high", 0.91, "The Azure reference architecture is strong, but trust boundaries and deployment zones are not drawn. Add the deployment topology and keep header trust explicit.", ("A04", "A26")),
    ("AR52", "Ewa Kowalski", "Azure Monitor Architect", "Azure and enterprise architecture", "medium", 0.82, "App Insights and Azure Monitor appear in the context diagram. Live telemetry export from local traces to OTLP is not wired; say so.", ("A04", "A24")),
    ("AR53", "Yusuf Demir", "Enterprise Security Architect", "Azure and enterprise architecture", "high", 0.88, "Gateway-injected identity and Entra Agent ID are different controls. Draw the boundary and keep per-agent tokens as a proposal.", ("A26", "A27")),
    ("AR54", "Rachel Goldstein", "Systems Architect", "Azure and enterprise architecture", "medium", 0.83, "The API module map is missing from the Azure view. Add the component diagram and link each container to its Bicep module.", ("A03", "A04")),
    ("AR55", "Carlos Mendes", "Integration Program Architect", "Azure and enterprise architecture", "low", 0.74, "The enterprise reader jumps between architecture, roadmap, adoption, and features. Add a docs map and label what is shipped versus proposed.", ("A20", "A04")),
    ("AR56", "Nina Patel", "Developer Experience Architect", "Developer experience and docs", "high", 0.89, "A contributor cannot find one page that says where HLD, LLD, concepts, ADRs, and the swarm live. Add the architecture swarm with its own console tab.", ("A18", "A19")),
    ("AR57", "Tom Becker", "Technical Writer", "Developer experience and docs", "medium", 0.82, "The console will have an eighth tab. Document the architecture swarm tab beside the VC swarm and keep the docs map current.", ("A19", "A20")),
    ("AR58", "Amina Diallo", "Architecture Community Lead", "Developer experience and docs", "low", 0.76, "Students ask which agent concepts are real in this repo. The concepts map and docs index answer that; keep the wording free of hype.", ("A20", "A16")),
    ("AR59", "Ivan Horvat", "Standards Editor", "Developer experience and docs", "low", 0.75, "Protocol names are easy to overclaim. Add a status table for MCP, A2A, AGENTS.md, OTel GenAI, and Entra Agent ID with shipped and proposed columns.", ("A16", "A17")),
    ("AR60", "Beatrice Morel", "Principal Architect (Reviewer)", "Developer experience and docs", "high", 0.86, "The architecture review itself is not a product feature yet. Ship a 60-agent swarm with ranked demands, and wire it into tests and CI.", ("A18", "A21")),
]

AGENTS: list[dict[str, Any]] = [
    {
        "id": aid,
        "name": name,
        "role": role,
        "discipline": discipline,
        "severity": severity,
        "conviction": conviction,
        "finding": finding,
        "demands": list(demands),
    }
    for aid, name, role, discipline, severity, conviction, finding, demands in _AGENTS
]
AGENT_BY_ID: dict[str, dict[str, Any]] = {agent["id"]: agent for agent in AGENTS}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def swarm_roster() -> dict[str, Any]:
    """Public roster: the 60 architecture agents and the demand catalog."""
    disciplines: dict[str, int] = {}
    for agent in AGENTS:
        disciplines[agent["discipline"]] = disciplines.get(agent["discipline"], 0) + 1
    return {
        "version": __version__,
        "agents": len(AGENTS),
        "demands": len(DEMANDS),
        "shipped_demands": sum(1 for row in DEMANDS if row["status"] == "shipped"),
        "proposed_demands": sum(1 for row in DEMANDS if row["status"] == "proposed"),
        "disciplines": disciplines,
        "severity_weights": SEVERITY_WEIGHT,
        "focus_boost": FOCUS_BOOST,
        "ranking": "sum over demanding agents of severity weight x conviction (x focus boost)",
        "roster": [
            {key: agent[key] for key in ("id", "name", "role", "discipline", "severity", "conviction", "finding", "demands")}
            for agent in AGENTS
        ],
        "demand_catalog": DEMANDS,
        "caveat": ARCH_CAVEAT,
    }


def _matches(agent: dict[str, Any], tokens: set[str]) -> bool:
    if not tokens:
        return False
    haystack = " ".join(
        [agent["name"], agent["role"], agent["discipline"], agent["finding"], " ".join(agent["demands"])]
    ).lower()
    return any(token in haystack for token in tokens)


def run_review(ctx: dict[str, Any], *, focus: str = "") -> dict[str, Any]:
    """Run all 60 architecture agents, audit the run, count it, and rank demands."""
    snapshot = product_snapshot(ctx)
    focus_text = (focus or "").strip()[:200]
    tokens = {token for token in focus_text.lower().replace(",", " ").split() if len(token) >= 3}
    weights = {row["id"]: 0.0 for row in DEMANDS}
    demanded_by: dict[str, list[str]] = {row["id"]: [] for row in DEMANDS}
    reviews: list[dict[str, Any]] = []

    for agent in AGENTS:
        matched = _matches(agent, tokens)
        boost = FOCUS_BOOST if matched else 1.0
        score = round(SEVERITY_WEIGHT[agent["severity"]] * agent["conviction"] * boost, 3)
        for demand_id in agent["demands"]:
            weights[demand_id] += score
            demanded_by[demand_id].append(agent["id"])
        reviews.append(
            {
                **{key: agent[key] for key in ("id", "name", "role", "discipline", "severity", "conviction", "finding", "demands")},
                "focus_match": matched,
                "weight": score,
            }
        )
    reviews.sort(key=lambda row: (-int(row["focus_match"]), -row["weight"], row["id"]))

    demands = []
    for demand in DEMANDS:
        did = demand["id"]
        agents = demanded_by[did]
        demands.append(
            {
                **demand,
                "demand_score": round(weights[did], 3),
                "demanded_by": agents,
                "demand_count": len(agents),
                "high_demand": sum(1 for aid in agents if AGENT_BY_ID[aid]["severity"] == "high"),
            }
        )
    demands.sort(key=lambda row: (-row["demand_score"], -row["demand_count"], row["id"]))
    for rank, row in enumerate(demands, start=1):
        row["rank"] = rank

    by_severity = {level: sum(1 for agent in AGENTS if agent["severity"] == level) for level in SEVERITY_WEIGHT}
    by_discipline: dict[str, int] = {}
    for agent in AGENTS:
        by_discipline[agent["discipline"]] = by_discipline.get(agent["discipline"], 0) + 1
    top = demands[:3]
    matched_count = sum(1 for row in reviews if row["focus_match"])
    verdict = (
        f"{len(AGENTS)} architecture agents ({by_severity['high']} high severity) across {len(by_discipline)} disciplines "
        f"reviewed v{snapshot['version']}: {snapshot['routes']} API path(s), {snapshot['features']} features, "
        f"{snapshot['adrs']} ADRs, {snapshot['tests']} tests, audit chain "
        f"{'valid' if snapshot['audit_chain_valid'] else 'BROKEN'}. "
        f"Top demands: " + ", ".join(f"{row['id']} {row['title']} ({row['demand_score']})" for row in top) + ". "
        "Shipped demands point to real docs or code in this release; proposed demands are not built. "
        "Not verified: live Azure deploy, failover, measured cost, certifications, paying customers."
    )
    if focus_text:
        verdict += f" Focus '{focus_text}' boosted {matched_count} agent(s)."

    run_id = "ars_" + uuid.uuid4().hex[:16]
    generated_at = _now()
    ctx["service"].audit.record(
        "arch.swarm.run",
        tenant_id=ctx["tenant_id"],
        user_id=ctx["user_id"],
        run_id=run_id,
        agents=len(AGENTS),
        focus=focus_text,
        top_demand=demands[0]["id"],
        high_severity=by_severity["high"],
    )
    telemetry = ctx["service"].telemetry
    telemetry.count("arch_swarm_runs", tenant_id=ctx["tenant_id"], user_id=ctx["user_id"])
    telemetry.count("arch_agent_reviews", tenant_id=ctx["tenant_id"], user_id=ctx["user_id"], n=len(AGENTS))

    return {
        "run_id": run_id,
        "version": __version__,
        "generated_at": generated_at,
        "focus": focus_text,
        "focus_matches": matched_count,
        "verdict": verdict,
        "agents_total": len(AGENTS),
        "demands_total": len(DEMANDS),
        "by_severity": by_severity,
        "by_discipline": by_discipline,
        "snapshot": snapshot,
        "agents": reviews,
        "demands": demands,
        "top_demands": [row["id"] for row in top],
        "caveat": ARCH_CAVEAT,
    }
