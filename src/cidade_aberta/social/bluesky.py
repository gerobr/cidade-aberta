"""Bluesky outbound: post a community report.

Uses the `atproto` SDK. Authentication is via *App Password* (NEVER the main
account password). Create one at https://bsky.app/settings/app-passwords.

If `BSKY_DRY_RUN=1`, no network call is made — payload is logged at INFO.
"""

from __future__ import annotations

import logging

from cidade_aberta.config import get_bool, get_secret

log = logging.getLogger(__name__)

# Bluesky text limit (graphemes; we approximate with len).
MAX_LEN = 300


def _truncate(text: str, link: str) -> str:
    """Trim the caption to fit the post limit, preserving the link."""
    suffix = f"\n{link}"
    budget = MAX_LEN - len(suffix)
    if budget <= 0:
        return link[:MAX_LEN]
    body = text if len(text) <= budget else text[: budget - 1].rstrip() + "…"
    return body + suffix


def post_report(
    *,
    caption: str,
    link: str,
    photo_bytes: bytes | None = None,
) -> str | None:
    """Publish to Bluesky. Returns the post URI on success, None on failure."""
    handle = get_secret("BSKY_HANDLE")
    app_password = get_secret("BSKY_APP_PASSWORD")
    dry_run = get_bool("BSKY_DRY_RUN", default=False)

    text = _truncate(caption, link)

    if dry_run or not handle or not app_password:
        log.info(
            "[bluesky][DRY_RUN] would post (handle=%s, has_photo=%s): %s",
            handle or "<unset>",
            photo_bytes is not None,
            text,
        )
        return "dryrun://bluesky"

    from atproto import Client

    client = Client()
    client.login(handle, app_password)

    if photo_bytes:
        # Bluesky caps image size at ~1 MB; our photos are already <300 KB.
        post = client.send_image(
            text=text, image=photo_bytes, image_alt="Foto do problema reportado"
        )
    else:
        post = client.send_post(text=text)

    return getattr(post, "uri", None)
