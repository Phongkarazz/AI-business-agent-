from __future__ import annotations
import json
import random
import re
import concurrent.futures
import pandas as pd
from server.shared.config import FORBIDDEN_KEYWORDS, MAX_ROWS_CAP, INDIVIDUAL_ENTITY_REGEX
from server.database.query_runner import read_sql_capped, sanitize_error
from server.database.schema import get_table_names
from server.analytics.heuristics import (
    is_id_like,
    is_non_data_conversational,
    detect_query_language,
    sanitize_insight_markdown,
    sanitize_followup_question,
    ensure_full_twelve_months,
    ensure_full_four_quarters,
    ensure_continuous_daily_series,
    ensure_ratio_column_if_requested,
    ensure_efficiency_columns_if_requested,
)
from server.analytics.anomaly import analyze_data_anomalies
from ..client import call_llm
from ..router_planner import route_and_plan
from ..evaluator import evaluate_execution
from ..prompts import (
    build_sql_prompt,
    build_sql_prompt_parts,
    build_fix_prompt,
    build_self_check_prompt,
    build_anomaly_prompt,
    build_auto_insight_prompt,
    build_followup_prompt,
    match_chocolates_specific_product,
    match_chocolates_specific_person,
)
from ..few_shot_selector import select_dynamic_few_shots
from ..schema_linker import link_schema_for_query
from ..sql_sanitizer import sanitize_sql_for_live_db

__all__ = [k for k in list(globals()) if not k.startswith("__")]
