"""Tests for the scheduled purge job client (app.purge_job)."""

from __future__ import annotations

import io
import urllib.error

from app.purge_job import build_url, main

ENV = {
    "ECOSPHERE_API_URL": "https://ecosphere-api.example.azurecontainerapps.io/",
    "ECOSPHERE_ADMIN_TOKEN": "s3cret",
}


class FakeResponse(io.BytesIO):
    def __init__(self, body: bytes = b'{"purged": 2}', status: int = 200):
        super().__init__(body)
        self.status = status

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False


def test_build_url_without_filters():
    assert build_url("https://api.example/") == "https://api.example/v1/admin/purge"


def test_build_url_with_filters():
    url = build_url("https://api.example", retention_days="7", tenant_id="contoso")
    assert url == "https://api.example/v1/admin/purge?retention_days=7&tenant_id=contoso"


def test_main_posts_with_admin_token_and_returns_0(capsys):
    seen = {}

    def opener(request, timeout=None):
        seen["url"] = request.full_url
        seen["method"] = request.get_method()
        seen["token"] = request.get_header("X-ecosphere-admin-token")
        seen["timeout"] = timeout
        return FakeResponse()

    code = main({**ENV, "ECOSPHERE_PURGE_RETENTION_DAYS": "30"}, opener=opener)
    assert code == 0
    assert seen["url"] == ENV["ECOSPHERE_API_URL"].rstrip("/") + "/v1/admin/purge?retention_days=30"
    assert seen["method"] == "POST"
    assert seen["token"] == "s3cret"
    assert "purged" in capsys.readouterr().out


def test_main_requires_url_and_token():
    calls = []
    code = main({"ECOSPHERE_API_URL": "https://api.example"}, opener=lambda *a, **k: calls.append(1))
    assert code == 1
    assert calls == []


def test_main_returns_1_on_http_error():
    def opener(request, timeout=None):
        raise urllib.error.HTTPError(
            request.full_url, 401, "Unauthorized", {}, io.BytesIO(b'{"detail":"bad token"}')
        )

    assert main(ENV, opener=opener) == 1


def test_main_returns_1_on_network_error():
    def opener(request, timeout=None):
        raise urllib.error.URLError("connection refused")

    assert main(ENV, opener=opener) == 1


def test_purge_job_runs_as_a_module_and_fails_without_configuration():
    import os
    import subprocess
    import sys
    from pathlib import Path

    env = {key: value for key, value in os.environ.items() if not key.startswith("ECOSPHERE_")}
    result = subprocess.run(
        [sys.executable, "-m", "app.purge_job"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 1
    assert "ECOSPHERE_API_URL and ECOSPHERE_ADMIN_TOKEN are required" in result.stderr
