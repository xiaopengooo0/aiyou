from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.config import Settings


def test_production_rejects_debug_and_default_secret() -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            DEBUG=True,
            JWT_SECRET_KEY="change-me-in-production",
        )


def test_production_accepts_secure_runtime_defaults() -> None:
    settings = Settings(
        _env_file=None,
        ENVIRONMENT="production",
        DEBUG=False,
        JWT_SECRET_KEY="x" * 32,
    )

    assert settings.ENVIRONMENT == "production"
