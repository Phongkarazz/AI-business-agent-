"""Regression tests for schema-capability guards and HR/qualifier unanswerable handling."""


from __future__ import annotations


import pathlib


import sys


import unittest


from types import SimpleNamespace


from unittest import mock


import pandas as pd


PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


from server.engine.agent import check_preflight_unanswerable, classify_expected_type


from server.engine.loader import BusinessWorkspace, ColumnProfile, TableProfile


from server.engine.schema_context import WorkspaceKnowledge


from server.database.demo_data import build_demo_engine


from server.database.schema import auto_extract_schema


from server.llm.agent import (
    auto_fix_chocolates_sales_crm_tickets_query,
    auto_fix_sales_headcount_query,
    run_agent,
)


from server.llm.datamate_bridge import (
    detect_legacy_schema_gap,
    has_headcount_qualifier_conflict,
)


from server.llm.evaluator import evaluate_execution


from server.llm.few_shot_selector import select_dynamic_few_shots


from server.llm.prompts import get_db_specific_rules, get_targeted_hint


class _QueuedOpenAIClient:
    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls: list[dict] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if not self._responses:
            raise AssertionError("LLM was called unexpectedly when preflight/evaluator guard should block.")
        content = self._responses.pop(0)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
        )


class _TestUnanswerableGuardrailsBase:
    @classmethod
    def setUpClass(cls) -> None:
        cls.demo_engine = build_demo_engine()
        cls.demo_schema = auto_extract_schema(cls.demo_engine)
        cls.employees_schema = (
            "Cơ sở dữ liệu nhân sự:\n"
            "- Bảng `employees`: emp_no, birth_date, first_name, last_name, gender, hire_date\n"
            "- Bảng `departments`: dept_no, dept_name\n"
            "- Bảng `dept_emp`: emp_no, dept_no, from_date, to_date\n"
            "- Bảng `salaries`: emp_no, salary, from_date, to_date\n"
            "- Bảng `titles`: emp_no, title, from_date, to_date"
        )
        cls.yen_sao_schema = (
            "Cơ sở dữ liệu bán hàng:\n"
            "- Bảng `san_pham`: id, ten_sp, loai, gia_ban, gia_von, ton_kho\n"
            "- Bảng `khach_hang`: id, ten_kh, so_dien_thoai, khu_vuc\n"
            "- Bảng `don_hang`: id, khach_hang_id, ngay_dat, kenh_ban, tong_tien, con_no, trang_thai"
        )
        cls.sakila_schema = (
            "Cơ sở dữ liệu thuê phim:\n"
            "- Bảng `film`: film_id, title, rental_rate, rating\n"
            "- Bảng `rental`: rental_id, rental_date, return_date, customer_id\n"
            "- Bảng `payment`: payment_id, amount, payment_date"
        )

    @classmethod
    def tearDownClass(cls) -> None:
        # build_demo_engine() is @st.cache_resource shared across tests; do not dispose its StaticPool in-memory DB.
        pass



__all__ = [k for k in list(globals()) if not k.startswith("__")]
