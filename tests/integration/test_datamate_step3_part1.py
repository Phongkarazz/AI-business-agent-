"""Split test suite for test_datamate_step3 (part 1)."""

import unittest
from tests.integration._test_datamate_step3_shared import *  # noqa: F401,F403
from tests.integration._test_datamate_step3_shared import _TestStage1NormalizationAndClassifierBase


class TestStage1NormalizationAndClassifierPart1(_TestStage1NormalizationAndClassifierBase, unittest.TestCase):
    def test_teencode_and_telex_normalization(self) -> None:
        s1 = normalize_vn_question("hnay dthu cua shop la bnhiu vay?")
        self.assertIn("hom nay", s1)
        self.assertIn("doanh thu", s1)
        self.assertIn("bao nhieu", s1)

        s2 = normalize_vn_question("ngayf naof co ddown nhuwngx hangf ban chay nhaats?")
        self.assertIn("ngay nao", s2)
        self.assertIn("don", s2)
        self.assertIn("nhung", s2)
        self.assertIn("nhat", s2)

        w, _, bounded, _ = extract_temporal_context("hqua bán đc mấy đơn", "2025-06-25", None)
        self.assertEqual(bounded, ("2025-06-24", "2025-06-24"))
        self.assertTrue(any(s == "2025-06-24" and e == "2025-06-24" for _, s, e in w))

        _, _, bounded_dm, _ = extract_temporal_context("doanh thu ngày 15/3", "2025-06-25", None)
        self.assertEqual(bounded_dm, ("2025-03-15", "2025-03-15"))

        _, _, bounded_q, _ = extract_temporal_context("doanh thu quý 1", "2025-06-25", None)
        self.assertEqual(bounded_q, ("2025-01-01", "2025-03-31"))

    def test_classify_expected_type_edge_cases(self) -> None:
        self.assertEqual(
            classify_expected_type("hết hôm nay, Otrivin 0,1% chai 10ml còn bao nhiêu chai?").expected_type,
            "number",
        )
        self.assertEqual(
            classify_expected_type("het hom nay, Efticol 0,9% loc 10 lo x 10ml con lai may lo trong kho").expected_type,
            "number",
        )
        self.assertEqual(
            classify_expected_type("tháng 5/2026 cửa hàng có nhiêu % đơn bị huỷ").expected_type,
            "percent",
        )
        self.assertEqual(
            classify_expected_type("dthu nhóm hàng sắt thép chiếm nhiêu % toongr doanh thu").expected_type,
            "percent",
        )
        self.assertEqual(
            classify_expected_type("khach mua nhiu tien nhat thang 1/2026 la ai").expected_type,
            "string",
        )
        self.assertEqual(
            classify_expected_type("Tháng 4/2025 ai mua hàng nhiều tiền nhất vậy?").expected_type,
            "string",
        )
        self.assertEqual(
            classify_expected_type("năm 2025 hàng nào bán chạy nhất?").expected_type,
            "string",
        )
        a_unit = classify_expected_type("trong kho còn bao nhiêu hộp nguyên và bao nhiêu vỉ lẻ?")
        self.assertEqual(a_unit.expected_type, "list")
        self.assertTrue(a_unit.is_list_unit_pair)
        self.assertEqual(
            classify_expected_type("Khách Vũ Cường Quân tháng 9/2025 nợ thêm bao nhiêu, trả được bao nhiêu?").expected_type,
            "list",
        )


if __name__ == "__main__":
    unittest.main()
