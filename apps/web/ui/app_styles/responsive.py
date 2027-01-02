"""Responsive dual-zone width system and mobile-first breakpoints."""

APP_CSS_RESPONSIVE = """
<style>
    /* Reset global tabs to 100% width so Chat BI Tabs, DataFrames & Charts use full canvas */
    .stTabs {
        max-width: 100% !important;
        width: 100% !important;
        margin: 0 !important;
    }

    /* Strictly scope narrow centered layout to Welcome Starter screen only */
    .st-key-vx_welcome_starter,
    div[data-testid="stVerticalBlock"]:has(> .stElementContainer .vx-welcome-marker) {
        max-width: var(--vx-canvas-welcome, 960px) !important;
        width: 100% !important;
        margin: 0 auto !important;
        padding-top: clamp(0.5rem, 6vh, 4rem) !important;
    }
    .st-key-vx_welcome_starter .stTabs,
    .st-key-vx_welcome_starter form[data-testid="stForm"],
    .st-key-vx_welcome_starter .prompt-tab-intro {
        max-width: 880px !important;
        margin-left: auto !important;
        margin-right: auto !important;
    }

    /* Scope Settings / Onboarding cleanly at focused 1040px reading width */
    .st-key-vx_view_settings {
        max-width: 1080px !important;
        width: 100% !important;
        margin: 0 auto !important;
    }

    /* Swipeable horizontal pill tabs across all screen sizes */
    .stTabs [data-baseweb="tab-list"] {
        overflow-x: auto !important;
        overflow-y: hidden !important;
        flex-wrap: nowrap !important;
        scrollbar-width: none !important;
        -webkit-overflow-scrolling: touch;
        gap: 6px !important;
        margin-bottom: 14px !important;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08) !important;
    }
    .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar {
        display: none !important;
    }
    .stTabs [data-baseweb="tab"] {
        flex: 0 0 auto !important;
        white-space: nowrap !important;
        padding: 8px 14px !important;
        border-radius: 8px 8px 0 0 !important;
        font-size: 0.86rem !important;
        font-weight: 500 !important;
        color: #94A3B8 !important;
    }
    .stTabs [aria-selected="true"] {
        color: #F8FAFC !important;
        font-weight: 600 !important;
        border-bottom: 2px solid #3B82F6 !important;
    }

    /* Reclaim 100% viewport width whenever sidebar is collapsed on any screen */
    section[data-testid="stSidebar"][aria-expanded="false"] {
        min-width: 0 !important;
        width: 0 !important;
        max-width: 0 !important;
        flex: 0 0 0px !important;
        flex-basis: 0 !important;
        overflow: hidden !important;
        border-right: none !important;
        transform: translateX(-100%) !important;
    }
    [data-testid="stMain"] {
        flex: 1 1 auto !important;
        min-width: 0 !important;
    }

    /* Prevent wide tables/charts from pushing page viewport wider than device */
    [data-testid="stPlotlyChart"],
    [data-testid="stDataFrame"] {
        max-width: 100% !important;
        width: 100% !important;
        min-width: 0 !important;
    }
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {
        overflow-x: clip !important;
    }

    /* Desktop wide button nowrap strictly above tablet */
    @media (min-width: 769px) {
        .st-key-vx_welcome_starter form[data-testid="stForm"] .stButton > button {
            white-space: nowrap !important;
        }
        .st-key-vx_mobile_nav {
            display: none !important;
        }
    }

    /* Tablet Breakpoint (641px - 1024px): 2-column KPI grid & compact sidebar */
    @media (max-width: 1024px) and (min-width: 641px) {
        section[data-testid="stSidebar"][aria-expanded="true"] {
            width: 248px !important;
            min-width: 236px !important;
            max-width: 260px !important;
            flex: 0 0 248px !important;
        }
        .block-container,
        [data-testid="stMainBlockContainer"] {
            max-width: 100% !important;
            padding-left: 1.15rem !important;
            padding-right: 1.15rem !important;
        }
        div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]),
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) {
            flex-wrap: wrap !important;
            gap: 0.75rem !important;
        }
        div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) > div[data-testid="stColumn"],
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) > div[data-testid="stColumn"] {
            flex: 1 1 calc(50% - 10px) !important;
            min-width: calc(50% - 10px) !important;
        }
    }

    /* Mobile Breakpoint (<= 768px) */
    @media (max-width: 768px) {
        html, body, [data-testid="stAppViewContainer"] {
            overflow-x: clip !important;
        }

        /* Sidebar opens cleanly as fixed overlay drawer on phones without squeezing main */
        section[data-testid="stSidebar"][aria-expanded="true"] {
            position: fixed !important;
            top: 0 !important;
            left: 0 !important;
            height: 100vh !important;
            height: 100dvh !important;
            z-index: 1000001 !important;
            min-width: 0 !important;
            width: min(85vw, 320px) !important;
            max-width: 85vw !important;
            box-shadow: 12px 0 32px rgba(0, 0, 0, 0.55) !important;
        }
        section[data-testid="stSidebar"] [data-testid="stSidebarContent"],
        section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
            padding-left: 1rem !important;
            padding-right: 0.9rem !important;
        }

        /* Safe top padding so fixed sidebar expand button never overlaps page titles */
        .block-container,
        [data-testid="stMainBlockContainer"] {
            max-width: 100% !important;
            padding-top: 3.5rem !important;
            padding-left: 0.75rem !important;
            padding-right: 0.75rem !important;
            padding-bottom: 5.5rem !important;
        }
        .st-key-vx_welcome_starter {
            padding-top: 0.5rem !important;
        }
        .hero-title {
            font-size: clamp(1.75rem, 7vw, 2.25rem) !important;
        }

        /* Compact avatars maximize mobile reading/table width */
        [data-testid="stChatMessage"] {
            gap: 0.4rem !important;
            padding: 0.5rem 0 !important;
        }
        [data-testid="stChatMessageAvatarUser"],
        [data-testid="stChatMessageAvatarAssistant"] {
            width: 24px !important;
            height: 24px !important;
            min-width: 24px !important;
        }
        [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"],
        [data-testid="stChatMessage"]:has(.vx-user-msg) [data-testid="stChatMessageContent"] {
            max-width: 96% !important;
            padding: 9px 13px !important;
        }

        /* Stack main-area multi-column layouts vertically on phones (KPI rows keep 2x2 on 641-1024px tablet and 1-col on <=640px) */
        [data-testid="stMain"] div[data-testid="stHorizontalBlock"]:not([class*="st-key-vx_keep_row_"]):not(.st-key-vx_mobile_nav *):not(.st-key-vx_cp_seg *):not([data-testid="stForm"] *):not(:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber, [data-testid="stMetric"])) {
            flex-wrap: wrap !important;
            gap: 0.55rem !important;
        }
        [data-testid="stMain"] div[data-testid="stHorizontalBlock"]:not([class*="st-key-vx_keep_row_"]):not(.st-key-vx_mobile_nav *):not(.st-key-vx_cp_seg *):not([data-testid="stForm"] *):not(:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber, [data-testid="stMetric"])) > div[data-testid="stColumn"] {
            flex: 1 1 100% !important;
            min-width: 100% !important;
        }
        /* Keep Welcome Option A single-border composer on 1 horizontal row on mobile */
        [data-testid="stMain"] .st-key-vx_welcome_starter [data-testid="stForm"] div[data-testid="stHorizontalBlock"] {
            flex-wrap: nowrap !important;
            gap: 6px !important;
        }
        [data-testid="stMain"] .st-key-vx_welcome_starter [data-testid="stForm"] div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:first-child {
            flex: 1 1 auto !important;
            min-width: 0 !important;
            width: auto !important;
        }
        [data-testid="stMain"] .st-key-vx_welcome_starter [data-testid="stForm"] div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:last-child {
            flex: 0 0 44px !important;
            min-width: 44px !important;
            max-width: 44px !important;
            width: 44px !important;
        }

        /* Accessible touch targets (>= 44px) and wrap-safe labels across all main controls */
        section[data-testid="stMain"] .stButton > button,
        section[data-testid="stMain"] .stDownloadButton > button,
        section[data-testid="stMain"] .stLinkButton > a,
        section[data-testid="stMain"] [data-testid="stPopover"] > button,
        section[data-testid="stMain"] [data-testid="stFormSubmitButton"] > button,
        section[data-testid="stMain"] [data-testid="stBaseButton-primary"],
        section[data-testid="stMain"] [data-testid="stBaseButton-secondary"],
        section[data-testid="stMain"] [data-testid="stTabsContent"] .stButton > button,
        section[data-testid="stMain"] [data-testid="stTabsContent"] .stDownloadButton > button,
        section[data-testid="stMain"] [data-testid="stChatMessage"] button,
        [data-testid="stMain"] .stButton button,
        [data-testid="stMain"] .stDownloadButton button,
        [data-testid="stMain"] [data-testid="stPopover"] button,
        .st-key-vx_welcome_starter div[data-testid="stTabsContent"] div[data-testid="stVerticalBlockBorderWrapper"] .stButton > button,
        [data-testid="stExpandSidebarButton"],
        [data-testid="stExpandSidebarButton"] > button {
            min-height: 44px !important;
            min-width: 44px !important;
            height: auto !important;
            white-space: normal !important;
            line-height: 1.32 !important;
            word-break: normal !important;
            overflow-wrap: break-word !important;
        }

        /* Clean text-wrapping hygiene: prevent 1-word-per-line squeezes & badge wraps */
        [data-testid="stMain"] h1,
        [data-testid="stMain"] h2,
        [data-testid="stMain"] h3,
        [data-testid="stMain"] p,
        [data-testid="stMarkdownContainer"] {
            word-break: normal !important;
            overflow-wrap: break-word !important;
            hyphens: none !important;
            min-width: 0 !important;
        }
        .vx-row-badge {
            white-space: nowrap !important;
            flex-shrink: 0 !important;
        }

        /* Mobile dialogs stay bounded within viewport height & stack inner columns */
        div[data-testid="stDialog"] div[role="dialog"] {
            width: min(94vw, 460px) !important;
            max-width: 94vw !important;
            max-height: 88dvh !important;
            overflow-y: auto !important;
        }
        div[data-testid="stDialog"] div[data-testid="stHorizontalBlock"]:not(.st-key-vx_cp_seg *) {
            flex-wrap: wrap !important;
            gap: 0.5rem !important;
        }
        div[data-testid="stDialog"] div[data-testid="stHorizontalBlock"]:not(.st-key-vx_cp_seg *) > div[data-testid="stColumn"] {
            flex: 1 1 100% !important;
            min-width: 100% !important;
        }

        /* Mobile Fixed Bottom Navigation Bar (5 compact thumb-friendly tabs) */
        .st-key-vx_mobile_nav {
            position: fixed !important;
            left: 0 !important;
            right: 0 !important;
            bottom: 0 !important;
            z-index: 1000010 !important;
            background: rgba(15, 18, 25, 0.96) !important;
            backdrop-filter: blur(14px) !important;
            -webkit-backdrop-filter: blur(14px) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.09) !important;
            padding: 6px 8px max(8px, env(safe-area-inset-bottom)) 8px !important;
            margin: 0 !important;
        }
        .st-key-vx_mobile_nav div[data-testid="stHorizontalBlock"] {
            display: flex !important;
            flex-direction: row !important;
            flex-wrap: nowrap !important;
            gap: 4px !important;
            margin: 0 !important;
        }
        .st-key-vx_mobile_nav div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
            flex: 1 1 0 !important;
            min-width: 0 !important;
            width: auto !important;
        }
        .st-key-vx_mobile_nav .stButton > button {
            min-height: 44px !important;
            min-width: 0 !important;
            padding: 6px 4px !important;
            font-size: 0.72rem !important;
            font-weight: 600 !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            text-overflow: ellipsis !important;
            border-radius: 10px !important;
            justify-content: center !important;
        }

        /* Reserve space above fixed bottom nav for chat input & scrollable content */
        .block-container,
        [data-testid="stMainBlockContainer"] {
            padding-bottom: calc(8.5rem + env(safe-area-inset-bottom)) !important;
        }

        /* Swipeable mobile pill tabs */
        .stTabs [data-baseweb="tab"] {
            padding: 8px 12px !important;
            min-height: 40px !important;
            font-size: 0.82rem !important;
        }

        /* Mobile full-width chat input + safe area inset lifted above bottom nav */
        [data-testid="stChatInput"] {
            max-width: 100% !important;
            border-radius: 12px !important;
        }
        [data-testid="stBottom"],
        [data-testid="stBottomBlockContainer"] {
            bottom: calc(60px + env(safe-area-inset-bottom)) !important;
            padding-left: 0.65rem !important;
            padding-right: 0.65rem !important;
            padding-bottom: 8px !important;
        }

        /* Responsive Plotly scroll guard */
        [data-testid="stPlotlyChart"] {
            overflow-x: auto !important;
            -webkit-overflow-scrolling: touch;
        }
    }

    /* Small Phone Breakpoint (<= 640px): 1-column full-width KPI cards */
    @media (max-width: 640px) {
        div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) > div[data-testid="stColumn"],
        div[data-testid="stHorizontalBlock"]:has(.kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber) > div[data-testid="stColumn"] {
            flex: 1 1 100% !important;
            min-width: 100% !important;
        }
        .kpi-card-cyan, .kpi-card-purple, .kpi-card-emerald, .kpi-card-amber {
            min-height: 138px !important;
        }
    }
</style>
"""
