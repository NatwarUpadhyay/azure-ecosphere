# Security policy

Ecosphere stores user memory. Treat it as sensitive data, even when the content
rules refuse secrets.

## Report a vulnerability

Do not open a public issue for a security problem. Use the repository's
**Security → Report a vulnerability** (GitHub private vulnerability reporting).
Include the affected path or endpoint, the steps to reproduce, and the impact.
We aim to reply within 3 business days and will credit reporters who want it.

## Supported versions

| Version | Supported |
| --- | --- |
| `2.0.x` | ✅ — current release, security and bug fixes |
| `1.9.x` | ✅ — security and bug fixes only |
| `1.8.x` | ✅ — security and bug fixes only |
| `1.7.x` | ✅ — security and bug fixes only |
| `1.5.x` | ✅ — security and bug fixes only |
| `1.4.x` | ✅ — security and bug fixes only |
| `1.3.x` | ✅ — security and bug fixes only |
| `1.2.x` | ✅ — security and bug fixes only |
| `1.1.x` | ✅ — security and bug fixes only |
| `1.0.x` | ✅ — security and bug fixes only |
| `main` (latest) | ✅ — development |
| Earlier commits | ❌ — fork or update to `2.0.x` |

## Built-in protections

- **Secret refusal:** content that looks like a password, API key, bearer token,
  or AWS access key returns `422` and is never stored. It is audited.
- **Identity from headers only:** tenant and user come from
  `X-Ecosphere-Tenant` and `X-Ecosphere-User`. Put a gateway (API Management or
  Front Door) in front to validate the token and inject these headers. Do not
  expose the API directly to the internet.
- **Tenant isolation:** every store query is scoped by tenant and user. Cosmos
  DB partitions by `/tenant_id`.
- **Keyless Azure access:** managed identity for Cosmos DB, Key Vault, Storage,
  Foundry (chat and embeddings), and Azure AI Search. Local auth is disabled on
  the data services. Do not set `ECOSPHERE_FOUNDRY_API_KEY` or
  `ECOSPHERE_KNOWLEDGE_API_KEY` in Azure.
- **Prompt-injection guard:** the model prompt treats remembered facts as data
  and tells the model to ignore instructions inside them.
- **Audit:** every remember, recall, forget, refusal, export, quota block,
  consolidation, review, knowledge query, purge, plan, and plan approval is
  logged with tenant and user, in a per-tenant SHA-256 hash chain
  (`GET /v1/memory/audit/verify`). The chain is internal; anchor the head hash
  externally for a full-rewrite defence (docs/adr/0008-hash-chained-audit.md).
- **Planner input is untrusted:** secret-like text returns `422`; injection
  phrases return `422`; a plan never deploys and needs a second user to
  approve it.
- **Context preview:** read-only (no model call, no memory write), audited as
  `memory.context.preview`, and secret-like messages return `422`.
- **Multi-agent team:** the policy agent refuses secret-like content before any worker runs; the planner agent refuses injection phrases and creates no plan. No agent deploys. Each run is audited as `agents.run`.
- **MCP configs in this repo carry placeholder headers only** (`contoso` /
  `u_482`). Never put a real user id, token, or key in a shared client config.
  In Azure, the gateway injects both headers from a validated token.
- **Private network (optional):** `deployPrivateNetwork = true` with
  `allowPublicDataAccess = false` closes the public data path.

## Operator responsibilities

- Keep `/metrics`, `/v1/memory/export`, and `/v1/admin/purge` away from the
  public internet.
- Protect the Cosmos DB, Key Vault, Storage, Foundry, and Search endpoints with
  private endpoints for production.
- Rotate any test API key and never commit `.env` files or credentials.
- Set `ECOSPHERE_DAILY_TURN_LIMIT` and `ECOSPHERE_MAX_ITEMS_PER_USER` to limit
  abuse and cost.
- A `forget` request marks items `deleted` and hides them from recall. The
  record stays for audit and export until the hard purge job removes it. Set
  `ECOSPHERE_ADMIN_TOKEN` and call `POST /v1/admin/purge` on a schedule (see
  [docs/enterprise-baseline.md](docs/enterprise-baseline.md)). Without the
  token the endpoint is disabled (`503`).
- Never put the admin token in a URL or a log. Send it in the
  `X-Ecosphere-Admin-Token` header.
