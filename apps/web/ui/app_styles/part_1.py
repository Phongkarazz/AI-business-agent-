"""Main Veraxus app CSS part 1."""

APP_CSS_PART_1 = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700;800&display=swap');
    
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
    
    /* Global Dark Neutral SaaS Theme (Linear / Vercel / Stripe Aesthetic) */
    :root {
        --vx-bg-page: #0B0D12;
        --vx-bg-sidebar: #0F1219;
        --vx-bg-surface: #11141C;
        --vx-bg-elevated: #171B26;
        --vx-border: rgba(255, 255, 255, 0.08);
        --vx-border-hover: rgba(255, 255, 255, 0.16);
        --vx-text-primary: #F8FAFC;
        --vx-text-secondary: #94A3B8;
        --vx-text-muted: #64748B;
        --vx-accent: #2563EB;
        --vx-accent-hover: #3B82F6;
        --vx-positive: #10B981;
        --vx-warning: #F59E0B;
        --vx-negative: #EF4444;
    }
    .stApp {
        background-color: #0B0D12 !important;
        color: #F8FAFC !important;
    }

    /* Ẩn thanh Chrome thừa mặc định của Streamlit nhưng BẢO VỆ nút mở/đóng Sidebar */
    #MainMenu,
    [data-testid="stMainMenu"],
    footer,
    .stDeployButton,
    [data-testid="stAppDeployButton"],
    [data-testid="stToolbarActions"],
    [data-testid="stToolbarActionButton"],
    div[data-testid="stDecoration"],
    div[data-testid="stStatusWidget"] {
        display: none !important;
        visibility: hidden !important;
    }
    header { background-color: transparent !important; }

    /* Nút mở/đóng Sidebar tinh gọn, trực quan, luôn bấm được */
    [data-testid="stExpandSidebarButton"] {
        visibility: visible !important;
        display: inline-flex !important;
        opacity: 1 !important;
        position: fixed !important;
        top: 14px !important;
        left: 14px !important;
        z-index: 999999 !important;
        background: #11141C !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        border-radius: 8px !important;
        box-shadow: none !important;
        cursor: pointer !important;
    }
    [data-testid="stSidebarCollapseButton"] {
        visibility: visible !important;
        display: inline-flex !important;
        opacity: 1 !important;
    }

    /* Tinh chỉnh Sidebar - Dark Neutral (#0F1219) sắc nét & phân tách nhẹ nhàng */
    section[data-testid="stSidebar"] {
        border-right: 1px solid rgba(255, 255, 255, 0.07) !important;
        background-color: #0F1219 !important;
        min-width: 300px !important;
    }
    section[data-testid="stSidebar"] [data-testid="stSidebarContent"],
    section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
        background-color: #0F1219 !important;
        padding-left: 1.4rem !important;
        padding-right: 1.2rem !important;
        padding-top: 1.1rem !important;
    }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
    section[data-testid="stSidebar"] .stCaption {
        color: #E2E8F0 !important;
        margin-left: 0 !important;
        padding-left: 2px !important;
    }

    /* Tối ưu khoảng đệm trên cùng & Căn giữa cân xứng khi full màn hình */
    .block-container {
        padding-top: 1.4rem !important;
        padding-bottom: 2.8rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        max-width: 1040px !important;
        margin-left: auto !important;
        margin-right: auto !important;
    }
    
    /* Thẻ Chỉ số Điều hành (Executive KPI Cards) - Flat Neutral Surface, Full Visibility & Equal Row Height */
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) {
        align-items: stretch !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) > div[data-testid="stColumn"] {
        display: flex !important;
        flex-direction: column !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) > div[data-testid="stColumn"] > div,
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) div[data-testid="stVerticalBlockBorderWrapper"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) div[data-testid="stVerticalBlockBorderWrapper"] > div,
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) div[data-testid="stVerticalBlock"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) div[data-testid="stLayoutWrapper"],
    div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) div[data-testid="stElementContainer"] {
        display: flex !important;
        flex-direction: column !important;
        flex: 1 1 auto !important;
        height: 100% !important;
        width: 100% !important;
    }
    @media (max-width: 960px) {
        div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) {
            flex-wrap: wrap !important;
        }
        div[data-testid="stHorizontalBlock"]:has(div[data-testid="stMetric"]) > div[data-testid="stColumn"] {
            flex: 1 1 calc(50% - 12px) !important;
            min-width: calc(50% - 12px) !important;
        }
    }
    div[data-testid="stMetric"] {
        background-color: #11141C !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        padding: 12px 14px !important;
        border-radius: 12px !important;
        box-shadow: none !important;
        transition: border-color 0.15s ease, background-color 0.15s ease;
        min-width: 0 !important;
        height: 100% !important;
        box-sizing: border-box !important;
        overflow: visible !important;
        display: flex !important;
        flex-direction: column !important;
        justify-content: flex-start !important;
        gap: 4px !important;
    }
    div[data-testid="stMetric"]:hover {
        border-color: rgba(255, 255, 255, 0.16) !important;
        background-color: #151924 !important;
        box-shadow: none !important;
    }
    div[data-testid="stMetricLabel"] {
        font-size: clamp(0.72rem, 0.88vw, 0.78rem) !important;
        font-weight: 600 !important;
        color: #94A3B8 !important;
        letter-spacing: 0.01em;
        margin-bottom: 2px;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        overflow-wrap: anywhere !important;
        word-break: break-word !important;
    }
    div[data-testid="stMetricLabel"] > div,
    div[data-testid="stMetricLabel"] p {
        font-size: clamp(0.72rem, 0.88vw, 0.78rem) !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        overflow-wrap: anywhere !important;
        word-break: break-word !important;
        line-height: 1.32 !important;
        color: #94A3B8 !important;
    }
    div[data-testid="stMetricValue"] {
        font-size: clamp(1.06rem, 1.28vw, 1.28rem) !important;
        font-weight: 700 !important;
        color: #F8FAFC !important;
        letter-spacing: -0.01em;
        font-variant-numeric: tabular-nums;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        overflow-wrap: anywhere !important;
        word-break: break-word !important;
        line-height: 1.28 !important;
    }
    div[data-testid="stMetricValue"] > div {
        font-size: inherit !important;
        font-variant-numeric: tabular-nums;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        overflow-wrap: anywhere !important;
        word-break: break-word !important;
        color: #F8FAFC !important;
    }
    div[data-testid="stMetricDelta"],
    div[data-testid="stMetricDelta"] > div {
        font-size: 0.76rem !important;
        font-weight: 600 !important;
        font-variant-numeric: tabular-nums;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: clip !important;
        overflow-wrap: anywhere !important;
        word-break: break-word !important;
        line-height: 1.35 !important;
    }
    [data-testid="stDataFrame"] {
        font-variant-numeric: tabular-nums;
    }

    /* Hệ thống Nút bấm Chuẩn SaaS Blue (#2563EB) - Tối giản, Không Phát Sáng */
    .stButton > button {
        border-radius: 8px !important;
        font-weight: 600 !important;
        font-size: 0.86rem !important;
        line-height: 1.4 !important;
        padding: 8px 14px !important;
        min-height: 40px !important;
        height: auto !important;
        transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease !important;
        white-space: normal !important;
        word-break: break-word !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        text-align: center !important;
    }
    .stButton > button[kind="primary"] {
        background: #2563EB !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        color: #FFFFFF !important;
        box-shadow: none !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: #3B82F6 !important;
        color: #FFFFFF !important;
        box-shadow: none !important;
        transform: none !important;
    }
    .stButton > button[kind="secondary"] {
        background-color: #161A24 !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        color: #E2E8F0 !important;
        box-shadow: none !important;
    }
    .stButton > button[kind="secondary"]:hover {
        border-color: rgba(255, 255, 255, 0.18) !important;
        background-color: #1E2433 !important;
        color: #F8FAFC !important;
        box-shadow: none !important;
        transform: none !important;
    }

    /* Hero Section - Tối giản, Tập trung, Tỷ lệ Cân đối */
    .hero-container {
        text-align: center;
        padding: 10px 10px 6px 10px;
        max-width: 860px;
        margin: 0 auto;
    }
    .hero-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(255, 255, 255, 0.04);
        color: #94A3B8;
        border: 1px solid rgba(255, 255, 255, 0.1);
        padding: 4px 12px;
        border-radius: 9999px;
        font-size: 0.76rem;
        font-weight: 600;
        letter-spacing: 0.01em;
        margin-bottom: 10px;
        box-shadow: none;
    }
    .hero-badge-dot {
        width: 6px;
        height: 6px;
        border-radius: 50%;
        background: #10B981;
    }
    .hero-title {
        font-size: 2.35rem;
        font-weight: 800;
        color: #F8FAFC !important;
        letter-spacing: -0.03em;
        line-height: 1.2;
        margin-bottom: 6px;
    }
    .hero-subtitle {
        font-size: 1.02rem;
        color: #94A3B8 !important;
"""
