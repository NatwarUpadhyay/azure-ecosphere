# 8. Tamper-evident audit: per-tenant hash chain, no blockchain in the hot path

- Status: accepted (v1.1.0)
- Date: 2026-12-28

## Context

The v1.0.0 audit trail was a plain list: an edit left no trace. Regulated
buyers ask for audit records that show tampering (FedRAMP AU-9(3), EU AI Act
Article 12 logging, SEC 17a-4 / FINRA recordkeeping). "Blockchain + AI audit"
is a common marketing claim; the honest fit is narrower. A public chain only
proves that a digest existed at a time. A hash chain proves internal
consistency. WORM storage enforces retention. An external anchor detects a
full rewrite.

## Decision

1. **Per-tenant, per-user SHA-256 hash chain in the service.** Every audit
   event stores `prev_hash` and `hash`:
   `hash = SHA-256("ecosphere-audit-chain/v1\n" + prev_hash + "\n" + canonical_json(event))`.
   Canonical JSON uses sorted keys and no extra spaces. The first event for a
   scope chains from 64 zeros. Edit, reorder, or delete an event in the middle
   and verification reports the first bad index.
2. **Verification endpoint.** `GET /v1/memory/audit/verify` recomputes the
   chain from the stored events and returns `valid`, `checked`, `head`,
   `first_bad_index`, and the scope. The Memory & audit tab shows the status
   and a Verify button.
3. **Plans and approvals are in the chain.** `cloud.plan.created`,
   `cloud.plan.approved`, `cloud.plan.rejected`, and
   `cloud.plan.approval_denied` are ordinary audit events, so an approval
   receipt carries the current chain head.
4. **Say what it proves.** The response carries `anchored: false` and a note:
   the chain is internal. Anchor the head hash outside the service to detect a
   full rewrite.
5. **No public blockchain, no tokens, no on-chain data.** Not in the hot path.
   The optional anchor targets, in order of fit, are:
   - a blob container with a **locked** time-based immutability policy in a
     separate scope (the control auditors recognise);
   - **Azure Confidential Ledger** (`Microsoft.ConfidentialLedger/ledgers`,
     one collection per tenant, anchors only, 8 KiB per entry, roughly
     $90/month per ledger, 2 per subscription, replicated to the paired region
     with no single-region option) as a feature-flagged anchor store;
   - RFC 3161 timestamps or a SCITT transparency log if a buyer asks for
     third-party receipts.
6. **Limits, stated in docs.** The current store is the in-process audit list
   plus the log pipeline. Cosmos-backed durable audit and the anchor job are
   roadmap items (Phase 3). Events without a user id (for example the admin
   purge) are outside a user's chain.

## Consequences

- Any existing event format change breaks the chain by design; bump the
  domain string version when the event schema changes.
- The chain is per process in local mode and resets on restart; in Azure the
  durable store and the anchor job close that gap (not verified yet).
- Tests: chain verifies after real operations, detects edited content,
  reordering, missing hashes, and tampered approval events.

## Rejected alternatives

- **Public chain write per event.** Slow, costly, leaks metadata, and proves
  existence only.
- **HMAC-only sealing.** Anyone with the key can forge and re-seal.
- **Merkle tree now.** Not needed for a linear per-tenant log; it is the right
  upgrade when one daily anchor covers many tenants.
