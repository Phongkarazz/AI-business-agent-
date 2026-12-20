from __future__ import annotations

import contextlib
import pathlib
import unittest
from unittest.mock import patch

import apps.web.ui.onboarding as onboarding_pkg


class TestOnboardingConnectWiring(unittest.TestCase):
    def test_part03_returns_form_context_dict(self) -> None:
        src = (
            pathlib.Path(__file__).resolve().parents[2]
            / "apps"
            / "web"
            / "ui"
            / "onboarding"
            / "_part_03.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            'return {**(locals().get("_extra") or {}), **{k: v for k, v in locals().items() if k != "_extra"}}',
            src,
        )

    def test_s2_forwards_biz_ctx_to_s3(self) -> None:
        captured: dict = {}
        fake_biz = {
            "btn_custom_connect": True,
            "is_custom_upload": True,
            "uploaded_biz_files": ["dummy.xlsx"],
            "db_name": "my_business",
            "provider": "Gemini (Google)",
            "clean_api_key": "test-key",
            "selected_model": "gemini-3.7-flash",
        }

        def _fake_b1(**kwargs):
            return fake_biz

        def _fake_s3(**kwargs):
            captured.update(kwargs)
            return "s3_ok"

        with (
            patch.dict(
                onboarding_pkg._part_01.__dict__,
                {
                    "_sp_sp_render_onboarding_s2_b1": _fake_b1,
                    "_sp_render_onboarding_s3": _fake_s3,
                },
            ),
        ):
            out = onboarding_pkg._part_01._sp_render_onboarding_s2(
                btn_demo_connect=False,
                col_enterprise=contextlib.nullcontext(),
                is_already_connected=True,
                is_en=False,
                saved={},
            )

        self.assertEqual(out, "s3_ok")
        self.assertTrue(captured.get("btn_custom_connect"))
        self.assertTrue(captured.get("is_custom_upload"))
        self.assertEqual(captured.get("uploaded_biz_files"), ["dummy.xlsx"])
        self.assertEqual(captured.get("db_name"), "my_business")
        self.assertEqual(captured.get("provider"), "Gemini (Google)")
        self.assertEqual(captured.get("clean_api_key"), "test-key")
        self.assertEqual(captured.get("selected_model"), "gemini-3.7-flash")


if __name__ == "__main__":
    unittest.main()
