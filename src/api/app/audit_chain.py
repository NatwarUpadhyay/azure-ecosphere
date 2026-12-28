"""Tamper-evident hash chain for audit events.

Each audit event stores ``prev_hash`` and ``hash``: the SHA-256 of a domain
separator, the previous hash for the same tenant and user, and the canonical
JSON of the event. Edit, reorder, or delete an event in the middle of the
trail and verification fails at the first bad index.

This is a hash chain, not a blockchain. It proves that the chain is internally
consistent. It cannot stop someone who can rewrite the whole store on every
replica. For that, anchor the head hash outside the service: WORM storage,
Azure Confidential Ledger, or a signed daily digest. See
docs/adr/0008-hash-chained-audit.md for the boundary and the options.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

GENESIS = "0" * 64
DOMAIN = "ecosphere-audit-chain/v1"
CHAIN_FIELDS = ("hash", "prev_hash")
ANCHOR_NOTE = (
    "The chain is recomputed from the stored audit events. Anchor the head "
    "hash in WORM storage or Azure Confidential Ledger to detect a full "
    "rewrite. That anchor is not included in this release."
)


def canonical_json(value: Any) -> str:
    """Stable JSON: sorted keys, no extra spaces, UTF-8 text kept as is."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def event_core(event: dict[str, Any]) -> dict[str, Any]:
    """The hashed part of an event: everything except the chain fields."""
    return {key: value for key, value in event.items() if key not in CHAIN_FIELDS}


def compute_hash(prev_hash: str, event: dict[str, Any]) -> str:
    """Hash one event with the previous hash for the same scope."""
    payload = f"{DOMAIN}\n{prev_hash}\n{canonical_json(event_core(event))}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def verify_chain(events: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify one scope's chain in append order.

    Returns ``valid``, the count of good events, the head hash, and the index
    of the first bad event (``None`` when the chain is valid).
    """
    prev = GENESIS
    checked = 0
    first_bad: int | None = None
    for index, event in enumerate(events):
        expected = compute_hash(prev, event)
        if event.get("prev_hash") != prev or event.get("hash") != expected:
            first_bad = index
            break
        prev = event["hash"]
        checked += 1
    head = prev if (checked > 0) else None
    if checked == 0 and events:
        head = None
    return {
        "valid": first_bad is None,
        "checked": checked,
        "events": len(events),
        "head": head,
        "first_bad_index": first_bad,
        "algorithm": "sha256",
        "domain": DOMAIN,
        "anchored": False,
        "note": ANCHOR_NOTE,
    }
