"""Shared design tokens and webfont imports for Veraxus UI."""

APP_CSS_TOKENS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700;800&display=swap');

    :root {
        --vx-bg-base: #0B0D12;
        --vx-bg-page: #0B0D12;
        --vx-bg-sidebar: #0F1219;
        --vx-bg-surface: #11141C;
        --vx-bg-elevated: #151924;
        --vx-bg-user-pill: #1A2234;
        --vx-border: rgba(255, 255, 255, 0.08);
        --vx-border-subtle: rgba(255, 255, 255, 0.08);
        --vx-border-hover: rgba(255, 255, 255, 0.16);
        --vx-border-strong: rgba(255, 255, 255, 0.16);
        --vx-text-primary: #F8FAFC;
        --vx-text-secondary: #94A3B8;
        --vx-text-muted: #64748B;
        --vx-accent: #2563EB;
        --vx-accent-hover: #3B82F6;
        --vx-accent-blue: #3B82F6;
        --vx-positive: #10B981;
        --vx-warning: #F59E0B;
        --vx-negative: #EF4444;
        --vx-canvas-chat: min(1480px, 96vw);
        --vx-canvas-dash: min(1560px, 96vw);
        --vx-canvas-welcome: 960px;
        --vx-prose-measure: 78ch;
        --vx-radius-sm: 8px;
        --vx-radius-md: 12px;
        --vx-radius-lg: 14px;
    }

    html, body, .stApp, [class*="css"],
    [data-testid="stMarkdownContainer"],
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] div,
    [data-testid="stMarkdownContainer"] span:not([data-testid="stIconMaterial"]):not(.material-symbols-rounded),
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stTabs"] button p,
    [data-testid="stRadio"] label p,
    [data-testid="stRadio"] label span {
        font-family: 'Be Vietnam Pro', 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif !important;
        -webkit-font-smoothing: antialiased;
        -moz-osx-font-smoothing: grayscale;
    }

    .stApp {
        background-color: var(--vx-bg-base) !important;
        color: var(--vx-text-primary) !important;
    }
</style>
"""
