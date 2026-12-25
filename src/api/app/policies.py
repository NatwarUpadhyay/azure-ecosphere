"""Retention policy defaults.

Keep these values in sync with memory/policies/retention.yaml, which is the
human-readable policy document. The service reads the values from here so the
runtime has no YAML dependency.
"""

from .models import MemoryType

DEFAULT_TTL_DAYS: dict[MemoryType, int | None] = {
    MemoryType.session: 1,
    MemoryType.profile: 180,
    MemoryType.episode: 30,
    # Procedures do not expire. They are reviewed and versioned instead.
    MemoryType.procedure: None,
}


def default_ttl_days(memory_type: MemoryType) -> int | None:
    """Return the default time-to-live in days for a memory type."""
    return DEFAULT_TTL_DAYS[memory_type]
