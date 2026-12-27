"""CRM Dashboard CSS part 2."""

CSS_PART_2 = """            border: 1px solid rgba(245, 158, 11, 0.34) !important;
        }
        .kpi-card-cyan .kpi-delta-neutral {
            background: rgba(56, 189, 248, 0.14) !important;
            color: #7DD3FC !important;
            border: 1px solid rgba(56, 189, 248, 0.30) !important;
        }
        .kpi-card-purple .kpi-delta-neutral {
            background: rgba(139, 92, 246, 0.16) !important;
            color: #C4B5FD !important;
            border: 1px solid rgba(139, 92, 246, 0.32) !important;
        }
        .kpi-card-emerald .kpi-delta-neutral {
            background: rgba(16, 185, 129, 0.14) !important;
            color: #6EE7B7 !important;
            border: 1px solid rgba(16, 185, 129, 0.30) !important;
        }
        .kpi-card-amber .kpi-delta-neutral {
            background: rgba(245, 158, 11, 0.15) !important;
            color: #FCD34D !important;
            border: 1px solid rgba(245, 158, 11, 0.30) !important;
        }
        .kpi-bench-wrap {
            width: 100% !important;
            margin-top: auto !important;
            padding-top: 6px !important;
            flex-shrink: 0 !important;
        }
        .kpi-bench-header {
            display: flex !important;
            justify-content: space-between !important;
            align-items: flex-end !important;
            gap: 6px !important;
            font-size: 0.69rem !important;
            font-weight: 500 !important;
            color: #94A3B8 !important;
            margin-bottom: 5px !important;
            width: 100% !important;
        }
        .kpi-bench-lbl {
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            word-break: break-word !important;
            line-height: 1.25 !important;
            min-width: 0 !important;
            flex: 1 1 0% !important;
            display: block !important;
            color: #94A3B8 !important;
            text-shadow: none !important;
        }
        .kpi-bench-pct {
            white-space: nowrap !important;
            flex: 0 0 auto !important;
            text-align: right !important;
            padding-left: 4px !important;
            font-size: 0.71rem !important;
            font-weight: 700 !important;
            font-variant-numeric: tabular-nums;
            color: #94A3B8;
            text-shadow: none !important;
        }
        .kpi-bench-track {
            width: 100% !important;
            height: 4px !important;
            background: rgba(255, 255, 255, 0.09) !important;
            border-radius: 999px !important;
            overflow: hidden !important;
            border: none !important;
        }
        .kpi-bench-fill {
            height: 100% !important;
            border-radius: 999px !important;
        }
        .kpi-sub {
            font-size: 0.71rem !important;
            font-weight: 500 !important;
            color: #94A3B8 !important;
            display: flex !important;
            align-items: center !important;
            column-gap: 6px !important;
            row-gap: 4px !important;
            flex-wrap: wrap !important;
            width: 100% !important;
            flex-shrink: 0 !important;
            margin: 2px 0 !important;
        }
        .kpi-sub-text {
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
            word-break: break-word !important;
            line-height: 1.35 !important;
            min-width: 105px !important;
            flex: 1 1 auto !important;
            color: #94A3B8 !important;
            font-weight: 500 !important;
            font-size: 0.71rem !important;
            text-shadow: none !important;
        }
        .kpi-badge {
            background: transparent !important;
            border: none !important;
            padding: 0 !important;
            border-radius: 0 !important;
            font-size: 0.66rem !important;
            font-weight: 600 !important;
            color: #64748B !important;
            letter-spacing: 0.03em;
            text-transform: uppercase;
            white-space: nowrap !important;
            flex-shrink: 0 !important;
            text-shadow: none !important;
        }

        /* Flat Dark Neutral Card Containers */
        .crm-card {
            background: #11141C;
            border-radius: 12px;
            padding: 16px 18px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            box-shadow: none;
            margin-bottom: 14px;
        }
        .crm-card-title {
            font-size: 0.96rem;
            font-weight: 600;
            color: #F8FAFC;
            letter-spacing: -0.01em;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        .crm-badge-neon {
            background: transparent;
            color: #64748B;
            border: none;
            padding: 0;
            border-radius: 0;
            font-size: 0.76rem;
            font-weight: 500;
            letter-spacing: 0.01em;
        }

        /* Interactive Navigation Cards (Uniform Height & Aligned Buttons) */
        .nav-hub-box {
            background: #11141C;
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 12px;
            padding: 16px 18px;
            transition: border-color 0.15s ease, background-color 0.15s ease;
            min-height: 125px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: none;
        }
        .nav-hub-box:hover {
            border-color: rgba(255, 255, 255, 0.18);
            background: #151924;
            box-shadow: none;
            transform: none;
        }
        .nav-hub-title {
            font-weight: 600;
            font-size: 0.96rem;
            color: #F8FAFC;
            margin-bottom: 6px;
            display: flex;
            align-items: center;
            gap: 8px;
            white-space: normal !important;
            overflow-wrap: anywhere !important;
            min-height: 26px !important;
            line-height: 1.35 !important;
        }
        .nav-hub-desc {
            font-size: 0.82rem;
            color: #94A3B8;
            line-height: 1.45;
            min-height: 48px !important;
            font-weight: 400;
            white-space: normal !important;
            overflow-wrap: anywhere !important;
            margin-bottom: 8px !important;
        }

        /* Clean Compact Dashboard Action Buttons */
        div[data-testid="stHorizontalBlock"] .stButton > button {
            background: #161A24 !important;
            border: 1px solid rgba(255, 255, 255, 0.09) !important;
            border-radius: 8px !important;
            color: #E2E8F0 !important;
            padding: 8px 14px !important;
            min-height: 38px !important;
            text-align: center !important;
            display: flex !important;
            flex-direction: row !important;
            justify-content: center !important;
            align-items: center !important;
            box-shadow: none !important;
            transition: background-color 0.15s ease, border-color 0.15s ease !important;
        }
        div[data-testid="stHorizontalBlock"] .stButton > button:hover {
            border-color: rgba(255, 255, 255, 0.18) !important;
            background: #1E2433 !important;
            color: #F8FAFC !important;
            box-shadow: none !important;
            transform: none !important;
        }

        /* Compact right-aligned Zoom buttons inside chart headers so narrow cards never truncate ("Phón...") */
        div[data-testid="stHorizontalBlock"] [class*="st-key-btn_zoom_"] {
            display: flex !important;
            justify-content: flex-end !important;
            width: 100% !important;
        }
        div[data-testid="stHorizontalBlock"] [class*="st-key-btn_zoom_"] .stButton > button,
        div[data-testid="stHorizontalBlock"] [class*="st-key-btn_zoom_"] button {
            padding: 5px 10px !important;
            min-height: 32px !important;
            font-size: 0.76rem !important;
            font-weight: 500 !important;
            white-space: nowrap !important;
            width: auto !important;
            min-width: max-content !important;
        }
        div[data-testid="stHorizontalBlock"] [class*="st-key-btn_zoom_"] button p {
            font-size: 0.76rem !important;
            white-space: nowrap !important;
            overflow: visible !important;
            text-overflow: clip !important;
        }

        .layer-breadcrumb {
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.92rem;
            color: #CBD5E1;
            margin-bottom: 14px;
            font-weight: 700;
        }

        @media (max-width: 768px) {
            div[data-testid="stHorizontalBlock"] .stButton > button,
            div[data-testid="stHorizontalBlock"] [class*="st-key-btn_zoom_"] .stButton > button,
            div[data-testid="stHorizontalBlock"] [class*="st-key-btn_zoom_"] button {
                min-height: 44px !important;
                min-width: 44px !important;
                height: auto !important;
                padding: 8px 12px !important;
            }
        }
    </style>
    """
