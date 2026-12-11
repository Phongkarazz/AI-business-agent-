"""Automated regression tests for Veraxus outer UI hygiene and minimalist UX standards."""

from __future__ import annotations

import pathlib
import re
import unittest

from src.database.business_upload import describe_database_target
from src.i18n import TRANSLATIONS
from src.ui.branding import render_info_callout, render_veraxus_logo_svg
from src.ui.onboarding import _format_demo_engine_summary, _resolve_demo_ai_target

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]

# Decorative emoji ranges (excluding clean typographic arrows ← → › and standard punctuation)
DECORATIVE_EMOJI_RE = re.compile(
    r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\u2B00-\u2BFF\uFE0F]"
)


class TestOuterUIHygiene(unittest.TestCase):
    def test_outer_ui_modules_contain_zero_decorative_emojis(self) -> None:
        outer_files = [
            "src/ui/branding.py",
            "src/ui/onboarding.py",
            "src/ui/connection_dialog.py",
            "src/ui/sidebar.py",
            "src/ui/evolution_dashboard.py",
            "app.py",
        ]
        for rel_path in outer_files:
            src = (PROJECT_ROOT / rel_path).read_text(encoding="utf-8")
            matches = DECORATIVE_EMOJI_RE.findall(src)
            self.assertEqual(
                matches,
                [],
                msg=f"Unexpected decorative emoji(s) {matches!r} found in {rel_path}",
            )

    def test_outer_ui_strips_datamate_buzzwords_and_meaningless_startup_copy(self) -> None:
        banned_phrases = (
            "DataMate AI",
            "DataMate Workspace",
            "1-Chạm",
            "1-chạm",
            "1 Chạm",
            "Zero-Friction",
            "Dưới 1 giây",
            "Thời gian khởi tạo",
            "Ban Giám khảo",
            "Local & Secured Engine",
            "Veraxus for SQL",
        )
        checked_files = [
            "src/ui/onboarding.py",
            "src/ui/connection_dialog.py",
            "src/ui/sidebar.py",
            "src/ui/evolution_dashboard.py",
            "app.py",
        ]
        for rel_path in checked_files:
            src = (PROJECT_ROOT / rel_path).read_text(encoding="utf-8")
            for phrase in banned_phrases:
                self.assertNotIn(
                    phrase,
                    src,
                    msg=f"Forbidden UI phrase {phrase!r} still present in {rel_path}",
                )

    def test_onboarding_preserves_single_primary_cta_and_template_navigation(self) -> None:
        onboarding_src = (PROJECT_ROOT / "src/ui/onboarding.py").read_text(encoding="utf-8")
        # Keep required keys and saved-config mode index persistence
        self.assertIn("btn_demo_1click", onboarding_src)
        self.assertIn("btn_onboarding_connect", onboarding_src)
        self.assertIn("btn_onboarding_open_templates", onboarding_src)
        self.assertIn("Mẫu truy vấn đã lưu", onboarding_src)
        self.assertIn('"data_mode_index": 2 if is_custom_upload else (0 if use_demo_db else 1)', onboarding_src)
        # Ensure duplicate inner upload CTA button was removed
        self.assertNotIn("btn_apply_custom_upload", onboarding_src)

    def test_describe_database_target_hides_internal_datamate_label(self) -> None:
        label = describe_database_target(
            use_demo=False,
            db_host="",
            db_port="3306",
            db_name="cua_hang_hoa",
            custom_workspace_dir="/tmp/cua_hang_hoa",
        )
        self.assertNotIn("DataMate", label)
        self.assertIn("cua_hang_hoa", label)

    def test_branding_svg_and_callout_helpers(self) -> None:
        svg_a = render_veraxus_logo_svg(size=28, prefix="obHdr")
        svg_b = render_veraxus_logo_svg(size=42, prefix="hero")
        self.assertIn('width="28"', svg_a)
        self.assertIn("obHdrFacetLeftFront", svg_a)
        self.assertIn("heroFacetLeftFront", svg_b)
        self.assertNotIn("obHdrFacetLeftFront", svg_b)

        callout = render_info_callout("Tải lên dữ liệu doanh nghiệp", "Chọn file <code>.xlsx</code>")
        self.assertIn("Tải lên dữ liệu doanh nghiệp", callout)
        self.assertNotIn("#00DF8F", callout)
        self.assertEqual(DECORATIVE_EMOJI_RE.findall(callout), [])

    def test_demo_ai_target_resolution_reflects_configured_provider(self) -> None:
        prov, key, model, _ = _resolve_demo_ai_target(
            {"provider": "OpenRouter", "api_key_openrouter": "", "api_key_gemini": ""}
        )
        self.assertEqual(prov, "Ollama (Local AI Offline)")
        self.assertEqual(key, "ollama")
        self.assertIn("Ollama", _format_demo_engine_summary(prov, model, is_en=False))

        prov_g, key_g, model_g, _ = _resolve_demo_ai_target(
            {"provider": "OpenRouter", "api_key_openrouter": "", "api_key_gemini": "AIzaTest"}
        )
        self.assertEqual(prov_g, "Gemini (Google)")
        self.assertEqual(key_g, "AIzaTest")
        self.assertIn("Gemini", _format_demo_engine_summary(prov_g, model_g, is_en=False))

    def test_hero_and_voice_button_hygiene(self) -> None:
        comp_src = (PROJECT_ROOT / "src/ui/components.py").read_text(encoding="utf-8")
        self.assertIn("MIC_SVG_IDLE", comp_src)
        self.assertNotIn("🎙️", comp_src)
        self.assertNotIn("#F1F5F9", comp_src)
        for lang_code in ("vi", "en"):
            self.assertNotIn("➔", TRANSLATIONS[lang_code]["hero_btn_analyze"])
            self.assertNotIn("➔", TRANSLATIONS[lang_code]["starter_btn_explore"])


if __name__ == "__main__":
    unittest.main()
