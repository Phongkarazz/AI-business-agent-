"""Main Veraxus app CSS part 2."""

APP_CSS_PART_2 = """        line-height: 1.5;
        max-width: 640px;
        margin: 0 auto 18px auto;
        font-weight: 400;
    }

    /* 3 Thẻ Trạng thái Hệ thống Live Snapshot */
    .micro-trust-ribbon {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 10px;
        margin: 4px auto 24px auto;
        font-size: 0.78rem;
        color: #94A3B8;
        font-weight: 500;
    }
    .micro-trust-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #11141C;
        border: 1px solid rgba(255, 255, 255, 0.08);
        padding: 4px 11px;
        border-radius: 9999px;
        font-size: 0.75rem;
        color: #CBD5E1;
        transition: border-color 0.15s ease;
    }
    .micro-trust-pill:hover {
        background: #161A24;
        border-color: rgba(255, 255, 255, 0.16);
        color: #F8FAFC;
    }
    .health-card-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 6px;
    }
    .health-card-title {
        font-size: 0.75rem;
        font-weight: 600;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .health-badge {
        font-size: 0.72rem;
        font-weight: 600;
        padding: 2px 8px;
        border-radius: 6px;
        white-space: nowrap;
    }
    .health-badge-green {
        background: rgba(16, 185, 129, 0.1);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.2);
    }
    .health-badge-blue {
        background: rgba(59, 130, 246, 0.1);
        color: #60A5FA;
        border: 1px solid rgba(59, 130, 246, 0.2);
    }
    .health-badge-purple {
        background: rgba(139, 92, 246, 0.1);
        color: #A78BFA;
        border: 1px solid rgba(139, 92, 246, 0.2);
    }
    .health-card-value {
        font-size: 1.15rem;
        font-weight: 700;
        color: #F8FAFC !important;
        line-height: 1.35;
        margin: 4px 0 2px 0;
        letter-spacing: -0.015em;
        white-space: normal;
        overflow: visible;
        overflow-wrap: anywhere;
        word-break: break-word;
    }
    .health-card-sub {
        font-size: 0.78rem;
        color: #94A3B8;
        line-height: 1.35;
    }

    /* Welcome Starter Search Form (scoped to Welcome container, never global forms) */
    .st-key-vx_welcome_starter form[data-testid="stForm"] {
        border: none !important;
        padding: 0 !important;
        background: transparent !important;
        margin: 16px auto 20px auto !important;
        max-width: 880px !important;
        width: 100% !important;
    }
    form[data-testid="stForm"] {
        border: none !important;
        padding: 0 !important;
        background: transparent !important;
        width: 100% !important;
    }
    form[data-testid="stForm"] div[data-testid="stTextInput"] {
        margin-bottom: 0 !important;
    }
    form[data-testid="stForm"] div[data-testid="stTextInput"] div[data-baseweb="input"],
    form[data-testid="stForm"] div[data-testid="stTextInput"] div[data-baseweb="base-input"] {
        border-radius: 12px !important;
        background-color: #11141C !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25) !important;
        transition: border-color 0.15s ease, box-shadow 0.15s ease !important;
    }
    form[data-testid="stForm"] div[data-testid="stTextInput"] div[data-baseweb="input"]:hover,
    form[data-testid="stForm"] div[data-testid="stTextInput"] div[data-baseweb="base-input"]:hover {
        border-color: rgba(255, 255, 255, 0.22) !important;
    }
    form[data-testid="stForm"] div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within,
    form[data-testid="stForm"] div[data-testid="stTextInput"] div[data-baseweb="base-input"]:focus-within {
        border-color: #3B82F6 !important;
        box-shadow: 0 0 0 2px rgba(59, 130, 246, 0.25) !important;
    }
    form[data-testid="stForm"] div[data-testid="stTextInput"] input {
        height: 48px !important;
        min-height: 48px !important;
        border-radius: 12px !important;
        background-color: transparent !important;
        border: none !important;
        font-size: 0.98rem !important;
        padding: 0 18px !important;
        color: #F8FAFC !important;
        box-shadow: none !important;
    }
    form[data-testid="stForm"] .stButton > button {
        height: 48px !important;
        min-height: 48px !important;
        border-radius: 12px !important;
        font-size: 0.92rem !important;
        font-weight: 600 !important;
        background: #2563EB !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        color: #FFFFFF !important;
        box-shadow: none !important;
        transition: background-color 0.15s ease !important;
    }
    form[data-testid="stForm"] .stButton > button:hover {
        background: #3B82F6 !important;
        color: #FFFFFF !important;
        box-shadow: none !important;
        transform: none !important;
    }
    /* Ẩn dòng chữ watermark submit instructions của Streamlit để thanh search đạt độ tinh gọn tuyệt đối */
    div[data-testid="InputInstructions"],
    span[data-testid="stFormSubmitInstructions"] {
        display: none !important;
        visibility: hidden !important;
        height: 0px !important;
    }

    /* Welcome Starter Tabs Intro (full-width Tabs styling lives in responsive.py) */
    .prompt-tab-intro {
        margin: 18px auto 10px auto;
        max-width: 880px;
        font-size: 0.86rem;
        font-weight: 600;
        color: #94A3B8 !important;
        display: flex;
        align-items: center;
        gap: 6px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        margin-bottom: 14px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }
    .stTabs [data-baseweb="tab"] {
        padding: 8px 14px;
        border-radius: 8px 8px 0 0;
        font-size: 0.86rem;
        font-weight: 500;
        color: #94A3B8 !important;
    }
    .stTabs [aria-selected="true"] {
        color: #F8FAFC !important;
        font-weight: 600 !important;
        border-bottom: 2px solid #3B82F6 !important;
    }

    /* Starter Prompt Action Cards (scoped strictly to Welcome starter tabs) */
    .st-key-vx_welcome_starter div[data-testid="stTabsContent"] div[data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 12px !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        background: #11141C !important;
        padding: 14px 16px !important;
        transition: border-color 0.15s ease, background-color 0.15s ease !important;
        box-shadow: none !important;
        min-height: 142px !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: space-between !important;
    }
    .st-key-vx_welcome_starter div[data-testid="stTabsContent"] div[data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: rgba(255, 255, 255, 0.18) !important;
        background: #151924 !important;
        box-shadow: none !important;
        transform: none;
    }
    .st-key-vx_welcome_starter div[data-testid="stTabsContent"] div[data-testid="stVerticalBlockBorderWrapper"] .stButton > button {
        min-height: 38px !important;
        height: auto !important;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        background-color: #171C28 !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        color: #E2E8F0 !important;
        box-shadow: none !important;
    }
    .st-key-vx_welcome_starter div[data-testid="stTabsContent"] div[data-testid="stVerticalBlockBorderWrapper"] .stButton > button:hover {
        background-color: #2563EB !important;
        color: #FFFFFF !important;
        border-color: #2563EB !important;
        box-shadow: none !important;
    }

    /* Minimalist 3-dot Orbiting Loading Indicator & Clean Popover Styling */
    .vx-loading-bar {
        display: inline-flex;
        align-items: center;
        gap: 10px;
        padding: 8px 2px;
        margin: 4px 0;
    }
    .vx-orbit-dots {
        position: relative;
        display: inline-block;
        width: 16px;
        height: 16px;
        flex-shrink: 0;
        animation: vx-spin 1.05s linear infinite;
    }
    .vx-orbit-dots > span {
        position: absolute;
        width: 4px;
        height: 4px;
        border-radius: 50%;
        background: #60A5FA;
    }
    .vx-orbit-dots > span:nth-child(1) {
        top: 0.8px;
        left: 6px;
        opacity: 1;
    }
    .vx-orbit-dots > span:nth-child(2) {
        top: 8.6px;
        left: 10.5px;
        opacity: 0.62;
    }
    .vx-orbit-dots > span:nth-child(3) {
        top: 8.6px;
        left: 1.5px;
        opacity: 0.32;
    }
    .vx-loading-text {
        color: #94A3B8;
        font-size: 0.88rem;
        font-weight: 450;
        line-height: 1.4;
    }
    @keyframes vx-spin {
        to { transform: rotate(360deg); }
    }
    @media (prefers-reduced-motion: reduce) {
        .vx-orbit-dots {
            animation: none;
        }
    }
    [data-testid="stPopover"] > button {
        background-color: #161A24 !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 8px !important;
        color: #94A3B8 !important;
        min-height: 40px !important;
        height: auto !important;
        padding: 6px 10px !important;
        box-shadow: none !important;
        transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease !important;
    }
    [data-testid="stPopover"] > button:hover {
        border-color: rgba(255, 255, 255, 0.18) !important;
        background-color: #1E2433 !important;
        color: #F8FAFC !important;
    }
    [data-testid="stPopover"] > button svg {
        width: 14px !important;
        height: 14px !important;
        opacity: 0.55 !important;
    }
</style>
"""
