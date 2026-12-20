"""Regression tests for Veraxus UI regex safety, chart X-axis labeling, source_sheet date rewrites, and trend/peak SQL generation."""


from __future__ import annotations


import pathlib


import sqlite3


import tempfile


import unittest


from types import SimpleNamespace


import pandas as pd


from server.engine.agent import (
    _allows_negative_net_result,
    build_entity_and_metric_listing_sql_spec,
    build_time_series_or_period_ranking_sql_spec,
    classify_expected_type,
    rewrite_misused_source_sheet_date_filter,
    rewrite_signed_cashflow_sql,
    verify_sql_semantics,
)


from server.engine.loader import load_business_workspace


from server.engine.schema_context import build_workspace_knowledge, ground_query_entities


from server.engine.sql_executor import SQLExecutionResult


from server.analytics.anomaly import analyze_data_anomalies


from server.analytics.heuristics import (
    generate_categorized_starter_prompts,
    generate_hypothesis_tree,
    humanize_name_vi,
    pick_label_column,
)


from server.llm.datamate_bridge import build_datamate_suggested_questions, run_datamate_enhanced_turn


def _build_synthetic_salon_workspace(td: str):
    ws_dir = pathlib.Path(td)
    db_path = ws_dir / "data.sqlite"
    conn = sqlite3.connect(str(db_path))
    conn.executescript(
        """
        CREATE TABLE banggia (
            dich_vu TEXT, nhom TEXT, gia INTEGER,
            hoa_hong_tho_chinh INTEGER, hoa_hong_tho_chinh_dong INTEGER, hoa_hong_tho_phu_dong INTEGER
        );
        INSERT INTO banggia VALUES
            ('Cắt tạo kiểu', 'Tóc', 150000, 10, 0, 0),
            ('Uốn phục hồi', 'Hóa chất', 850000, 10, 0, 0),
            ('Gội dưỡng sinh', 'Chăm sóc', 120000, 10, 0, 0);

        CREATE TABLE danhbakhach (ho_ten TEXT, hay_goi TEXT, dien_thoai TEXT);
        INSERT INTO danhbakhach VALUES
            ('Khách Thử A', 'Thử A', '0900000001'),
            ('Khách Thử B', 'Thử B', '0900000002');

        CREATE TABLE danhsachtho (ho_ten TEXT, ten_goi TEXT);
        INSERT INTO danhsachtho VALUES
            ('Nguyễn Văn Thử', 'Thử'),
            ('Phạm Thị Mẫu', 'Mẫu');

        CREATE TABLE lichhen (ngay TEXT, cot_2 TEXT, khach TEXT, lam TEXT, hen_tho TEXT, ghi_chu TEXT);
        INSERT INTO lichhen VALUES
            ('2026-08-10', '09:00', 'Thử A', 'Cắt tạo kiểu', 'Thử', '');

        CREATE TABLE sothu (
            ngay TEXT, gio TEXT, khach TEXT, dich_vu TEXT, tho TEXT, tho_phu TEXT,
            tien REAL, tip REAL, the TEXT, source_sheet TEXT
        );
        INSERT INTO sothu VALUES
            ('2025-10-15', '10:00', 'Thử A', 'Cắt tạo kiểu', 'Thử', '', 150000, 0, '', 'T10.2025'),
            ('2026-07-20', '10:00', 'Thử A', 'Cắt tạo kiểu', 'Thử', '', 150000, 0, '', '2026'),
            ('2026-08-05', '10:00', 'Thử A', 'Cắt tạo kiểu', 'Thử', '', 150000, 20000, '', '2026'),
            ('2026-08-12', '14:00', 'Thử B', 'Uốn phục hồi', 'Mẫu', 'Thử', 850000, 50000, '', '2026'),
            ('2026-08-12', '16:00', 'Thử A', 'Gội dưỡng sinh', 'Mẫu', '', 120000, 0, 'THE01', '2026'),
            ('2026-08-25', '11:00', 'Thử B', 'Cắt tạo kiểu', 'Thử', '', 150000, 0, '', '2026');

        CREATE TABLE thelieutrinh (
            ma_the TEXT, ngay_mua TEXT, khach TEXT, goi TEXT,
            so_buoi INTEGER, tang_them INTEGER, tien_the INTEGER, han_dung TEXT
        );
        INSERT INTO thelieutrinh VALUES
            ('THE01', '2026-07-01', 'Thử A', 'Gội dưỡng sinh', 10, 2, 1200000, '2027-09-01');
        """
    )
    conn.commit()
    conn.close()
    ws = load_business_workspace(ws_dir)
    return build_workspace_knowledge(ws)


class _DummyCompletions:
    def __init__(self, responses):
        self._responses = list(responses)
        self._idx = 0

    def create(self, **kwargs):
        txt = self._responses[min(self._idx, len(self._responses) - 1)]
        self._idx += 1
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=txt))]
        )


class _FakeLLMClient:
    def __init__(self, responses):
        self.chat = SimpleNamespace(completions=_DummyCompletions(responses))


class _TestVeraxusUIAndQueryFixesBase:
    pass


__all__ = [k for k in list(globals()) if not k.startswith("__")]
