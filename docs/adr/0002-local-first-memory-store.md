# ADR 0002 — Local-first memory store behind a MemoryStore interface

Status: accepted
Date: 25 December 2026

## Context

The memory logic (supersede, TTL, forget, scoring, consolidation) must be easy
to test, review, and demo without an Azure subscription. The same logic must
run on Azure Cosmos DB.

## Decision

- All memory logic lives in `MemoryService`.
- Storage sits behind the `MemoryStore` protocol in `src/api/app/store.py`.
- `InMemoryStore` is the default (`ECOSPHERE_STORE=memory`).
- `CosmosMemoryStore` (`ECOSPHERE_STORE=cosmos`) uses managed identity and a
  container with partition key `/tenant_id`.
- Foundry Agent Service memory stores plug in behind the same interface in a
  later phase.

## Consequences

- Tests and the eval gate run in CI with no Azure cost or credentials.
- The Azure adapter is small and easy to audit.
- One risk: Cosmos DB query behavior (partitioning, consistency) is not
  exercised locally. Mitigation: a Cosmos integration test runs in staging in
  Phase 2.
