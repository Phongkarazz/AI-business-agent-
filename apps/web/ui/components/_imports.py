import hashlib
import html as html_lib
import re
from typing import Optional
import streamlit as st
import pandas as pd
from server.analytics.heuristics import (
    get_axis_columns,
    find_time_column,
    sanitize_insight_markdown,
    pick_label_column,
    is_id_like,
    sanitize_followup_question,
    split_insight_sections,
    escape_markdown_currency_symbols,
    has_matching_col,
    find_matching_col,
    filter_matching_cols,
    has_keyword,
    format_entity_label,
    _is_status_or_eval_column,
    is_vnd_context_dataframe,
)
from server.analytics.anomaly import analyze_data_anomalies
from server.analytics.forecasting import forecast_series
from server.analytics.export_reports import export_to_excel, export_to_png, export_to_pdf
from server.analytics.share_report import (
    send_telegram_report,
    send_email_report,
    build_gmail_compose_url,
    build_mailto_url,
)
from server.shared.config_store import load_saved_config
from apps.web.visualization.charts import render_smart_chart, format_col_title
from server.llm.agent import generate_auto_insights

__all__ = [k for k in list(globals()) if not k.startswith("__")]
