"""Entry point for the scheduled purge job.

Run it as a Container Apps Job (``python -m app.purge_job``). It calls
``POST /v1/admin/purge`` on a running Ecosphere API and exits non-zero when the
call fails, so the job run is marked as failed.

Environment:
- ECOSPHERE_API_URL: base URL of the API, for example
  https://ecosphere-api-xxxx.azurecontainerapps.io
- ECOSPHERE_ADMIN_TOKEN: the same value as the API's admin token.
- ECOSPHERE_PURGE_RETENTION_DAYS: optional retention window in days.
- ECOSPHERE_PURGE_TENANT_ID: optional single tenant to purge.

Exit code 0 when the API returns 2xx, 1 otherwise.
"""

from __future__ import annotations

import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping

__all__ = ["build_url", "main"]


def build_url(
    base_url: str,
    retention_days: str | None = None,
    tenant_id: str | None = None,
) -> str:
    """Return the purge endpoint URL with the optional query filters."""
    url = base_url.rstrip("/") + "/v1/admin/purge"
    query = {}
    if retention_days:
        query["retention_days"] = retention_days
    if tenant_id:
        query["tenant_id"] = tenant_id
    if query:
        url += "?" + urllib.parse.urlencode(query)
    return url


def main(
    environ: Mapping[str, str] | None = None,
    opener: Callable[..., object] = urllib.request.urlopen,
) -> int:
    """Call the admin purge endpoint once. Return 0 on success, 1 on failure."""
    env = os.environ if environ is None else environ
    base_url = env.get("ECOSPHERE_API_URL", "").strip()
    token = env.get("ECOSPHERE_ADMIN_TOKEN", "").strip()
    if not base_url or not token:
        print(
            "purge job: ECOSPHERE_API_URL and ECOSPHERE_ADMIN_TOKEN are required",
            file=sys.stderr,
        )
        return 1

    url = build_url(
        base_url,
        env.get("ECOSPHERE_PURGE_RETENTION_DAYS") or None,
        env.get("ECOSPHERE_PURGE_TENANT_ID") or None,
    )
    request = urllib.request.Request(
        url,
        method="POST",
        headers={"X-Ecosphere-Admin-Token": token},
    )
    try:
        with opener(request, timeout=60) as response:
            status = int(getattr(response, "status", 200))
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace") if error.fp else ""
        print(f"purge job: HTTP {error.code} {body}".rstrip(), file=sys.stderr)
        return 1
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        print(f"purge job: request failed: {error}", file=sys.stderr)
        return 1

    print(f"purge job: HTTP {status} {body}".rstrip())
    return 0 if 200 <= status < 300 else 1


if __name__ == "__main__":
    raise SystemExit(main())
