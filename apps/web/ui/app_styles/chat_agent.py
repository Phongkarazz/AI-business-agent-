"""Claude / Antigravity style chat message hierarchy and frosted input bar."""

APP_CSS_CHAT_AGENT = """
<style>
    /* Modern Agent Conversation Stream: Flat Assistant Canvas + Compact User Pill */
    [data-testid="stChatMessage"] {
        background: transparent !important;
        border: none !important;
        border-radius: 0 !important;
        padding: 0.75rem 0 !important;
        gap: 0.75rem !important;
        max-width: 100% !important;
        width: 100% !important;
        box-shadow: none !important;
    }

    /* User message pill (Claude / Antigravity compact elevated surface) */
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]),
    [data-testid="stChatMessage"]:has(.vx-user-msg) {
        padding-top: 1.05rem !important;
        padding-bottom: 0.35rem !important;
        align-items: center !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"],
    [data-testid="stChatMessage"]:has(.vx-user-msg) [data-testid="stChatMessageContent"] {
        background: transparent !important;
        border: none !important;
        padding: 0 !important;
        margin: 0 !important;
        width: 100% !important;
        max-width: 100% !important;
        min-width: 0 !important;
        box-shadow: none !important;
        display: flex !important;
        align-items: center !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stMarkdownContainer"],
    [data-testid="stChatMessage"]:has(.vx-user-msg) [data-testid="stMarkdownContainer"] {
        margin: 0 !important;
        padding: 0 !important;
        width: auto !important;
        max-width: min(var(--vx-prose-measure, 78ch), 94%) !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stMarkdownContainer"] p,
    [data-testid="stChatMessage"]:has(.vx-user-msg) [data-testid="stMarkdownContainer"] p {
        margin: 0 !important;
        color: #F1F5F9 !important;
        font-size: 0.96rem !important;
        line-height: 1.45 !important;
        font-weight: 500 !important;
    }
    .vx-user-msg {
        display: inline-block;
        background: var(--vx-bg-user-pill, #1A2234);
        border: 1px solid var(--vx-border-subtle, rgba(255, 255, 255, 0.09));
        border-radius: 14px;
        padding: 10px 16px;
        color: #F1F5F9;
        font-size: 0.96rem;
        line-height: 1.45;
        font-weight: 500;
        overflow-wrap: anywhere;
        max-width: min(var(--vx-prose-measure, 78ch), 94%);
    }

    /* Subtle compact avatars */
    [data-testid="stChatMessageAvatarUser"],
    [data-testid="stChatMessageAvatarAssistant"] {
        width: 28px !important;
        height: 28px !important;
        min-width: 28px !important;
        border-radius: 8px !important;
        margin-top: 2px !important;
    }

    /* Assistant flat full-width canvas: comfortable 78ch prose, 100% wide data artifacts */
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stChatMessageContent"] {
        background: transparent !important;
        border: none !important;
        padding: 0 !important;
        width: 100% !important;
        max-width: 100% !important;
        min-width: 0 !important;
    }
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stMarkdownContainer"] > p,
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stMarkdownContainer"] > ul,
    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) [data-testid="stMarkdownContainer"] > ol {
        max-width: var(--vx-prose-measure, 78ch);
        line-height: 1.62;
    }

    /* Keep analytical artifacts full-width across the 1480px workspace canvas */
    [data-testid="stChatMessage"] .stTabs,
    [data-testid="stChatMessage"] [data-testid="stDataFrame"],
    [data-testid="stChatMessage"] [data-testid="stPlotlyChart"],
    [data-testid="stChatMessage"] [data-testid="stExpander"],
    [data-testid="stChatMessage"] .vx-wide-block,
    [data-testid="stChatMessage"] .vx-table-toolbar,
    [data-testid="stChatMessage"] div[data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) {
        max-width: 100% !important;
        width: 100% !important;
    }

    /* Minimal Veraxus Assistant Header */
    .vx-agent-hdr {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        margin: 0 0 8px 0;
        padding: 2px 0;
        color: #94A3B8;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.01em;
    }
    .vx-agent-hdr-name {
        color: #E2E8F0;
        font-weight: 700;
        letter-spacing: -0.01em;
    }

    /* DataFrame Toolbar & Row Count Badge */
    .vx-table-toolbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        flex-wrap: wrap;
        margin: 6px 0 6px 0;
    }
    .vx-row-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-size: 0.76rem;
        font-weight: 500;
        color: #94A3B8;
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 6px;
        padding: 4px 10px;
        font-variant-numeric: tabular-nums;
    }

    /* Modern Frosted-Glass Bottom Chat Input Bar */
    [data-testid="stBottom"],
    [data-testid="stBottomBlockContainer"] {
        background: linear-gradient(180deg, rgba(11, 13, 18, 0) 0%, rgba(11, 13, 18, 0.88) 28%, rgba(11, 13, 18, 0.96) 100%) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        padding-top: 10px !important;
        padding-bottom: max(12px, env(safe-area-inset-bottom)) !important;
    }
    [data-testid="stChatInput"] {
        max-width: 960px !important;
        width: 100% !important;
        margin: 0 auto !important;
        border-radius: 16px !important;
        background: #121621 !important;
        border: 1px solid rgba(255, 255, 255, 0.11) !important;
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.28) !important;
        transition: border-color 0.18s ease, box-shadow 0.18s ease !important;
    }
    [data-testid="stChatInput"]:hover {
        border-color: rgba(255, 255, 255, 0.19) !important;
    }
    [data-testid="stChatInput"]:focus-within {
        border-color: rgba(59, 130, 246, 0.72) !important;
        box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.14), 0 8px 28px rgba(0, 0, 0, 0.34) !important;
    }
    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] [data-baseweb="textarea"],
    [data-testid="stChatInput"] [data-baseweb="base-input"],
    [data-testid="stChatInput"] .react-aria-TextField,
    [data-testid="stChatInput"] [data-testid="stChatInputTextArea"] {
        background: transparent !important;
        background-color: transparent !important;
        border: 0 none transparent !important;
        box-shadow: none !important;
        outline: none !important;
    }
    [data-testid="stChatInput"] textarea {
        background: transparent !important;
        border: none !important;
        box-shadow: none !important;
        color: #F8FAFC !important;
        font-size: 0.95rem !important;
        line-height: 1.45 !important;
    }
    /* Prevent follow-up buttons from cramming text */
    .vx-followup-wrap .stButton > button,
    [class*="st-key-vx_followup_"] .stButton > button {
        justify-content: flex-start !important;
        text-align: left !important;
        white-space: normal !important;
        line-height: 1.38 !important;
        min-height: 44px !important;
        height: 100% !important;
        padding: 9px 13px !important;
        font-size: 0.83rem !important;
        font-weight: 500 !important;
        color: #CBD5E1 !important;
        background: #11141C !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        border-radius: 10px !important;
    }
    .vx-followup-wrap .stButton > button:hover,
    [class*="st-key-vx_followup_"] .stButton > button:hover {
        border-color: rgba(59, 130, 246, 0.48) !important;
        background: #151924 !important;
        color: #F8FAFC !important;
    }

    /* Antigravity-style centered dark modal (@st.dialog) */
    div[data-testid="stDialog"] div[role="dialog"] {
        background: #141822 !important;
        border: 1px solid rgba(255, 255, 255, 0.10) !important;
        border-radius: 16px !important;
        box-shadow: 0 24px 64px rgba(0, 0, 0, 0.55) !important;
    }
    div[data-testid="stDialog"] div[role="dialog"] h2 {
        color: #F8FAFC !important;
        font-size: 1.05rem !important;
        font-weight: 600 !important;
        letter-spacing: -0.01em !important;
    }
    div[class*="st-key-vx_cp_seg"] {
        background: rgba(255, 255, 255, 0.04) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 10px !important;
        padding: 4px !important;
        margin-bottom: 10px !important;
    }
</style>
"""
