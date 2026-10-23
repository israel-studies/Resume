"""
The live isolated evaluation script must refuse the configured app database.

These tests only exercise the guard. They do not create_app, connect to a
database, or call live AI services.
"""

import pytest

from scripts.live_isolated_e2e_evaluation import (
    assert_isolated_database,
    refuse,
    require_explicit_isolated_target,
)


def test_script_refuses_without_explicit_opt_in(monkeypatch):
    monkeypatch.delenv("ALLOW_LIVE_ISOLATED_E2E", raising=False)
    monkeypatch.setenv(
        "LIVE_ISOLATED_DATABASE_URL",
        "postgresql://user:pass@127.0.0.1:5432/isolated",
    )
    monkeypatch.setenv("DATABASE_URL", "postgresql://postgres:secret@db.supabase.co:5432/postgres")
    with pytest.raises(SystemExit) as exc:
        require_explicit_isolated_target()
    assert exc.value.code == 2
    assert os_database_url_unchanged(monkeypatch)


def test_script_refuses_configured_supabase_url(monkeypatch):
    monkeypatch.setenv("ALLOW_LIVE_ISOLATED_E2E", "1")
    monkeypatch.delenv("LIVE_ISOLATED_DATABASE_URL", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://postgres:secret@db.supabase.co:5432/postgres")
    with pytest.raises(SystemExit) as exc:
        require_explicit_isolated_target()
    assert exc.value.code == 2


def test_script_refuses_isolated_url_that_is_supabase(monkeypatch):
    monkeypatch.setenv("ALLOW_LIVE_ISOLATED_E2E", "1")
    monkeypatch.setenv(
        "LIVE_ISOLATED_DATABASE_URL",
        "postgresql://postgres:secret@db.supabase.co:5432/postgres",
    )
    with pytest.raises(SystemExit) as exc:
        require_explicit_isolated_target()
    assert exc.value.code == 2


def test_script_forces_isolated_url_before_create_app(monkeypatch):
    isolated = "postgresql://user:pass@127.0.0.1:5432/isolated"
    monkeypatch.setenv("ALLOW_LIVE_ISOLATED_E2E", "1")
    monkeypatch.setenv("LIVE_ISOLATED_DATABASE_URL", isolated)
    monkeypatch.setenv("DATABASE_URL", "postgresql://postgres:secret@db.supabase.co:5432/postgres")
    assert require_explicit_isolated_target() == isolated
    import os

    assert os.environ["DATABASE_URL"] == isolated


def test_assert_isolated_database_rejects_supabase():
    with pytest.raises(RuntimeError, match="must not point at Supabase"):
        assert_isolated_database("postgresql://postgres:secret@xyz.supabase.co:5432/postgres")


def test_refuse_exits_without_returning():
    with pytest.raises(SystemExit) as exc:
        refuse("no configured database")
    assert exc.value.code == 2


def os_database_url_unchanged(monkeypatch):
    import os

    return os.environ.get("DATABASE_URL", "").endswith("supabase.co:5432/postgres")
