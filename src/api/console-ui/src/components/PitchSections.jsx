import { REPO_URL } from "./Topbar.jsx";

const PRICING_DOC = REPO_URL + "/blob/main/docs/pitch-and-pricing.md";
const FOUNDER_DOC = REPO_URL + "/blob/main/docs/founder-brief.md";
const FUTURE_DOC = REPO_URL + "/blob/main/docs/roadmap.md";

// Proposed list pricing for 2026. Every number here is a modeled assumption,
// not a quote and not a validated market price. The MIT core stays free.
export const PRICING_TIERS = [
  {
    name: "Community",
    price: "$0",
    unit: "forever · MIT",
    bestFor: "Students, founders, local prototypes, open-source forks",
    points: [
      "Full open-source core: memory, context packet, audit chain, 8 MCP tools",
      "All 7 console tabs, 50 VC critics, and 103 runnable founder features",
      "Local mode in 2 minutes with no Azure account and no model key",
      "334 backend tests, 49 frontend tests, 6/6 memory eval, 12/12 planner eval in the repo",
    ],
    cta: "Fork on GitHub",
    href: REPO_URL,
  },
  {
    name: "Paid pilot",
    price: "$5,000",
    unit: "fixed fee · 30 days",
    bestFor: "Teams starting on Azure that need proof, not another deck",
    points: [
      "One tenant, up to 200 users, one real agent use case",
      "Deployment help for your subscription and a security review pack",
      "30-day success readout: verified recall, audit chain, cost per 1,000 turns",
      "Full credit toward an annual plan if you continue",
    ],
    cta: "Read the pilot plan",
    href: PRICING_DOC,
    featured: true,
  },
  {
    name: "Team",
    price: "$1,500",
    unit: "per month · up to 500 users",
    bestFor: "Product teams shipping agents to real customers",
    points: [
      "Managed controls plane: SSO, gateway identity, usage and cost views",
      "Audit exports, eval trend reports, priority fixes, email support",
      "Add-on governed turns: $8 per 1,000 turns over 100k included",
      "Azure consumption is billed by your own subscription",
    ],
    cta: "Read the pricing model",
    href: PRICING_DOC,
  },
  {
    name: "Enterprise",
    price: "$40,000+",
    unit: "per year · from 1,500 users",
    bestFor: "Regulated teams: finance, health, insurance, public sector",
    points: [
      "Private network, customer-managed keys, custom retention and purge",
      "WORM or Confidential Ledger audit anchor (roadmap), gateway JWT",
      "Security review support, named support, target 99.9% SLA",
      "Annual true-up on active users; multi-year discount available",
    ],
    cta: "Read the enterprise notes",
    href: PRICING_DOC,
  },
];

// Keywords a student or career switcher can honestly claim after reading and
// running this repo. Every item maps to real code or docs in the repository.
export const ATS_KEYWORDS = [
  "Agentic AI",
  "AI agents",
  "agent loop",
  "tool calling",
  "Model Context Protocol (MCP)",
  "multi-agent orchestration",
  "memory lifecycle",
  "retrieval-augmented generation (RAG)",
  "context engineering",
  "guardrails",
  "LLM evals",
  "observability and tracing",
  "hash-chained audit",
  "FastAPI",
  "Python",
  "React",
  "Vite",
  "Azure",
  "Bicep",
  "CI/CD",
  "Docker",
  "pytest",
  "Vitest",
];

const PITCH_POINTS = [
  {
    label: "Problem",
    text: "Agents forget users, leak secrets, and cannot prove what they did. Every team rebuilds memory, guardrails, evals, and audit before an enterprise pilot can pass review.",
  },
  {
    label: "Why now",
    text: "Every company is shipping agents, and security teams now treat memory writes as privileged. Cloud vendors ship plan-and-approve agents by default. The missing layer is governed memory with proof.",
  },
  {
    label: "Wedge",
    text: "Start with Azure teams that already use Microsoft Foundry. Ship the smallest complete stack: memory, context budget, eval gates, hash-chained audit, MCP, and Bicep inside the customer tenant.",
  },
  {
    label: "Business model",
    text: "Open-core: the MIT core stays free. Revenue comes from $5k paid pilots, $1.5k/month Team plans, and $40k+ Enterprise controls and support. Azure usage is billed by the customer's subscription.",
  },
  {
    label: "Traction (honest)",
    text: "No paying customers yet. What exists today: a public repo, 334 backend tests plus 49 frontend tests, 50 VC critics, 50 runnable founder features, a live local demo, and a dated release checklist.",
  },
  {
    label: "The ask",
    text: "Three design partners for a 30-day paid pilot, feedback on the security review pack, and a pre-seed round to record live Azure gates and land ten pilots.",
  },
];

const CUSTOMERS = [
  {
    tag: "Startup · seed to Series B",
    title: "AI-native product teams",
    who: "CTO and VP Engineering",
    pain: "The demo works. The enterprise deal stalls on memory, audit, and cost questions.",
    win: "Ship governed memory, eval gates, and audit evidence in days, not months, with a cost model the CFO can read.",
  },
  {
    tag: "Regulated enterprise",
    title: "Finance, health, insurance, public sector",
    who: "CISO, compliance lead, platform team",
    pain: "Agents cannot hold customer facts outside their control, and nobody can prove who read or changed what.",
    win: "Data stays in the tenant, secrets are refused, every event is hash-chained, and users can export or erase their data.",
  },
  {
    tag: "Services partner",
    title: "System integrators and consultancies",
    who: "Delivery lead, solution architect",
    pain: "Every client needs the same memory and audit layer rebuilt by hand.",
    win: "One repeatable stack, a pilot kit, a plan-first Azure planner, and 50 founder features for proposals and reviews.",
  },
  {
    tag: "Student · open source",
    title: "Learners, career switchers, indie builders",
    who: "Student, professor, hackathon team",
    pain: "Tutorials show a chat app, not the full agent loop, evals, audit, and deployment story that employers ask about.",
    win: "Fork it, run it in two minutes, and learn a complete, test-covered agent stack with honest docs you can explain in an interview.",
  },
];

const LOOP_STEPS = [
  { n: 1, title: "Receive", text: "One message enters through the REST route, MCP tool, or the console." },
  { n: 2, title: "Policy check", text: "The policy agent refuses secrets and injection before any storage or planning." },
  { n: 3, title: "Extract", text: "Rules (or an optional model) pull out preferences, procedures, episodes, and forget intents." },
  { n: 4, title: "Remember", text: "Typed memory stores the fact; a same-key write supersedes the old value; TTL applies." },
  { n: 5, title: "Recall", text: "Keyword, entity, recency, confidence, and vector signals score the relevant active facts." },
  { n: 6, title: "Context budget", text: "The context packet chooses what enters the model window, drops extras with reasons, and hashes the result." },
  { n: 7, title: "Answer and audit", text: "The harness answer (deterministic or Foundry model) returns with a trace, and every step joins one hash-chained audit." },
];

const FORK_STEPS = [
  {
    title: "1. Run it locally",
    text: "Clone the repo and run make demo. No Azure account and no API key are needed. The console and API start in local mode.",
    code: "git clone https://github.com/NatwarUpadhyay/azure-ecosphere.git && cd azure-ecosphere && make demo",
  },
  {
    title: "2. Read the proof",
    text: "Open the feature catalog, the release checklist, the eval sets, and the ADRs. Every claim points to a test, an eval, or a file.",
    code: "docs/release-checklist.md · docs/features.md · evals/",
  },
  {
    title: "3. Make it yours",
    text: "Add a critic, add a feature, change a pricing tier, or run the VC swarm on your own idea. Send a pull request or fork for your portfolio.",
    code: "src/api/app/vc_swarm.py · src/api/app/founder_os.py · src/api/console-ui/src/components/PitchSections.jsx",
  },
];

export function Pitch() {
  return (
    <section className="section pitch-band" id="pitch" aria-labelledby="pitch-title">
      <div className="shell">
        <div className="section-head" data-reveal>
          <span className="eyebrow">The pitch</span>
          <h2 id="pitch-title">Agents remember. Enterprises scale. Here is the business.</h2>
          <p>
            A YC-style read in 60 seconds: the problem, why now, the wedge, how money is made, and what is honestly
            not done yet. No traction theatre.
          </p>
        </div>
        <div className="pitch-one-liner card" data-reveal>
          <span className="plan-area">One line</span>
          <p>
            <strong>Ecosphere is the governed memory and trust layer for Azure AI agents.</strong> Agents remember each
            user across sessions, refuse secrets, prove quality with evals, and pass an audit inside the customer&apos;s
            own Azure tenant.
          </p>
        </div>
        <div className="pitch-grid">
          {PITCH_POINTS.map((point) => (
            <article key={point.label} className="feature pitch-point" data-reveal>
              <span className="eyebrow">{point.label}</span>
              <p>{point.text}</p>
            </article>
          ))}
        </div>
        <p className="pitch-links">
          <a className="text-link" href={FOUNDER_DOC} target="_blank" rel="noreferrer">
            Read the founder brief
          </a>
          <a className="text-link" href={PRICING_DOC} target="_blank" rel="noreferrer">
            Read the pricing and market notes
          </a>
        </p>
      </div>
    </section>
  );
}

export function Customers() {
  return (
    <section className="section" id="customers" aria-labelledby="customers-title">
      <div className="shell">
        <div className="section-head" data-reveal>
          <span className="eyebrow">Who it is for</span>
          <h2 id="customers-title">Four teams feel this pain first.</h2>
          <p>Each buyer has a different job, a different budget line, and a different proof they need to see.</p>
        </div>
        <div className="audience-grid">
          {CUSTOMERS.map((row) => (
            <article key={row.title} className="feature audience-card" data-reveal>
              <span className="pill pill-type">{row.tag}</span>
              <h3>{row.title}</h3>
              <p>
                <strong>Buyer:</strong> {row.who}
              </p>
              <p>
                <strong>Pain:</strong> {row.pain}
              </p>
              <p>
                <strong>What they get:</strong> {row.win}
              </p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

export function Pricing() {
  return (
    <section className="section" id="pricing" aria-labelledby="pricing-title">
      <div className="shell">
        <div className="section-head" data-reveal>
          <span className="eyebrow">Pricing</span>
          <h2 id="pricing-title">Open core today. Paid pilot, then a controls plane.</h2>
          <p>
            Proposed 2026 list pricing. It is a model, not a validated market price and not a quote. The MIT core stays
            free. Azure consumption is extra and paid to Microsoft from the customer&apos;s own subscription.
          </p>
        </div>
        <div className="pricing-grid">
          {PRICING_TIERS.map((tier) => (
            <article key={tier.name} className={"price-card card" + (tier.featured ? " is-featured" : "")} data-reveal>
              <div className="price-head">
                <span className="price-name">{tier.name}</span>
                {tier.featured && <span className="pill pill-ok">start here</span>}
              </div>
              <div className="price-value">
                {tier.price}
                <span>{tier.unit}</span>
              </div>
              <p className="price-best">{tier.bestFor}</p>
              <ul className="price-points">
                {tier.points.map((point) => (
                  <li key={point}>{point}</li>
                ))}
              </ul>
              <a className="btn ghost small" href={tier.href} target="_blank" rel="noreferrer">
                {tier.cta}
              </a>
            </article>
          ))}
        </div>
        <div className="pricing-notes card" data-reveal>
          <span className="plan-area">How the numbers are set</span>
          <ul>
            <li>
              <strong>Pilot → annual credit:</strong> the $5,000 pilot fee converts to credit on a Team or Enterprise
              plan. The pilot measures recall accuracy, turns, audit validity, and cost per 1,000 turns.
            </li>
            <li>
              <strong>Unit anchor:</strong> a 200-user pilot at $1,500/month is $18,000 annual contract value. The
              modeled cost of model tokens per 1,000 turns stays an assumption until a live Azure cost window is
              recorded.
            </li>
            <li>
              <strong>Why buyers pay:</strong> avoided build time for memory, audit, and evals; faster security review;
              lower incident risk; and a cost guard on model spend. The ROI brief in the VC swarm tab shows the formula.
            </li>
            <li>
              <strong>Honest status:</strong> zero paying customers today. These prices are a starting point for design
              partner conversations, not revenue.
            </li>
          </ul>
          <a className="text-link" href={PRICING_DOC} target="_blank" rel="noreferrer">
            Read the full pricing and market model
          </a>
        </div>
      </div>
    </section>
  );
}

export function LoopSection() {
  return (
    <section className="section" id="loop" aria-labelledby="loop-title">
      <div className="shell">
        <div className="section-head" data-reveal>
          <span className="eyebrow">Agent loop</span>
          <h2 id="loop-title">One bounded loop. Every step visible.</h2>
          <p>
            This is the real request path in the code, not a slide. The harness runs a fixed seven-step loop per
            message. A second loop hands one request across up to six agents with a hard hop limit.
          </p>
        </div>
        <ol className="loop-steps">
          {LOOP_STEPS.map((step) => (
            <li key={step.n} className="loop-step card" data-reveal>
              <span className="loop-num">{step.n}</span>
              <div>
                <strong>{step.title}</strong>
                <p>{step.text}</p>
              </div>
            </li>
          ))}
        </ol>
        <div className="loop-notes">
          <article className="feature" data-reveal>
            <span className="eyebrow">Multi-agent handoff loop</span>
            <h3>Policy → router → memory, context, planner → synthesizer</h3>
            <p>
              Each request is classified by the router, handled by the right workers, and joined by the synthesizer.
              The hop budget is 5. Every hop is saved as a checkpoint, every tool call passes an allow-list, and the
              whole run writes one audit event.
            </p>
          </article>
          <article className="feature" data-reveal>
            <span className="eyebrow">Tool-calling loop · roadmap</span>
            <h3>Multi-step tool loop is planned, not shipped</h3>
            <p>
              A general tool-calling loop with step limits, budget per run, and a human pause on write tools is roadmap
              item R14. It is not claimed as a shipped feature. The shipped MCP endpoint exposes eight tools today.
            </p>
            <a className="text-link" href={FUTURE_DOC} target="_blank" rel="noreferrer">
              Read the roadmap
            </a>
          </article>
        </div>
      </div>
    </section>
  );
}

export function ForkSection() {
  return (
    <section className="section" id="fork" aria-labelledby="fork-title">
      <div className="shell">
        <div className="section-head" data-reveal>
          <span className="eyebrow">For students and founders</span>
          <h2 id="fork-title">Fork it. Learn the whole agent stack. Pitch it on Monday.</h2>
          <p>
            This repo is built to be read, forked, and explained. Use it for a portfolio, a class project, a hackathon,
            or your first design-partner pitch.
          </p>
        </div>
        <div className="fork-grid">
          {FORK_STEPS.map((step) => (
            <article key={step.title} className="feature fork-card" data-reveal>
              <h3>{step.title}</h3>
              <p>{step.text}</p>
              <code className="fork-code">{step.code}</code>
            </article>
          ))}
        </div>
        <div className="ats card" data-reveal>
          <span className="plan-area">ATS-friendly keywords that are true here</span>
          <p className="hint">
            Resumes, LinkedIn profiles, and applications are often read by an applicant tracking system (ATS) first.
            These keywords map to real code in this repo. Claim only what you can run and explain in an interview.
          </p>
          <div className="stack-items ats-keywords" aria-label="ATS keywords from this project">
            {ATS_KEYWORDS.map((word) => (
              <span key={word} className="chip-static">
                {word}
              </span>
            ))}
          </div>
          <p className="ats-how">
            <strong>How to show it:</strong> write one sentence with a measured fact from the repo, such as
            &ldquo;built an agent runtime with a hash-chained audit and an eval gate that runs in CI&rdquo;, then link
            the file or pull request you touched. A recruiter can check it; an engineer will ask how the loop and audit
            chain work.
          </p>
        </div>
      </div>
    </section>
  );
}
