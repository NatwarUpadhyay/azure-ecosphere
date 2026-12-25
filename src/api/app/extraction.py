"""Rule-based memory extraction from one chat message.

This is the local MVP extractor. It turns a plain user message into memory
intents: remember (profile or procedure) and forget. It needs no model, so the
demo is deterministic and cheap. A model-based extractor can replace it later
behind the same `extract()` interface.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .models import MemoryType

# Slot names -> words that point at the slot. Order matters: the first slot
# with a match becomes the key. Keep this list small and predictable.
SLOT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "currency": ("currency", "eur", "usd", "gbp", "inr", "euro", "dollar", "rupee"),
    "language": ("language", "english", "french", "german", "hindi", "spanish"),
    "timezone": ("timezone", "time zone", "utc", "ist", "cet", "pst"),
    "city": ("live in", "based in", "city", "timezone city"),
    "answer_style": ("short answer", "short answers", "concise", "brief", "detailed", "bullet"),
    "tone": ("formal", "casual", "friendly", "polite"),
}

_REMEMBER_EXPLICIT = re.compile(r"(?i)^\s*(?:please\s+)?remember(?:\s+that|\s+this)?[\s:,]+(.+)$")
_REMEMBER_PROCEDURE = re.compile(r"(?i)^\s*(?:remember\s+)?procedure\s*[:\-]\s*(.+)$")
_PREFERENCE = re.compile(
    r"(?i)\b(?:i|we)\s+(?:prefer|like|love|want|use|always\s+use|usually\s+use|"
    r"usually|always|am based in|live in|work in)\b"
)
_MY_IS = re.compile(r"(?i)\bmy\s+[\w\s]{1,30}?\s+is\b")
_FROM_NOW = re.compile(r"(?i)\bfrom now on\b")
_TO_STEP = re.compile(r"(?i)^\s*to\s+.+?,\s*.+")
_FORGET = re.compile(r"(?i)^\s*(?:please\s+)?(?:forget|delete|remove)\b(.*)$")

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOP = frozenset({"a", "an", "the", "to", "of", "for", "and", "or", "in", "on", "my", "me", "that", "this", "please", "with"})


@dataclass(frozen=True)
class MemoryIntent:
    """One thing to do with memory because of a user message."""

    kind: str  # "remember" | "forget"
    type: MemoryType | None = None
    key: str | None = None
    content: str = ""  # for forget: "*" means everything
    reason: str = ""


def guess_slot(text: str) -> str | None:
    """Return the best key slot for text, or None."""
    lowered = text.lower()
    best: tuple[int, str] | None = None
    for slot, keywords in SLOT_KEYWORDS.items():
        for word in keywords:
            position = lowered.find(word)
            if position >= 0 and (best is None or position < best[0]):
                best = (position, slot)
    return best[1] if best else None


def slug_key(text: str, max_words: int = 3) -> str | None:
    """Make a short key like 'review_pull_request' from free text."""
    tokens = [t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOP and len(t) > 1]
    if not tokens:
        return None
    return "_".join(tokens[:max_words])[:64]


def extract(message: str) -> list[MemoryIntent]:
    """Turn one user message into memory intents. Empty list = nothing durable."""
    text = (message or "").strip()
    if not text:
        return []

    forget = _FORGET.match(text)
    if forget:
        rest = forget.group(1).strip()
        if re.search(r"(?i)\b(everything|all)\b", rest):
            return [MemoryIntent("forget", content="*", reason="forget everything")]
        key = guess_slot(rest)
        return [MemoryIntent("forget", key=key, content=rest, reason="forget request")]

    procedure = _REMEMBER_PROCEDURE.match(text)
    if procedure:
        content = procedure.group(1).strip()
        return [
            MemoryIntent("remember", MemoryType.procedure, slug_key(content), content, "explicit procedure")
        ]

    if _TO_STEP.match(text):
        content = text
        return [MemoryIntent("remember", MemoryType.procedure, slug_key(content), content, "how-to wording")]

    explicit = _REMEMBER_EXPLICIT.match(text)
    if explicit:
        content = explicit.group(1).strip()
        return [
            MemoryIntent("remember", MemoryType.profile, guess_slot(content), content, "explicit remember")
        ]

    # Questions ask about memory; they do not create it.
    if text.endswith("?"):
        return []

    if _PREFERENCE.search(text) or _MY_IS.search(text) or _FROM_NOW.search(text):
        return [MemoryIntent("remember", MemoryType.profile, guess_slot(text), text, "preference or fact")]

    return []
