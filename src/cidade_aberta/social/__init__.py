"""Social media outbound: post each new community report to Bluesky and Mastodon.

Public entry point: `broadcast_report()`. Each client honors a `*_DRY_RUN`
secret which logs the payload instead of actually publishing — handy in dev
and CI.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from cidade_aberta.config import get_secret

from . import bluesky, mastodon

if TYPE_CHECKING:
    from cidade_aberta.db.reports import Report

log = logging.getLogger(__name__)


def report_share_url(report: Report) -> str:
    """Public deep link to a single report (used in social posts)."""
    base = (get_secret("APP_PUBLIC_URL", "http://localhost:8501") or "").rstrip("/")
    return f"{base}/?report={report['id']}"


def report_caption(report: Report) -> str:
    """Build the social post body. Factual / neutral tone per project values."""
    from cidade_aberta.db.reports import CATEGORY_LABELS

    cat = CATEGORY_LABELS.get(report.get("category", "outro"), "Mobilidade")
    title = (report.get("title") or "").strip()
    region = report.get("region_administrativa") or "DF"
    return f"📍 [{cat}] {title}\nLocal: {region}\nReportado por cidadão via Cidade Aberta."


def broadcast_report(report: Report, *, photo_bytes: bytes | None = None) -> dict[str, str]:
    """Post the report to all configured social platforms.

    Returns a dict with the URIs/URLs returned by each platform (or empty
    strings when a platform was skipped/failed). Never raises — failures are
    logged and don't block the caller's flow.
    """
    share_url = report_share_url(report)
    caption = report_caption(report)

    out: dict[str, str] = {"bsky_post_uri": "", "mastodon_post_url": ""}

    try:
        out["bsky_post_uri"] = (
            bluesky.post_report(caption=caption, link=share_url, photo_bytes=photo_bytes) or ""
        )
    except Exception as exc:  # noqa: BLE001 — outbound shouldn't crash the app
        log.warning("Bluesky post failed: %s", exc)

    try:
        out["mastodon_post_url"] = (
            mastodon.post_report(caption=caption, link=share_url, photo_bytes=photo_bytes) or ""
        )
    except Exception as exc:  # noqa: BLE001
        log.warning("Mastodon post failed: %s", exc)

    return out


__all__ = ["broadcast_report", "report_caption", "report_share_url"]
