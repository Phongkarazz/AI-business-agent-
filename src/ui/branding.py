"""Shared Veraxus brand emblem and restrained dark-neutral callout helpers."""

from __future__ import annotations

import html
import re


def render_veraxus_logo_svg(size: int = 24, prefix: str = "vx") -> str:
    """Return the geometric Veraxus diamond SVG with unique gradient IDs per instance."""
    safe_prefix = re.sub(r"[^a-zA-Z0-9_-]", "", prefix or "vx") or "vx"
    dim = max(12, int(size))
    return (
        f'<svg width="{dim}" height="{dim}" viewBox="0 0 100 100" fill="none" '
        f'xmlns="http://www.w3.org/2000/svg" aria-hidden="true" style="flex-shrink: 0;">'
        f"<defs>"
        f'<linearGradient id="{safe_prefix}FacetLeftFront" x1="20%" y1="10%" x2="50%" y2="90%">'
        f'<stop offset="0%" stop-color="#38BDF8"/>'
        f'<stop offset="60%" stop-color="#0068FF"/>'
        f'<stop offset="100%" stop-color="#0047BA"/>'
        f"</linearGradient>"
        f'<linearGradient id="{safe_prefix}FacetLeftTop" x1="0%" y1="0%" x2="100%" y2="100%">'
        f'<stop offset="0%" stop-color="#BAE6FD"/>'
        f'<stop offset="100%" stop-color="#38BDF8"/>'
        f"</linearGradient>"
        f'<linearGradient id="{safe_prefix}FacetRightFront" x1="80%" y1="10%" x2="50%" y2="90%">'
        f'<stop offset="0%" stop-color="#00A3FF"/>'
        f'<stop offset="50%" stop-color="#0052CC"/>'
        f'<stop offset="100%" stop-color="#02388A"/>'
        f"</linearGradient>"
        f'<linearGradient id="{safe_prefix}FacetRightTop" x1="100%" y1="0%" x2="0%" y2="100%">'
        f'<stop offset="0%" stop-color="#E0F2FE"/>'
        f'<stop offset="100%" stop-color="#7DD3FC"/>'
        f"</linearGradient>"
        f'<linearGradient id="{safe_prefix}FacetCenterGlow" x1="50%" y1="40%" x2="50%" y2="92%">'
        f'<stop offset="0%" stop-color="#67E8F9"/>'
        f'<stop offset="100%" stop-color="#0068FF"/>'
        f"</linearGradient>"
        f"</defs>"
        f'<polygon points="18,22 36,12 50,88 34,74" fill="url(#{safe_prefix}FacetLeftFront)"/>'
        f'<polygon points="18,22 36,12 48,22 30,32" fill="url(#{safe_prefix}FacetLeftTop)"/>'
        f'<polygon points="82,22 64,12 50,88 66,74" fill="url(#{safe_prefix}FacetRightFront)"/>'
        f'<polygon points="82,22 64,12 52,22 70,32" fill="url(#{safe_prefix}FacetRightTop)"/>'
        f'<polygon points="30,32 48,22 50,54 38,58" fill="#0052CC"/>'
        f'<polygon points="70,32 52,22 50,54 62,58" fill="#003D99"/>'
        f'<polygon points="38,58 50,54 62,58 50,88" fill="url(#{safe_prefix}FacetCenterGlow)"/>'
        f"</svg>"
    )


def render_info_callout(title: str, body_html: str, accent: str = "#2563EB") -> str:
    """Render a calm, flat dark-neutral guidance card without decorative emojis or neon text."""
    safe_title = html.escape((title or "").strip())
    safe_accent = accent if re.fullmatch(r"#[0-9a-fA-F]{3,8}", accent or "") else "#2563EB"
    title_part = (
        f'<div style="font-weight: 600; color: #F8FAFC; margin-bottom: 3px; font-size: 0.85rem;">{safe_title}</div>'
        if safe_title
        else ""
    )
    return (
        f'<div style="background: #141821; border: 1px solid rgba(255, 255, 255, 0.08); '
        f'border-left: 3px solid {safe_accent}; border-radius: 8px; padding: 10px 14px; '
        f'margin: 6px 0 12px 0; font-size: 0.84rem; line-height: 1.5; color: #CBD5E1;">'
        f"{title_part}"
        f"<div>{body_html}</div>"
        f"</div>"
    )
