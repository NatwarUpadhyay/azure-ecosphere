# 0006 — MCP endpoint for AI tools

- **Status:** Accepted
- **Date:** 2026-12-25
- **Update (2026-12-28):** two tools were added after this decision: `query_knowledge` and `review_memory`. The endpoint now serves seven tools.

## Context

Founders and developers use AI tools such as Claude Desktop, Cursor, and VS
Code every day. Product Hunt memory products (for example OpenMemory MCP) win
users by plugging memory into those tools through the Model Context Protocol
(MCP). Ecosphere already has a REST API and a console. It did not have an MCP
surface.

## Decision

Add one stateless MCP endpoint at `POST /mcp`:

- JSON-RPC 2.0 over HTTP (MCP Streamable HTTP transport) with plain JSON
  responses. No new dependency.
- Methods: `initialize`, `notifications/initialized`, `ping`, `tools/list`,
  `tools/call`.
- Tools: `remember`, `recall`, `forget`, `list_memories`, `chat_turn`.
- Identity comes from the existing gateway headers `X-Ecosphere-Tenant` and
  `X-Ecosphere-User`. No session state and no new auth path.
- Every tool call calls `MemoryService` (or `run_turn`). Audit events, secret
  refusal, supersede, TTL, and quotas apply without a second code path.
- A failed tool (secret content, quota, bad arguments, unknown selector) returns
  a tool result with `isError: true` and a short message, so the model can read
  it and explain it to the user.

## Alternatives considered

- **Use the official `mcp` Python SDK.** It pulls a dependency tree into a
  small API image for a protocol we can serve in about 300 lines. Reconsider if
  the SDK adds value for resources, prompts, or server-sent events.
- **Server-sent events (SSE) transport.** Streamable HTTP clients accept a
  plain JSON response for single results. SSE adds connection state for no gain
  here.
- **A separate MCP service.** More infrastructure, more secrets, one more
  thing to govern. The API is already the one place where memory rules live.

## Consequences

- Any MCP client can use Ecosphere memory with a URL and two headers.
- `/mcp` must be protected at the gateway in Azure, like the REST paths.
- Tool names and schemas are a public contract. Add tools, do not rename them.
- The endpoint is tested with HTTP calls locally. A live run inside Claude
  Desktop or Cursor is not verified yet.
