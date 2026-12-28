# Ecosphere — LinkedIn Launch Plan

> See also: [architecture-roadmap.md](architecture-roadmap.md) §6 for the v2 launch plan — the 60-second visitor journey, updated post drafts, and a carousel built around the HLD, LLD, and six-phase roadmap.

## Assets

1. **Architecture image** — the system context diagram from `docs/architecture.md`.
2. **3-minute demo video** — recall, forget, grounding, procedural memory, console.
3. **Carousel (8 slides):**
   1. "Most Azure AI demos forget who they are talking to."
   2. The problem: agents have amnesia.
   3. What Ecosphere is: memory + harness for Microsoft Foundry.
   4. Research: hybrid memory, procedural memory, forgetting.
   5. Azure design: four AZ-305 domains covered.
   6. Security and governance: identity, private network, audit.
   7. Copy the repo: `azd up` and run.
   8. Ask: what would you add?
4. **Repo link** in the first comment or in the post.

## Post draft

> Most Azure AI demos forget who they are talking to.
>
> I built **Ecosphere** — an AI-as-a-Service memory layer and agent harness for Microsoft
> Foundry. Agents remember users across sessions, ground answers in company knowledge,
> and drop facts when told to forget.
>
> What is inside:
> - Session, user-profile, procedural, and episodic memory on Foundry Agent Service
>   and Azure Cosmos DB.
> - Knowledge from Foundry IQ with permission-aware citations.
> - Copilot Studio and Microsoft 365 Copilot as channels.
> - Azure design across all four AZ-305 domains: identity, data, continuity, and
>   infrastructure.
> - Evaluation in CI, cost controls, and a forget flow.
>
> The memory model follows recent research: hybrid episodic and relational memory with
> consolidation, utility-based procedural memory, and forgetting-aware evaluation.
>
> The whole stack is a repo. Copy it, run `azd up`, and it deploys into your own Azure
> tenant.
>
> Built as preparation for the AZ-305 exam. Feedback welcome.
>
> #Azure #MicrosoftFoundry #AZ305 #AIaaS #SolutionArchitect #AgenticAI

## Demo script (3 minutes)

| Time | Scene | Line |
| --- | --- | --- |
| 0:00 | Console chat, new user | "New user, new session. The agent knows nothing." |
| 0:20 | Say a preference | "I prefer short answers and EUR." |
| 0:35 | New session | "Same user, new thread. Watch it recall." |
| 0:55 | Memory panel | "Here is the stored item, with confidence and TTL." |
| 1:15 | "Forget my currency preference" | "Delete runs, and the next answer stops using EUR." |
| 1:35 | Policy question with citation | "Grounded in Foundry IQ, with a citation." |
| 1:55 | Ops task run twice | "Run once, steps are saved. Run again, it skips a failed step." |
| 2:20 | Console governance tab | "Managed identity, private endpoints, policy status, cost." |
| 2:40 | Repo and `azd up` | "One command into your own tenant. Link below." |

## Comment replies to prepare

- "Is it just RAG?" — No. RAG grounds answers. Memory stores durable facts, procedures,
  and outcomes across sessions and governs them.
- "Why not a plain vector database?" — Memory needs lifecycle: extract, supersede, TTL,
  consolidate, forget, audit. A vector store is one component.
- "Is this production ready?" — The repo is a reference harness with evals, policy, and
  runbooks. Each team must apply its own compliance rules.
- "How is this AZ-305?" — See the domain map in `docs/az-305-mapping.md`. Every design
  decision names its alternative and tradeoff.
