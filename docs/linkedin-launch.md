# Ecosphere — LinkedIn launch plan

> See also: [architecture-roadmap.md](architecture-roadmap.md) §6 for the v2 launch plan — the 60-second visitor journey, updated post drafts, and a carousel built around the HLD, LLD, and six-phase roadmap.

## What is true in v1.0.0 (read before you post)

- The repo is a **v1.0.0 open-source reference release** (MIT). Verified locally:
  316 tests, 99% branch coverage, memory eval gate 6/6, planner eval gate
  12/12, 12 Bicep modules compile with 0 errors, and the console is checked in
  a browser.
- A live `azd up`, live Foundry models and embeddings, Cosmos vector search,
  private networking, API Management, failover, and cost per 1,000 turns are
  **not verified yet**. The gates are in [release-checklist.md](release-checklist.md).
- The console has three tabs: **Agent demo**, **Memory & audit**, and **Eval
  gate**. There is no governance or Copilot tab in this version.
- Do not write "run `azd up` and it just works". Write "runs locally today; the
  Azure path is one `azd up` after you check the release gates".

## Assets

1. **Hero image:** `docs/assets/hero-animated.svg` (also used at the top of the README).
2. **Console screenshots (v1.0.0):** `docs/assets/console-home.png`,
   `docs/assets/console-quickstart.png`, `docs/assets/console-demo.png`,
   `docs/assets/console-memory.png`, `docs/assets/console-evals.png`.
3. **Architecture diagram:** the system context diagram in
   [architecture.md](architecture.md); the HLD and LLD are in
   [architecture-roadmap.md](architecture-roadmap.md).
4. **Share card:** `docs/assets/og-card.png` (1200×630) for link previews.
5. **3-minute demo video:** record the live console with the script below.
6. **Carousel (8 slides):**
   1. "Most Azure AI agents forget who they are talking to."
   2. The problem: new session, zero memory; stale facts survive; secrets leak.
   3. What Ecosphere is: governed memory for Microsoft Foundry agents.
   4. The memory model: profile, episode, procedure, session; TTL and supersede.
   5. The flow: message → extract → remember → recall → answer.
   6. Controls: secret refusal (422), audit trail, tenant isolation, export, forget.
   7. Proof you can run: 316 tests, 99% branch coverage, eval gates 6/6 and 12/12, Bicep 0 errors.
   8. New here: "Open the console, press Run full demo." Then the repo link.
7. **Repo link** in the first comment or in the post.

## Post draft

> Most Azure AI demos forget who they are talking to.
>
> I built **Ecosphere** — an open-source, governed memory layer for Microsoft
> Foundry agents. The agent remembers a user across sessions, refuses secrets,
> and keeps an audit trail. It ships as Bicep that runs inside your own tenant.
>
> What is inside v1.0.0:
> - **Cloud planner:** write a requirement in plain English and get a full plan
>   (compute, storage redundancy, region, policies, Bicep parameters, cost
>   drivers). It never deploys; a second user approves, in a hash-chained audit log.
> - **Context packet preview:** see what enters the model window (context
>   budget, dropped items, context hash).
> - Memory API on FastAPI with 23 routes: remember, recall, supersede, forget,
>   consolidate, export, audit, review, purge, plus a 7-tool MCP endpoint.
> - Four memory types (session, profile, episode, procedure) with TTL and
>   key-slot supersede, so a new preference replaces the old one.
> - Secret-like text gets a 422 and an audit event — never stored.
> - An eval gate in CI: 6 golden scenarios; recall accuracy must stay at or
>   above 0.9 and stale-memory violations at zero, or the build fails.
> - 12 Bicep modules, an `azd` project, and a live console built with React and
>   Vite. No CDN, strict content security policy, no keys — managed identity.
>
> Provenance, stated plainly: **316 tests, 99% branch coverage, eval gates 6/6 and 12/12,
> Bicep compiles with 0 errors, console checked in a browser.** A live Azure
> deploy is **not verified yet** — the cloud gates are listed in the release
> checklist for anyone who wants to run them in their subscription.
>
> Try it locally in 2 minutes with no Azure account: open the console and press
> Run full demo. Or read the code, the eleven ADRs, and the six-phase roadmap.
>
> Feedback, pilot use cases, and design partners welcome.
>
> #MicrosoftFoundry #Azure #AzureAI #AgenticAI #OpenSource #SolutionArchitect

## Demo script (3 minutes)

| Time | Scene | Line |
| --- | --- | --- |
| 0:00 | Console, chat tab, new user and session | "New user, new session. The agent knows nothing." |
| 0:15 | Say a preference | "I prefer EUR currency and short answers." |
| 0:35 | New session, ask the currency | "Same user, new thread. Watch it recall EUR with no chat history." |
| 0:55 | Memory & audit tab | "Here is the stored profile item, with confidence and TTL, and the audit entry." |
| 1:15 | New session, "From now on I prefer USD" then ask again | "Supersede: the new value replaces the old one on the same key." |
| 1:35 | "Forget my currency preference", ask again | "Delete runs, and the next answer stops using USD." |
| 1:55 | Send `password=hunter2` | "Secret-like text is refused with 422 and audited. Nothing is stored." |
| 2:15 | Eval gate tab, press Run | "Six golden scenarios in CI: recall 1.00, zero stale memory. It fails the build otherwise." |
| 2:35 | Quickstart and repo | "Runs locally today. The Azure path is one `azd up` after the release gates. Link below." |
