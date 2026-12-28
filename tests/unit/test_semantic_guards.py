"""Unit tests for grouped percent classification, extended semantic guards, and missing-column repair."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from server.engine.agent import classify_expected_type
from server.engine.agent.semantic_guards import verify_extended_semantics
from server.engine.sql_executor import SQLExecutionResult


class TestSemanticGuards(unittest.TestCase):
    def _dummy_knowledge(self, readme_text: str = "") -> SimpleNamespace:
        return SimpleNamespace(readme_text=readme_text)

    def test_grouped_percent_classified_as_table_not_scalar_percent(self) -> None:
        a_grouped = classify_expected_type("Tỷ lệ đóng góp tiền cam của từng loại vào tổng số")
        self.assertEqual(a_grouped.expected_type, "table")

        a_scalar = classify_expected_type("Tỷ lệ đơn hàng bị hủy là bao nhiêu phần trăm?")
        self.assertEqual(a_scalar.expected_type, "percent")

    def test_rejects_ungrouped_100pct_for_per_category_share(self) -> None:
        sql = (
            "SELECT ROUND_HALF_UP(SUM(tien_cam) * 100.0 / SUM(SUM(tien_cam)) OVER (), 2) "
            "AS ty_le_dong_gia FROM socamdo WHERE ngay_cam <= '2026-10-30' AND loai = 'điện thoại'"
        )
        res = SQLExecutionResult(ok=True, sql=sql, columns=["ty_le_dong_gia"], rows=[(100.0,)], row_count=1)
        verdict = verify_extended_semantics(
            sql, res, "Tỷ lệ đóng góp tiền cam của từng loai vào tổng số", self._dummy_knowledge(), None
        )
        self.assertIsNotNone(verdict)
        self.assertFalse(verdict[0])
        self.assertIn("GROUP BY", verdict[1])

    def test_accepts_valid_grouped_share_breakdown(self) -> None:
        sql = (
            "SELECT MIN(TRIM(loai)) AS loai, "
            "ROUND_HALF_UP(SUM(tien_cam) * 100.0 / SUM(SUM(tien_cam)) OVER (), 2) AS ty_le_pct "
            "FROM socamdo GROUP BY NORM_VN(loai) ORDER BY ty_le_pct DESC"
        )
        res = SQLExecutionResult(
            ok=True,
            sql=sql,
            columns=["loai", "ty_le_pct"],
            rows=[("Xe máy", 62.5), ("Điện thoại", 37.5)],
            row_count=2,
        )
        verdict = verify_extended_semantics(
            sql, res, "Tỷ lệ đóng góp tiền cam của từng loại vào tổng số", self._dummy_knowledge(), None
        )
        self.assertIsNone(verdict)

    def test_rejects_case_duplicate_entities_in_group_by(self) -> None:
        sql = "SELECT mon_cam, SUM(tien_cam) AS tong FROM socamdo GROUP BY mon_cam ORDER BY tong DESC LIMIT 5"
        res = SQLExecutionResult(
            ok=True,
            sql=sql,
            columns=["mon_cam", "tong"],
            rows=[("Xe Future", 19200000), ("Redmi Note 12", 14000000), ("XE FUTURE", 12700000)],
            row_count=3,
        )
        verdict = verify_extended_semantics(
            sql, res, "Top 5 món có Doanh Thu cao nhất trong tháng 09/2026?", self._dummy_knowledge(), None
        )
        self.assertIsNotNone(verdict)
        self.assertFalse(verdict[0])
        self.assertIn("NORM_VN", verdict[1])

    def test_rejects_unrequested_categorical_filter_and_allows_requested_or_status(self) -> None:
        sql_bad = (
            "SELECT MIN(TRIM(mon_cam)) AS mon_cam, SUM(tien_cam) AS tong "
            "FROM socamdo WHERE ngay_cam BETWEEN '2026-09-01' AND '2026-09-30' "
            "AND loai != 'vàng' GROUP BY NORM_VN(mon_cam) ORDER BY tong DESC LIMIT 5"
        )
        res = SQLExecutionResult(
            ok=True,
            sql=sql_bad,
            columns=["mon_cam", "tong"],
            rows=[("Xe Future", 31900000), ("Redmi Note 12", 14000000)],
            row_count=2,
        )
        verdict = verify_extended_semantics(
            sql_bad, res, "Top 5 món có Doanh Thu cao nhất trong tháng 09/2026?", self._dummy_knowledge(), None
        )
        self.assertIsNotNone(verdict)
        self.assertFalse(verdict[0])
        self.assertIn("vàng", verdict[1])

        # Allowed when user explicitly asked for 'vàng'
        verdict_ok = verify_extended_semantics(
            sql_bad, res, "Top 5 món không phải vàng có Doanh Thu cao nhất tháng 09/2026?", self._dummy_knowledge(), None
        )
        self.assertIsNone(verdict_ok)

        # Allowed for legitimate order-status filters
        sql_status = (
            "SELECT MIN(TRIM(mon_cam)) AS mon_cam, SUM(tien_cam) AS tong "
            "FROM socamdo WHERE trang_thai != 'Đã hủy' GROUP BY NORM_VN(mon_cam)"
        )
        verdict_status = verify_extended_semantics(
            sql_status, res, "Top 5 món có Doanh Thu cao nhất?", self._dummy_knowledge(), None
        )
        self.assertIsNone(verdict_status)

    def test_repair_prompt_instructs_removing_nonexistent_status_column(self) -> None:
        from server.engine.agent import DataMateAgent

        agent = DataMateAgent(backend=SimpleNamespace(complete=lambda *a, **k: ""))
        col = lambda name: SimpleNamespace(sql_name=name)
        tbl = SimpleNamespace(
            table_name="socamdo",
            columns=[col("so_bn"), col("ten_khach"), col("tien_cam"), col("ghi_chu")],
            row_count=10,
            notes=[],
        )
        know = SimpleNamespace(
            workspace=SimpleNamespace(tables={"socamdo": tbl}),
            join_graph=[],
            schema_summary="Table socamdo (so_bn, ten_khach, tien_cam, ghi_chu)",
            schema_prompt="Table socamdo (so_bn, ten_khach, tien_cam, ghi_chu)",
            compact_schema_prompt="",
            readme_text="",
            valid_tables=("socamdo",),
            datetime_columns=(),
            capabilities={},
            canonical_rules="",
            table_roles={},
        )
        prompt = agent._build_repair_prompt(
            "Khách hàng nào còn công nợ chưa thanh toán nhiều nhất?",
            "SELECT ten_khach, SUM(tien_cam) FROM socamdo WHERE socamdo.status = 'unpaid' GROUP BY ten_khach",
            "no such column: socamdo.status",
            know,
        )
        self.assertIn("XÓA HOÀN TOÀN", prompt)
        self.assertIn("socamdo.status", prompt)


if __name__ == "__main__":
    unittest.main()
