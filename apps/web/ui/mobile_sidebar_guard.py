"""One-time mobile sidebar auto-collapse helper for narrow viewports."""

from __future__ import annotations

import streamlit.components.v1 as components


def inject_mobile_sidebar_auto_collapse() -> None:
    """Collapse the Streamlit sidebar once on initial load when viewport width <= 768px."""
    components.html(
        """
        <script>
        (function() {
            try {
                const pw = window.parent;
                const pd = pw && pw.document;
                if (!pw || !pd) return;
                if (window.frameElement) {
                    window.frameElement.style.cssText =
                        "position:absolute;width:0;height:0;border:0;margin:0;padding:0;opacity:0;pointer-events:none;";
                    if (window.frameElement.parentElement) {
                        window.frameElement.parentElement.style.cssText =
                            "height:0;min-height:0;margin:0;padding:0;overflow:hidden;";
                    }
                }
                if (pw.innerWidth <= 768 && !pw.sessionStorage.getItem('vx_mobile_sb_collapsed')) {
                    const sb = pd.querySelector('section[data-testid="stSidebar"]');
                    if (sb && sb.getAttribute('aria-expanded') === 'true') {
                        const btn = pd.querySelector('[data-testid="stSidebarCollapseButton"] button')
                            || pd.querySelector('[data-testid="stSidebarCollapseButton"]');
                        if (btn) {
                            btn.click();
                            pw.sessionStorage.setItem('vx_mobile_sb_collapsed', '1');
                        }
                    }
                }
            } catch (e) {}
        })();
        </script>
        """,
        height=0,
    )
