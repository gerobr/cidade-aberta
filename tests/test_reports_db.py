"""Unit tests for db/reports.py with a mocked Supabase client.

These tests exercise input validation, the resize_photo helper, and the
fluent-builder call patterns we issue against `client.table(...)`. They
do NOT hit a real Supabase project.
"""

from __future__ import annotations

import io
from typing import Any
from unittest.mock import MagicMock

import pytest
from PIL import Image

from cidade_aberta.db import reports as r


# ─── Stub builder ──────────────────────────────────────────────────────────────
class _FluentStub:
    """Mimics the supabase-py query builder. Captures the final call chain."""

    def __init__(self, returns: Any = None) -> None:
        self._returns = returns if returns is not None else MagicMock(data=[], count=0)
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def __getattr__(self, name: str):
        def fn(*args: Any, **kwargs: Any) -> _FluentStub:
            self.calls.append((name, args, kwargs))
            return self

        return fn

    def execute(self) -> Any:
        self.calls.append(("execute", (), {}))
        return self._returns


def _stub_client(table_returns: dict[str, Any] | None = None) -> MagicMock:
    """Return a MagicMock whose `.table(name)` yields a fresh _FluentStub."""
    table_returns = table_returns or {}
    client = MagicMock()
    stubs: dict[str, _FluentStub] = {}

    def _table(name: str) -> _FluentStub:
        stubs[name] = _FluentStub(table_returns.get(name))
        return stubs[name]

    client.table.side_effect = _table
    client._stubs = stubs  # type: ignore[attr-defined]
    return client


# ─── Tests ─────────────────────────────────────────────────────────────────────
def test_resize_photo_strips_exif_and_resizes() -> None:
    img = Image.new("RGB", (3000, 2000), color=(120, 130, 140))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95)
    raw = buf.getvalue()

    out = r.resize_photo(raw)

    assert isinstance(out, bytes)
    assert len(out) < len(raw)
    re_opened = Image.open(io.BytesIO(out))
    assert max(re_opened.size) <= r.PHOTO_MAX_DIM
    assert re_opened.format == "JPEG"


def test_create_report_rejects_unknown_category() -> None:
    payload = r.NewReport(
        user_id="u1",
        reporter_display_name="Maria",
        lat=-15.79,
        lng=-47.88,
        category="nao_existe",
        title="Buraco",
        description="Buraco grande na ciclovia",
    )
    with pytest.raises(ValueError, match="unknown category"):
        r.create_report(MagicMock(), payload)


def test_create_report_rejects_invalid_coords() -> None:
    payload = r.NewReport(
        user_id="u1",
        reporter_display_name="Maria",
        lat=200.0,
        lng=0.0,
        category="buraco",
        title="Buraco",
        description="Buraco grande na ciclovia",
    )
    with pytest.raises(ValueError, match="invalid lat/lng"):
        r.create_report(MagicMock(), payload)


def test_create_report_happy_path() -> None:
    inserted = {"id": "r1", "title": "Buraco"}
    client = _stub_client({"reports": MagicMock(data=[inserted], count=1)})

    payload = r.NewReport(
        user_id="u1",
        reporter_display_name="Maria",
        lat=-15.79,
        lng=-47.88,
        category="buraco",
        title="Buraco fundo",
        description="Buraco fundo na ciclovia, há semanas.",
    )
    out = r.create_report(client, payload)
    assert out == inserted

    calls = [c[0] for c in client._stubs["reports"].calls]
    assert calls[0] == "insert"
    assert calls[-1] == "execute"


def test_list_reports_applies_filters() -> None:
    client = _stub_client({"reports": MagicMock(data=[], count=0)})
    r.list_reports(client, category="ciclovia", status="aberto", limit=42)

    stub = client._stubs["reports"]
    seen = {c[0] for c in stub.calls}
    assert {"select", "order", "limit", "eq", "execute"} <= seen
    eq_calls = [c[1] for c in stub.calls if c[0] == "eq"]
    assert ("category", "ciclovia") in eq_calls
    assert ("status", "aberto") in eq_calls


def test_toggle_upvote_inserts_when_absent() -> None:
    # First call (existence check) returns empty; second call inserts.
    select_response = MagicMock(data=[])
    insert_response = MagicMock(data=[{"id": "e1"}])

    # We need to reset the stub between the .select chain and the .insert chain.
    client = MagicMock()
    stub_1 = _FluentStub(select_response)
    stub_2 = _FluentStub(insert_response)
    client.table.side_effect = [stub_1, stub_2]

    now_voted = r.toggle_upvote(client, report_id="r1", user_id="u1")
    assert now_voted is True


def test_toggle_upvote_removes_when_present() -> None:
    select_response = MagicMock(data=[{"id": "e1"}])
    delete_response = MagicMock(data=[{"id": "e1"}])

    client = MagicMock()
    stub_1 = _FluentStub(select_response)
    stub_2 = _FluentStub(delete_response)
    client.table.side_effect = [stub_1, stub_2]

    now_voted = r.toggle_upvote(client, report_id="r1", user_id="u1")
    assert now_voted is False


def test_add_comment_rejects_empty() -> None:
    with pytest.raises(ValueError, match="empty comment"):
        r.add_comment(MagicMock(), report_id="r1", user_id="u1", body="   ")


def test_set_status_rejects_unknown() -> None:
    with pytest.raises(ValueError, match="unknown status"):
        r.set_status(MagicMock(), "r1", "bizarro")


def test_categories_and_statuses_have_labels() -> None:
    """Drift guard: every CATEGORY/STATUS must have a human label and a color."""
    for c in r.CATEGORIES:
        assert c in r.CATEGORY_LABELS, f"missing label for category {c}"
        assert c in r.CATEGORY_COLORS, f"missing color for category {c}"
    for s in r.STATUSES:
        assert s in r.STATUS_LABELS, f"missing label for status {s}"
