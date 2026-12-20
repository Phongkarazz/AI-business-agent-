"""Regression tests for Streamlit deploy unpack compat and all 8 Veraxus query/UI/insight fixes."""


import pathlib


import sqlite3


import tempfile


import unittest


import pandas as pd


from server.engine.agent import (
    AgentConfig,
    DataMateAgent,
    _select_rulebook_prompt,
    build_catalog_listing_sql_spec,
    build_entity_and_metric_listing_sql_spec,
    classify_expected_type,
    extract_temporal_context,
    is_false_llm_unanswerable,
    verify_sql_semantics,
)


from server.engine.llm_backend import MockLLMBackend


from server.engine.loader import _parse_raw_sheet, _parse_raw_sheet_v2, load_business_workspace


from server.engine.schema_context import build_focused_schema_prompt, build_workspace_knowledge, ground_query_entities


from server.engine.sql_executor import SQLExecutionResult, execute_sql_safe


from server.analytics.heuristics import (
    detect_analysis_entity_type,
    generate_hypothesis_tree,
    generate_persona_action_plan,
    is_id_like,
    is_vnd_context_dataframe,
    normalize_diagnostic_dataframe,
    split_insight_sections,
)


from server.llm.datamate_bridge import (
    VeraxusClientLLMBackend,
    build_datamate_suggested_questions,
    run_datamate_enhanced_turn,
)


class _VeraxusUiAndQueryFixesTestsBase:
    pass


__all__ = [k for k in list(globals()) if not k.startswith("__")]
