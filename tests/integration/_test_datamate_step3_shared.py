"""Stage-1 / Step-3 regression tests for DataMate engine hardening."""


from __future__ import annotations


import csv


import json


import sys


import tempfile


import unittest


from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent.parent


from server.engine.agent import (
    AgentConfig,
    DataMateAgent,
    check_preflight_unanswerable,
    classify_expected_type,
    extract_temporal_context,
    normalize_vn_question,
    verify_sql_semantics,
)


from server.engine.llm_backend import LLMBackend, MockLLMBackend


from server.engine.loader import load_business_workspace


from server.engine.schema_context import build_workspace_knowledge


def _build_temp_shop(root: Path) -> Path:
    biz_dir = root / "biz_test_stage1"
    biz_dir.mkdir(parents=True, exist_ok=True)
    (biz_dir / "README.md").write_text(
        "# Shop Test\n"
        "## Quy ước\n"
        "- Doanh thu bỏ qua đơn `Đã huỷ` và `Hoàn trả`.\n"
        "- Công nợ bỏ qua COD.\n",
        encoding="utf-8",
    )

    with open(biz_dir / "khach_hang.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ma_kh", "ten_kh", "gioi_tinh", "dia_chi", "nhom_kh"])
        w.writerow(["KH01", "Nguyễn Văn An", "", "", ""])
        w.writerow(["KH02", "Trần Thị Bình", "", "", ""])

    with open(biz_dir / "don_hang.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ma_don", "ngay_dat", "ma_kh", "ten_hang", "so_luong", "thanh_tien", "da_tra", "chua_tra", "trang_thai"])
        # 2025-06-24 (hôm qua): DH01 has 2 line items (revenue 150000), DH02 cancelled, DH03 valid (250000) -> 2 valid orders, 400000 total
        w.writerow(["DH01", "2025-06-24", "KH01", "Otrivin 0,1% chai 10ml", 1, 100000, 100000, 0, "Hoàn thành"])
        w.writerow(["DH01", "2025-06-24", "KH01", "Efticol 0,9%", 1, 50000, 50000, 0, "Hoàn thành"])
        w.writerow(["DH02", "2025-06-24", "KH02", "Paracetamol", 2, 80000, 0, 0, "Đã huỷ"])
        w.writerow(["DH03", "2025-06-24", "KH02", "Vitamin C", 5, 250000, 250000, 0, "Hoàn thành"])
        # 2025-06-25 (hôm nay): single huge order line DH04 (300000) < daily sum of 2025-06-24 (400000)
        w.writerow(["DH04", "2025-06-25", "KH01", "Vitamin C", 6, 300000, 300000, 0, "Hoàn thành"])
        w.writerow(["DH05", "2025-06-25", "KH02", "Vitamin C", 1, 50000, 0, 0, "Hoàn trả"])

    return biz_dir


class _TestStage1NormalizationAndClassifierBase:
    pass


class _TestStage1SchemaAndSemanticGuardBase:
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.biz_dir = _build_temp_shop(self.tmp_path)
        self.cache_dir = self.tmp_path / "cache"
        self.ws = load_business_workspace(self.biz_dir, cache_dir=self.cache_dir, force_rebuild=True)
        self.know = build_workspace_knowledge(self.ws)

    def tearDown(self) -> None:
        self._tmp.cleanup()



__all__ = [k for k in list(globals()) if not k.startswith("__")]
