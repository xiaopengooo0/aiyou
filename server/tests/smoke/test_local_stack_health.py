from __future__ import annotations

import os

import httpx
import pytest


@pytest.mark.smoke
def test_local_server_and_web() -> None:
    if os.getenv("RUN_LOCAL_SMOKE") != "1":
        pytest.skip("set RUN_LOCAL_SMOKE=1 after starting the local Server and Web")

    # The smoke test targets local development processes. Do not let a
    # workstation-level HTTP proxy intercept localhost requests.
    with httpx.Client(trust_env=False, timeout=10) as client:
        live = client.get("http://localhost:8000/health/live")
        ready = client.get("http://localhost:8000/health/ready")
        web = client.get("http://localhost:5173/")

    assert live.status_code == 200
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert web.status_code == 200
