"""CRM Dashboard CSS part 1."""

CSS_PART_1 = """
    <style>
        /* Main Dashboard Fluid Wide Canvas (matches app_styles/tokens.py) */
        .block-container,
        [data-testid="stMainBlockContainer"] {
            max-width: var(--vx-canvas-dash, min(1560px, 96vw)) !important;
            width: 100% !important;
            padding-left: 1.75rem !important;
            padding-right: 1.75rem !important;
            padding-top: 1.5rem !important;
            padding-bottom: 2.5rem !important;
        }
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
        }
        
        /* Equal-height stretching for multi-column KPI rows + responsive 2x2 wrap on narrower viewports */
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) {
            align-items: stretch !important;
        }
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) > div[data-testid="stColumn"] {
            display: flex !important;
            flex-direction: column !important;
        }
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) > div[data-testid="stColumn"] > div,
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) div[data-testid="stVerticalBlockBorderWrapper"] > div,
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) div[data-testid="stVerticalBlock"],
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) div[data-testid="stLayoutWrapper"],
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) div[data-testid="stElementContainer"],
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) div[data-testid="stMarkdown"],
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) div[data-testid="stMarkdownContainer"] {
            display: flex !important;
            flex-direction: column !important;
            flex: 1 1 auto !important;
            height: 100% !important;
            width: 100% !important;
        }
        @media (max-width: 1100px) {
            div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) {
                flex-wrap: wrap !important;
            }
            div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) > div[data-testid="stColumn"] {
                flex: 1 1 calc(50% - 12px) !important;
                min-width: calc(50% - 12px) !important;
            }
        }
        @media (max-width: 640px) {
            div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) > div[data-testid="stColumn"] {
                flex: 1 1 100% !important;
                min-width: 100% !important;
            }
            .block-container,
            [data-testid="stMainBlockContainer"] {
                padding-left: 0.75rem !important;
                padding-right: 0.75rem !important;
                padding-top: 3.5rem !important;
            }
        }

        /* Enterprise Dark-Mode SaaS Metric KPI Cards (Full Visibility — Zero Truncation) */
        .kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber {
            background: #11141C !important;
            border-radius: 12px !important;
            padding: 14px 16px !important;
            color: #F8FAFC !important;
            border: 1px solid rgba(255, 255, 255, 0.10) !important;
            flex: 1 1 auto !important;
            height: 100% !important;
            min-height: 168px !important;
            box-sizing: border-box !important;
            overflow: visible !important;
            display: flex !important;
            flex-direction: column !important;
            justify-content: flex-start !important;
            gap: 4px !important;
            transition: border-color 0.18s ease, background 0.18s ease, box-shadow 0.18s ease;
        }
        .kpi-card-cyan {
            background: linear-gradient(180deg, rgba(56, 189, 248, 0.12) 0%, rgba(17, 20, 28, 0.98) 64%, #11141C 100%) !important;
            border: 1px solid rgba(56, 189, 248, 0.28) !important;
            border-top: 3px solid #38BDF8 !important;
            box-shadow: 0 4px 16px -6px rgba(56, 189, 248, 0.18) !important;
        }
        .kpi-card-cyan:hover {
            border-color: rgba(56, 189, 248, 0.52) !important;
            border-top-color: #7DD3FC !important;
            background: linear-gradient(180deg, rgba(56, 189, 248, 0.18) 0%, #151924 68%, #131722 100%) !important;
            box-shadow: 0 8px 22px -6px rgba(56, 189, 248, 0.28) !important;
        }
        .kpi-card-purple {
            background: linear-gradient(180deg, rgba(139, 92, 246, 0.13) 0%, rgba(17, 20, 28, 0.98) 64%, #11141C 100%) !important;
            border: 1px solid rgba(139, 92, 246, 0.30) !important;
            border-top: 3px solid #A855F7 !important;
            box-shadow: 0 4px 16px -6px rgba(139, 92, 246, 0.20) !important;
        }
        .kpi-card-purple:hover {
            border-color: rgba(168, 85, 247, 0.54) !important;
            border-top-color: #C084FC !important;
            background: linear-gradient(180deg, rgba(139, 92, 246, 0.20) 0%, #151924 68%, #131722 100%) !important;
            box-shadow: 0 8px 22px -6px rgba(139, 92, 246, 0.28) !important;
        }
        .kpi-card-emerald {
            background: linear-gradient(180deg, rgba(16, 185, 129, 0.12) 0%, rgba(17, 20, 28, 0.98) 64%, #11141C 100%) !important;
            border: 1px solid rgba(16, 185, 129, 0.28) !important;
            border-top: 3px solid #10B981 !important;
            box-shadow: 0 4px 16px -6px rgba(16, 185, 129, 0.18) !important;
        }
        .kpi-card-emerald:hover {
            border-color: rgba(16, 185, 129, 0.52) !important;
            border-top-color: #34D399 !important;
            background: linear-gradient(180deg, rgba(16, 185, 129, 0.18) 0%, #151924 68%, #131722 100%) !important;
            box-shadow: 0 8px 22px -6px rgba(16, 185, 129, 0.28) !important;
        }
        .kpi-card-amber {
            background: linear-gradient(180deg, rgba(245, 158, 11, 0.12) 0%, rgba(17, 20, 28, 0.98) 64%, #11141C 100%) !important;
            border: 1px solid rgba(245, 158, 11, 0.28) !important;
            border-top: 3px solid #F59E0B !important;
            box-shadow: 0 4px 16px -6px rgba(245, 158, 11, 0.18) !important;
        }
        .kpi-card-amber:hover {
            border-color: rgba(245, 158, 11, 0.52) !important;
            border-top-color: #FBBF24 !important;
            background: linear-gradient(180deg, rgba(245, 158, 11, 0.18) 0%, #151924 68%, #131722 100%) !important;
            box-shadow: 0 8px 22px -6px rgba(245, 158, 11, 0.28) !important;
        }

        .kpi-title {
            font-size: 0.78rem !important;
            font-weight: 600 !important;
            text-transform: none;
            letter-spacing: -0.005em;
            color: #CBD5E1 !important;
            line-height: 1.28 !important;
            width: 100% !important;
            white-space: normal !important;
            overflow: visible !important;
            margin: 1px 0 2px 0 !important;
            flex-shrink: 0 !important;
            text-shadow: none !important;
            display: flex !important;
            align-items: center !important;
            gap: 7px !important;
        }
        .kpi-accent-dot {
            width: 7px !important;
            height: 7px !important;
            border-radius: 50% !important;
            flex-shrink: 0 !important;
            display: inline-block !important;
            background: #94A3B8;
        }
        .kpi-card-cyan .kpi-accent-dot {
            background: #38BDF8 !important;
            box-shadow: 0 0 8px rgba(56, 189, 248, 0.65) !important;
        }
        .kpi-card-purple .kpi-accent-dot {
            background: #A855F7 !important;
            box-shadow: 0 0 8px rgba(168, 85, 247, 0.65) !important;
        }
        .kpi-card-emerald .kpi-accent-dot {
            background: #34D399 !important;
            box-shadow: 0 0 8px rgba(52, 211, 153, 0.65) !important;
        }
        .kpi-card-amber .kpi-accent-dot {
            background: #FBBF24 !important;
            box-shadow: 0 0 8px rgba(251, 191, 36, 0.65) !important;
        }
        .kpi-title-text {
            display: block !important;
            white-space: normal !important;
            word-break: break-word !important;
            overflow: visible !important;
        }
        .kpi-card-cyan .kpi-title-text { color: #BAE6FD !important; }
        .kpi-card-purple .kpi-title-text { color: #DDD6FE !important; }
        .kpi-card-emerald .kpi-title-text { color: #A7F3D0 !important; }
        .kpi-card-amber .kpi-title-text { color: #FDE68A !important; }
        .kpi-status-pill {
            font-size: 0.66rem !important;
            font-weight: 500 !important;
            padding: 0 !important;
            border-radius: 0 !important;
            background: transparent !important;
            border: none !important;
            color: #94A3B8 !important;
            white-space: nowrap !important;
            flex-shrink: 0 !important;
            letter-spacing: 0.01em;
            display: inline-flex !important;
            align-items: center !important;
            gap: 3px !important;
            text-shadow: none !important;
        }
        .kpi-val {
            font-size: clamp(1.20rem, 1.44vw, 1.50rem);
            font-weight: 700 !important;
            color: #F8FAFC !important;
            letter-spacing: -0.02em;
            font-variant-numeric: tabular-nums;
            line-height: 1.24 !important;
            margin: 3px 0 !important;
            text-shadow: none !important;
            white-space: normal !important;
            overflow: visible !important;
            overflow-wrap: anywhere !important;
            word-break: break-word !important;
            display: block !important;
            width: 100% !important;
            flex-shrink: 0 !important;
        }
        .kpi-val-lg {
            font-size: clamp(1.24rem, 1.45vw, 1.50rem) !important;
        }
        .kpi-val-md {
            font-size: clamp(1.04rem, 1.20vw, 1.22rem) !important;
            letter-spacing: -0.015em;
        }
        .kpi-val-sm {
            font-size: clamp(0.92rem, 1.04vw, 1.06rem) !important;
            letter-spacing: -0.01em;
            line-height: 1.3 !important;
        }
        .kpi-delta-tag {
            font-size: 0.68rem !important;
            font-weight: 600 !important;
            padding: 2px 7px !important;
            border-radius: 6px !important;
            background: rgba(255, 255, 255, 0.07);
            color: #CBD5E1;
            border: 1px solid rgba(255, 255, 255, 0.12);
            font-variant-numeric: tabular-nums;
            white-space: normal !important;
            word-break: break-word !important;
            max-width: 100% !important;
            line-height: 1.3 !important;
            display: inline-block !important;
            text-shadow: none !important;
        }
        .kpi-delta-up {
            background: rgba(16, 185, 129, 0.16) !important;
            color: #34D399 !important;
            border: 1px solid rgba(16, 185, 129, 0.34) !important;
        }
        .kpi-delta-down {
            background: rgba(239, 68, 68, 0.16) !important;
            color: #F87171 !important;
            border: 1px solid rgba(239, 68, 68, 0.34) !important;
        }
        .kpi-delta-warn {
            background: rgba(245, 158, 11, 0.16) !important;
            color: #FBBF24 !important;
"""
