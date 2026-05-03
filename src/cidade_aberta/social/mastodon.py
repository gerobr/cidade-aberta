"""Mastodon outbound: post a community report.

Uses Mastodon.py. Auth via access token (create one at
`<instance>/settings/applications` with scopes `write:statuses write:media`).

If `MASTODON_DRY_RUN=1`, no network call is made.
"""

from __future__ import annotations

import io
import logging

from cidade_aberta.config import get_bool, get_secret

log = logging.getLogger(__name__)

# Most Mastodon instances allow up to 500 chars; mastodon.social is 500.
MAX_LEN = 480


def _truncate(text: str, link: str) -> str:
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
    """Publish to Mastodon. Returns the public URL on success, None on failure."""
    instance = get_secret("MASTODON_INSTANCE")
    token = get_secret("MASTODON_TOKEN")
    dry_run = get_bool("MASTODON_DRY_RUN", default=False)

    text = _truncate(caption, link)

    if dry_run or not instance or not token:
        log.info(
            "[mastodon][DRY_RUN] would post (instance=%s, has_photo=%s): %s",
            instance or "<unset>",
            photo_bytes is not None,
            text,
        )
        return "dryrun://mastodon"

    from mastodon import Mastodon

    api = Mastodon(access_token=token, api_base_url=instance)

    media_ids: list[str] = []
    if photo_bytes:
        media = api.media_post(
            io.BytesIO(photo_bytes),
            mime_type="image/jpeg",
            description="Foto do problema reportado",
        )
        media_ids.append(media["id"])

    status = api.status_post(
        status=text,
        media_ids=media_ids or None,
        visibility="public",
    )
    url = status.get("url")
    return str(url) if url else None
