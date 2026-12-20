"""Split test suite for test_veraxus_ui_and_query_fixes (part 2)."""

import unittest
from tests.integration._test_veraxus_ui_and_query_fixes_shared import *  # noqa: F401,F403
from tests.integration._test_veraxus_ui_and_query_fixes_shared import _VeraxusUiAndQueryFixesTestsBase


class VeraxusUiAndQueryFixesTestsPart2(_VeraxusUiAndQueryFixesTestsBase, unittest.TestCase):
    def test_large_workspace_context_budget_and_overflow_retry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bdir = pathlib.Path(tmp) / "wide_17_tables"
            cache = pathlib.Path(tmp) / "cache"
            bdir.mkdir()
            (bdir / "dm_hanghoa.csv").write_text(
                ",".join([f"col_hh_{i}" for i in range(1, 13)] + ["ma_hh", "ten_hang"]) + "\n"
                + ",".join([f"val_{i}" for i in range(1, 13)] + ["HH01", "Cà phê rang"]) + "\n"
                + ",".join([f"val_b_{i}" for i in range(1, 13)] + ["HH02", "Trà xanh"]) + "\n",
                encoding="utf-8",
            )
            (bdir / "bangkehoadon.csv").write_text(
                ",".join([f"hd_col_{i}" for i in range(1, 13)] + ["so_hd", "trang_thai"]) + "\n"
                + ",".join([f"h_{i}" for i in range(1, 13)] + ["HD01", "Hợp lệ"]) + "\n"
                + ",".join([f"h2_{i}" for i in range(1, 13)] + ["HD02", "Đã hủy"]) + "\n",
                encoding="utf-8",
            )
            for idx in range(15):
                (bdir / f"bang_phu_{idx:02d}.csv").write_text(
                    ",".join([f"c_{idx}_{k}" for k in range(1, 15)] + ["trang_thai_chung"]) + "\n"
                    + ",".join([f"v_{idx}_{k}" for k in range(1, 15)] + ["Hop le"]) + "\n"
                    + ",".join([f"v2_{idx}_{k}" for k in range(1, 15)] + ["Huy"]) + "\n",
                    encoding="utf-8",
                )
            ws = load_business_workspace(bdir, cache_dir=cache, force_rebuild=True)
            know = build_workspace_knowledge(ws)
            q = "Kho đang có bao nhiêu mặt hàng trong danh mục hàng hóa và bảng kê hóa đơn điện tử có bao nhiêu dòng hợp lệ?"
            focused = build_focused_schema_prompt(q, know, max_full_tables=8, max_chars=8500)
            self.assertLessEqual(len(focused), 8500)
            self.assertIn("- Bảng `dm_hanghoa` (2 dòng):", focused)
            self.assertIn("- Bảng `bangkehoadon` (2 dòng):", focused)

        from types import SimpleNamespace

        seen_lens = []

        class _OverflowCompletions:
            def create(self, **kwargs):
                total_len = sum(len(m["content"]) for m in kwargs["messages"])
                seen_lens.append(total_len)
                if len(seen_lens) == 1:
                    raise RuntimeError(
                        "Error code: 400 - {'error': {'message': 'request (7645 tokens) exceeds the available context size (4096 tokens), try increasing it', 'type': 'invalid_request_error'}}"
                    )
                return SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content='{"status":"ok","sql":"SELECT 1;"}'))]
                )

        fake_cli = SimpleNamespace(chat=SimpleNamespace(completions=_OverflowCompletions()))
        backend = VeraxusClientLLMBackend(fake_cli, "Ollama (Local AI Offline)", "veraxus-coder:3b")
        long_prompt = "### LƯỢC ĐỒ SQLITE\n" + "\n".join(
            f"- col_{i} (text; e.g. 'một đoạn ví dụ rất dài số {i} để test cắt bớt ngữ cảnh tự động')" for i in range(250)
        )
        out = backend.generate(long_prompt, system_prompt="Chỉ trả JSON.", temperature=0.0, max_tokens=512, json_mode=True)
        self.assertEqual(len(seen_lens), 2)
        self.assertLess(seen_lens[1], seen_lens[0])
        self.assertIn("SELECT 1", out)


if __name__ == "__main__":
    unittest.main()
