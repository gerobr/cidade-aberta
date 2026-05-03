"""CRUD helpers for the `reports`, `report_updates`, `report_engagements` tables.

Functions take a `Client` instance (anon-key, optionally with a user JWT
attached). RLS enforces ownership server-side; we still validate inputs.
"""

from __future__ import annotations

import io
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any, TypedDict, cast

if TYPE_CHECKING:
    from supabase import Client

# Categories/statuses kept in sync with the SQL CHECK constraints.
CATEGORIES: tuple[str, ...] = (
    "ciclovia",
    "calcada",
    "onibus",
    "semaforo",
    "sinalizacao",
    "buraco",
    "iluminacao",
    "seguranca_viaria",
    "outro",
)

CATEGORY_LABELS: dict[str, str] = {
    "ciclovia": "Ciclovia / ciclofaixa",
    "calcada": "Calçada / acessibilidade",
    "onibus": "Ônibus / parada",
    "semaforo": "Semáforo",
    "sinalizacao": "Sinalização viária",
    "buraco": "Buraco / pavimento",
    "iluminacao": "Iluminação",
    "seguranca_viaria": "Segurança viária",
    "outro": "Outro",
}

CATEGORY_COLORS: dict[str, str] = {
    "ciclovia": "#2ecc71",
    "calcada": "#16a085",
    "onibus": "#3498db",
    "semaforo": "#e74c3c",
    "sinalizacao": "#f39c12",
    "buraco": "#8e44ad",
    "iluminacao": "#f1c40f",
    "seguranca_viaria": "#c0392b",
    "outro": "#7f8c8d",
}

STATUSES: tuple[str, ...] = ("aberto", "em_verificacao", "resolvido", "sem_retorno")

STATUS_LABELS: dict[str, str] = {
    "aberto": "Aberto",
    "em_verificacao": "Em verificação",
    "resolvido": "Resolvido",
    "sem_retorno": "Sem retorno",
}

PHOTO_BUCKET = "report-photos"
PHOTO_MAX_DIM = 1024  # resize so longest side <= this
PHOTO_JPEG_QUALITY = 80


class Report(TypedDict, total=False):
    id: str
    created_at: str
    user_id: str
    reporter_display_name: str
    lat: float
    lng: float
    region_administrativa: str | None
    category: str
    title: str
    description: str
    photo_url: str | None
    status: str
    bsky_post_uri: str | None
    mastodon_post_url: str | None
    upvote_count: int
    comment_count: int


@dataclass(slots=True)
class NewReport:
    """Fields the caller needs to provide to create a report."""

    user_id: str
    reporter_display_name: str
    lat: float
    lng: float
    category: str
    title: str
    description: str
    photo_url: str | None = None
    region_administrativa: str | None = None


# =============================================================================
# Reports
# =============================================================================
def create_report(client: Client, payload: NewReport) -> Report:
    """Insert a new report. Caller must have a user JWT attached to `client`."""
    if payload.category not in CATEGORIES:
        raise ValueError(f"unknown category: {payload.category}")
    if not (-90 <= payload.lat <= 90) or not (-180 <= payload.lng <= 180):
        raise ValueError("invalid lat/lng")

    row: dict[str, Any] = {
        "user_id": payload.user_id,
        "reporter_display_name": payload.reporter_display_name.strip()[:80],
        "lat": payload.lat,
        "lng": payload.lng,
        "region_administrativa": payload.region_administrativa,
        "category": payload.category,
        "title": payload.title.strip(),
        "description": payload.description.strip(),
        "photo_url": payload.photo_url,
    }
    res = client.table("reports").insert(row).execute()
    if not res.data:
        raise RuntimeError("reports.insert returned no rows")
    return cast("Report", res.data[0])


def list_reports(
    client: Client,
    *,
    category: str | None = None,
    status: str | None = None,
    since: datetime | None = None,
    limit: int = 200,
) -> list[Report]:
    """Return reports newest-first, optionally filtered."""
    q = client.table("reports").select("*").order("created_at", desc=True).limit(limit)
    if category:
        q = q.eq("category", category)
    if status:
        q = q.eq("status", status)
    if since is not None:
        q = q.gte("created_at", since.isoformat())
    res = q.execute()
    return cast("list[Report]", list(res.data or []))


def get_report(client: Client, report_id: str) -> Report | None:
    res = client.table("reports").select("*").eq("id", report_id).limit(1).execute()
    rows = res.data or []
    return cast("Report", rows[0]) if rows else None


def update_social_links(
    client: Client,
    report_id: str,
    *,
    bsky_post_uri: str | None = None,
    mastodon_post_url: str | None = None,
) -> None:
    """Persist outbound social-media URIs after a successful post.

    Requires either the reporter's JWT (RLS owner update) or a service client.
    """
    patch: dict[str, Any] = {}
    if bsky_post_uri is not None:
        patch["bsky_post_uri"] = bsky_post_uri
    if mastodon_post_url is not None:
        patch["mastodon_post_url"] = mastodon_post_url
    if not patch:
        return
    client.table("reports").update(patch).eq("id", report_id).execute()


def set_status(client: Client, report_id: str, status: str) -> None:
    """Change a report's status. Reporter or moderator (service client) only."""
    if status not in STATUSES:
        raise ValueError(f"unknown status: {status}")
    client.table("reports").update({"status": status}).eq("id", report_id).execute()


# =============================================================================
# Updates (reporter posts a status change)
# =============================================================================
def add_update(
    client: Client,
    *,
    report_id: str,
    user_id: str,
    body: str,
    status_change: str | None = None,
) -> dict[str, Any]:
    if status_change is not None and status_change not in STATUSES:
        raise ValueError(f"unknown status: {status_change}")
    row = {
        "report_id": report_id,
        "user_id": user_id,
        "body": body.strip(),
        "status_change": status_change,
    }
    res = client.table("report_updates").insert(row).execute()
    if status_change is not None:
        # Reporter-initiated status change; piggyback on the same client/JWT.
        set_status(client, report_id, status_change)
    return cast("dict[str, Any]", res.data[0]) if res.data else {}


def list_updates(client: Client, report_id: str) -> list[dict[str, Any]]:
    res = (
        client.table("report_updates")
        .select("*")
        .eq("report_id", report_id)
        .order("created_at", desc=False)
        .execute()
    )
    return cast("list[dict[str, Any]]", list(res.data or []))


# =============================================================================
# Engagements (upvote, comment)
# =============================================================================
def toggle_upvote(client: Client, *, report_id: str, user_id: str) -> bool:
    """Add or remove a user's upvote. Returns True if now upvoted, False if removed."""
    existing = (
        client.table("report_engagements")
        .select("id")
        .eq("report_id", report_id)
        .eq("user_id", user_id)
        .eq("type", "upvote")
        .limit(1)
        .execute()
    )
    if existing.data:
        first = cast("dict[str, Any]", existing.data[0])
        client.table("report_engagements").delete().eq("id", first["id"]).execute()
        return False
    client.table("report_engagements").insert(
        {"report_id": report_id, "user_id": user_id, "type": "upvote"}
    ).execute()
    return True


def has_upvoted(client: Client, *, report_id: str, user_id: str) -> bool:
    res = (
        client.table("report_engagements")
        .select("id")
        .eq("report_id", report_id)
        .eq("user_id", user_id)
        .eq("type", "upvote")
        .limit(1)
        .execute()
    )
    return bool(res.data)


def add_comment(client: Client, *, report_id: str, user_id: str, body: str) -> dict[str, Any]:
    body = body.strip()
    if not body:
        raise ValueError("empty comment")
    res = (
        client.table("report_engagements")
        .insert(
            {
                "report_id": report_id,
                "user_id": user_id,
                "type": "comment",
                "comment_body": body,
            }
        )
        .execute()
    )
    return cast("dict[str, Any]", res.data[0]) if res.data else {}


def list_comments(client: Client, report_id: str) -> list[dict[str, Any]]:
    res = (
        client.table("report_engagements")
        .select("*")
        .eq("report_id", report_id)
        .eq("type", "comment")
        .order("created_at", desc=False)
        .execute()
    )
    return cast("list[dict[str, Any]]", list(res.data or []))


# =============================================================================
# Photo upload (Supabase Storage)
# =============================================================================
def resize_photo(image_bytes: bytes) -> bytes:
    """Resize to PHOTO_MAX_DIM longest side, re-encode as JPEG q=80.

    Strips EXIF (privacy: GPS, device serial, etc.) by re-saving via Pillow.
    """
    from PIL import Image, ImageOps

    pil_img: Image.Image = Image.open(io.BytesIO(image_bytes))
    pil_img = ImageOps.exif_transpose(pil_img)
    pil_img = pil_img.convert("RGB")
    pil_img.thumbnail((PHOTO_MAX_DIM, PHOTO_MAX_DIM))
    out = io.BytesIO()
    pil_img.save(out, format="JPEG", quality=PHOTO_JPEG_QUALITY, optimize=True)
    return out.getvalue()


def upload_photo(client: Client, *, user_id: str, image_bytes: bytes) -> str:
    """Resize, strip EXIF, upload to the report-photos bucket. Returns public URL.

    Path layout: `<user_id>/<uuid4>.jpg` — keeps RLS storage policies simple
    (allow insert when path starts with auth.uid()).
    """
    resized = resize_photo(image_bytes)
    object_path = f"{user_id}/{uuid.uuid4()}.jpg"
    storage = client.storage.from_(PHOTO_BUCKET)
    storage.upload(
        path=object_path,
        file=resized,
        file_options={"content-type": "image/jpeg", "cache-control": "3600"},
    )
    return storage.get_public_url(object_path)


# =============================================================================
# Rate limit (mirrors DB trigger; faster failure for the UI)
# =============================================================================
def reports_in_last_hour(client: Client, user_id: str) -> int:
    from postgrest import CountMethod

    res = (
        client.table("reports")
        .select("id", count=CountMethod.exact)
        .eq("user_id", user_id)
        .gte("created_at", _hour_ago_iso())
        .execute()
    )
    # supabase-py exposes count via res.count; fall back to len(data) if missing.
    return int(getattr(res, "count", None) or len(res.data or []))


def _hour_ago_iso() -> str:
    from datetime import UTC, timedelta

    return (datetime.now(tz=UTC) - timedelta(hours=1)).isoformat()


__all__ = [
    "CATEGORIES",
    "CATEGORY_COLORS",
    "CATEGORY_LABELS",
    "PHOTO_BUCKET",
    "STATUSES",
    "STATUS_LABELS",
    "NewReport",
    "Report",
    "add_comment",
    "add_update",
    "create_report",
    "get_report",
    "has_upvoted",
    "list_comments",
    "list_reports",
    "list_updates",
    "reports_in_last_hour",
    "resize_photo",
    "set_status",
    "toggle_upvote",
    "update_social_links",
    "upload_photo",
]
