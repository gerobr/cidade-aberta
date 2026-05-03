"""Interactive folium map for the community report tab.

Two-way binding via `streamlit-folium`:
- Renders existing reports as colored markers (color keyed by category).
- Captures the user's click and returns lat/lng so the form can pre-fill.
"""

from __future__ import annotations

from typing import Any

import folium
import streamlit as st
from streamlit_folium import st_folium

from cidade_aberta.db.reports import (
    CATEGORY_COLORS,
    CATEGORY_LABELS,
    STATUS_LABELS,
    Report,
)

# Brasília center (Plano Piloto). Decent default for the DF.
DEFAULT_CENTER = (-15.793, -47.882)
DEFAULT_ZOOM = 11


def _category_marker(report: Report) -> folium.Marker:
    cat = report.get("category", "outro")
    color = CATEGORY_COLORS.get(cat, "#7f8c8d")
    cat_label = CATEGORY_LABELS.get(cat, cat)
    status_label = STATUS_LABELS.get(report.get("status", "aberto"), "Aberto")

    photo_html = ""
    if report.get("photo_url"):
        photo_html = (
            f"<img src='{report['photo_url']}' "
            f"style='max-width:200px;max-height:120px;border-radius:4px;"
            f"margin-top:6px;display:block' />"
        )

    title = (report.get("title") or "")[:80]
    rid = report.get("id", "")
    detail_link = f"?report={rid}"

    popup_html = f"""
    <div style='font-family:sans-serif;width:230px'>
      <div style='font-size:11px;color:#555'>
        <span style='display:inline-block;width:10px;height:10px;background:{color};
                     border-radius:50%;margin-right:6px;vertical-align:middle'></span>
        {cat_label} · {status_label}
      </div>
      <div style='font-weight:600;margin:4px 0;font-size:14px;color:#222'>{title}</div>
      <div style='font-size:11px;color:#888'>
        👍 {report.get("upvote_count", 0)} · 💬 {report.get("comment_count", 0)}
      </div>
      {photo_html}
      <div style='margin-top:8px;font-size:12px'>
        <a href='{detail_link}' target='_self'>Ver detalhes →</a>
      </div>
    </div>
    """

    return folium.CircleMarker(
        location=[report["lat"], report["lng"]],
        radius=8,
        color=color,
        weight=2,
        fill=True,
        fill_color=color,
        fill_opacity=0.75,
        popup=folium.Popup(popup_html, max_width=260),
        tooltip=title or cat_label,
    )


def build_map(
    reports: list[Report],
    *,
    center: tuple[float, float] = DEFAULT_CENTER,
    zoom: int = DEFAULT_ZOOM,
    pending_pin: tuple[float, float] | None = None,
) -> folium.Map:
    """Build a folium Map with existing reports plotted.

    `pending_pin` (lat,lng) draws a temporary "you clicked here" marker so the
    user can confirm before submitting the form.
    """
    m = folium.Map(
        location=list(center),
        zoom_start=zoom,
        tiles="CartoDB positron",
        control_scale=True,
    )

    for report in reports:
        try:
            _category_marker(report).add_to(m)
        except (KeyError, TypeError):
            # Bad row (missing lat/lng) — skip silently rather than break the map.
            continue

    if pending_pin is not None:
        folium.Marker(
            location=list(pending_pin),
            icon=folium.Icon(color="red", icon="plus", prefix="fa"),
            tooltip="Local selecionado para o novo report",
        ).add_to(m)

    return m


def render_legend() -> None:
    """Inline legend (HTML) keyed to CATEGORY_COLORS."""
    items = []
    for cat, label in CATEGORY_LABELS.items():
        color = CATEGORY_COLORS[cat]
        items.append(
            f"<span style='margin-right:14px;white-space:nowrap'>"
            f"<span style='display:inline-block;width:10px;height:10px;"
            f"background:{color};border-radius:50%;margin-right:5px;"
            f"vertical-align:middle'></span>{label}"
            f"</span>"
        )
    st.markdown(
        f"<div style='font-size:12px;line-height:2;color:#444'>{''.join(items)}</div>",
        unsafe_allow_html=True,
    )


def render_interactive_map(
    reports: list[Report],
    *,
    pending_pin: tuple[float, float] | None = None,
    height: int = 500,
    key: str = "report_map",
) -> dict[str, Any] | None:
    """Render the map and return the streamlit-folium state dict.

    Read `result["last_clicked"]` for {"lat", "lng"} of the most recent click.
    """
    from typing import cast

    m = build_map(reports, pending_pin=pending_pin)
    out = st_folium(
        m,
        height=height,
        use_container_width=True,
        returned_objects=["last_clicked"],
        key=key,
    )
    return cast("dict[str, Any] | None", out)
