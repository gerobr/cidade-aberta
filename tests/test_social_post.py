"""Dry-run tests for the social outbound clients.

We don't hit the real APIs — instead we set *_DRY_RUN=1 and assert that
the captioning/truncation logic produces the expected payload.
"""

from __future__ import annotations

import logging
from typing import Any

import pytest

from cidade_aberta import config
from cidade_aberta.social import bluesky, mastodon, report_caption, report_share_url


@pytest.fixture(autouse=True)
def _reset_secret_cache() -> None:
    """Each test mutates the env via monkeypatch; clear cached lookups."""
    config._all_secrets.cache_clear()
    yield
    config._all_secrets.cache_clear()


def _sample_report() -> dict[str, Any]:
    return {
        "id": "abcd-1234",
        "category": "buraco",
        "title": "Buraco enorme na ciclovia",
        "region_administrativa": "Asa Sul",
    }


def test_share_url_uses_app_public_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_PUBLIC_URL", "https://example.test/")
    config._all_secrets.cache_clear()
    url = report_share_url(_sample_report())
    assert url == "https://example.test/?report=abcd-1234"


def test_caption_includes_category_and_region() -> None:
    cap = report_caption(_sample_report())
    assert "Buraco" in cap
    assert "Asa Sul" in cap
    assert "Cidade Aberta" in cap


def test_bluesky_truncate_respects_length() -> None:
    long_text = "x" * 1000
    out = bluesky._truncate(long_text, "https://example.test/?report=1")
    assert len(out) <= bluesky.MAX_LEN
    assert "https://example.test/?report=1" in out


def test_mastodon_truncate_respects_length() -> None:
    long_text = "x" * 1000
    out = mastodon._truncate(long_text, "https://example.test/?report=1")
    assert len(out) <= mastodon.MAX_LEN
    assert "https://example.test/?report=1" in out


def test_bluesky_dry_run_logs_and_returns_sentinel(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("BSKY_DRY_RUN", "1")
    monkeypatch.setenv("BSKY_HANDLE", "x")
    monkeypatch.setenv("BSKY_APP_PASSWORD", "x")
    config._all_secrets.cache_clear()

    with caplog.at_level(logging.INFO, logger="cidade_aberta.social.bluesky"):
        out = bluesky.post_report(
            caption="hello", link="https://example.test/?r=1", photo_bytes=None
        )
    assert out == "dryrun://bluesky"
    assert any("DRY_RUN" in rec.message for rec in caplog.records)


def test_mastodon_dry_run_logs_and_returns_sentinel(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("MASTODON_DRY_RUN", "1")
    monkeypatch.setenv("MASTODON_INSTANCE", "https://x.test")
    monkeypatch.setenv("MASTODON_TOKEN", "x")
    config._all_secrets.cache_clear()

    with caplog.at_level(logging.INFO, logger="cidade_aberta.social.mastodon"):
        out = mastodon.post_report(
            caption="hello", link="https://example.test/?r=1", photo_bytes=None
        )
    assert out == "dryrun://mastodon"
    assert any("DRY_RUN" in rec.message for rec in caplog.records)


def test_clients_skip_when_creds_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without credentials, clients short-circuit to dry-run regardless of flags."""
    for k in (
        "BSKY_HANDLE",
        "BSKY_APP_PASSWORD",
        "BSKY_DRY_RUN",
        "MASTODON_INSTANCE",
        "MASTODON_TOKEN",
        "MASTODON_DRY_RUN",
    ):
        monkeypatch.delenv(k, raising=False)
    config._all_secrets.cache_clear()

    assert (
        bluesky.post_report(caption="x", link="https://example.test/", photo_bytes=None)
        == "dryrun://bluesky"
    )
    assert (
        mastodon.post_report(caption="x", link="https://example.test/", photo_bytes=None)
        == "dryrun://mastodon"
    )
