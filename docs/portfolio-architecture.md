# Portfolio high-level architecture

One high-level design (HLD) view for each of the six public repos. Each view is
drawn from the code in that repo at the time of this review. Boxes marked
"local" or "simulated" do not call a live cloud service. The sibling repos do
not call each other; they share patterns, not a runtime.

Related: [Portfolio swarm](portfolio-swarm.md) · [Portfolio gate](../scripts/check_portfolio.py) · [Architecture index](architecture.md)

## 1. Portfolio map

How the six repos relate as a learning and reference portfolio. Arrows mean
"same reader or same pattern", not a runtime call.

```mermaid
flowchart LR
  subgraph Portfolio[Public portfolio repos]
    ECO[Ecosphere: governed agent memory and operations]
    RISK[Delivery Risk Engine: deterministic risk score]
    ENG[Agentic AI Engineer Framework: agent and repo analysis tools]
    REPO[Local Repo Explainer: repo understanding jobs]
    PMO[AutoPMO: deterministic migration planning]
    BP[Agentic Infrastructure Blueprint: safe Azure CLI policy and HITL]
  end
  ECO -. shared patterns .-> BP
  ECO -. shared patterns .-> REPO
  RISK -. shared patterns .-> PMO
  ENG -. shared patterns .-> BP
  RISK -. deterministic scoring .-> PMO
```

## 2. Ecosphere

FastAPI service, React console, and Azure Bicep templates. Local mode uses
in-memory stores. Azure services are reference templates and are not verified
live in this review.

```mermaid
flowchart TB
  subgraph Client[Client and operator surface]
    Console[React console: 9 tabs]
    AgentClient[Python and TypeScript starter clients]
    MCPClient[MCP client]
    A2AClient[A2A-shaped client]
  end
  subgraph API[FastAPI service]
    Routes[42 REST paths]
    Harness[Turn harness and rule extractor]
    Team[Six-agent bounded team run]
    Planner[Intent-to-cloud planner]
    Swarms[60-agent architecture swarm and VC swarm]
    Ops[Idempotency, webhooks, agent tokens, SSE trace, OTLP export]
    Audit[Hash-chained audit and telemetry counters]
  end
  subgraph Data[Stores]
    Memory[Memory store: in-memory by default]
    Plans[Plan, approval, and checkpoint records]
  end
  subgraph Azure[Azure reference templates: not verified live]
    Bicep[Container Apps, Cosmos DB, AI Search, Key Vault, Monitor]
  end
  Console --> Routes
  AgentClient --> Routes
  MCPClient --> Routes
  A2AClient --> Routes
  Routes --> Harness --> Memory
  Routes --> Team --> Memory
  Routes --> Planner --> Plans
  Routes --> Swarms --> Audit
  Routes --> Ops --> Audit
  Harness --> Audit
  Team --> Audit
  Data -. deployable via Bicep .-> Azure
```

## 3. Delivery Risk Engine

Deterministic scoring service with no LLM and no external service. One HTML
form, a FastAPI API, and a command-line entry point share the same scoring
library.

```mermaid
flowchart LR
  subgraph Inputs[Inputs]
    Form[Single-page HTML form]
    API[FastAPI routes: api.py]
    CLI[python -m risk_engine]
  end
  subgraph Core[Core library]
    Score[scoring.py: weighted risk index, verdict, mitigations]
    Report[report.py: Markdown report]
  end
  Form --> API --> Score
  API --> Report --> API
  CLI --> Score
  CLI --> Report
  Score --> Out[Risk index, verdict, mitigations, success estimate]
  Azure[Bicep template for Azure Container Apps] -. deployment reference only .-> API
```

## 4. Agentic AI Engineer Framework

Gradio app with pure service modules. Cloud calls go to OpenRouter, and Azure
AI calls go to Azure endpoints only when keys are set. No local model or GPU
is needed.

```mermaid
flowchart TB
  subgraph UI[Gradio app.py]
    Home[Home]
    RepoTab[Repo analyzer tab]
    AgentTab[ReAct and multi-agent tab]
    NLPTab[NLP, translation, vision, search, safety tabs]
    Toolkit[Claude toolkit tab]
  end
  subgraph Services[services package]
    OR[openrouter_service: chat, simple prompt, model list]
    Agentic[agentic_service: memory, tools, ReAct, planner, roles]
    Repo[repo_analyzer_service: ZIP parse and analysis]
    Safety[content_safety_service: Azure Content Safety]
    AzureSvc[openai, language, translator, vision, search services]
  end
  subgraph External[External services: need user keys]
    OpenRouter[OpenRouter API]
    AzureAI[Azure AI endpoints]
  end
  Home --> Toolkit
  RepoTab --> Repo --> OR
  AgentTab --> Agentic --> OR
  NLPTab --> Safety --> AzureAI
  NLPTab --> AzureSvc --> AzureAI
  OR --> OpenRouter
  Agentic -. JSON memory file in data .-> Agentic
```

## 5. Local Repo Explainer

FastAPI backend with SQLModel job records, a Celery worker that falls back to
synchronous execution, parser modules for several languages, and a Next.js
frontend. The LLM is local and optional.

```mermaid
flowchart LR
  subgraph Front[Next.js frontend]
    Page[Upload, job progress, results, chat]
  end
  subgraph Backend[FastAPI backend]
    API[jobs, models, chat, health routes]
    DB[(SQLModel database)]
    Worker[Celery task or synchronous fallback]
    Parsers[Language parsers and code analyzer]
  end
  subgraph Model[Model layer]
    LLM[Local LLM service]
  end
  Page --> API --> DB
  API -->|enqueue, fallback to run| Worker
  Worker --> Parsers
  Worker --> LLM
  Worker --> DB
  Page -->|chat with context| API
```

## 6. AutoPMO

Deterministic migration planning and risk API, an optional Redis store that
falls back to memory, a Go CLI, and an experimental LangChain agent folder that
is not on the API path.

```mermaid
flowchart TB
  subgraph Clients[Clients]
    GoCLI[Go CLI: cli/pmo]
    HTTPClient[API clients]
  end
  subgraph API[FastAPI api/main.py]
    Projects[Projects CRUD and plan and risk routes]
    Agents[Deterministic agent execute route]
    Predict[Risk predictor model route]
  end
  subgraph Core[Pure logic]
    Engine[api/engine.py: WBS, risk score, risk register]
  end
  subgraph Store[Storage]
    Redis[(Redis when REDIS_URL works)]
    Memory[(In-memory fallback)]
  end
  subgraph Experimental[Experimental, not on API path]
    LangChain[agents: planning, risk, orchestrator]
  end
  GoCLI --> HTTPClient --> API
  Projects --> Engine
  Agents --> Engine
  Predict --> Engine
  Projects --> Redis
  Projects --> Memory
  Experimental -. optional design reference .-> Engine
  Azure[Bicep and Kubernetes manifests] -. deployment reference only .-> API
```

## 7. Agentic Infrastructure Blueprint

A learning scaffold: a command policy module, an LLM orchestrator that calls
Azure CLI in simulation, a React human-in-the-loop approval page, skills
documents, and a Java webhook scaffold.

```mermaid
flowchart LR
  subgraph UI[React control plane]
    Approval[HITL approval page]
  end
  subgraph Agent[Python agent scaffold]
    Loop[agent.py: LLM proposes az argument list]
    Policy[policy.py: validate and classify command]
    Exec[Azure CLI execution: simulated]
  end
  subgraph Learning[Declarative context]
    AGENTS[AGENTS.md and instructions]
    Skills[Skills: azure CLI, Neo4j, webhook]
  end
  subgraph External[External references: not run in CI]
    Neo4j[(Neo4j graph database)]
    ITSM[Java ITSM webhook mock]
    OpenRouter[OpenRouter LLM]
  end
  Approval -->|approve or reject| Exec
  Loop -->|proposed arguments| Policy
  Policy -->|allow| Exec
  Policy -->|approve: needs human| Approval
  Policy -->|reject| Loop
  Loop -. optional state query .-> Neo4j
  Loop -. calls .-> OpenRouter
  Exec -. simulated failure alert .-> ITSM
  AGENTS --> Loop
  Skills --> Loop
```
