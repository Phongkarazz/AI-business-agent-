"""Unit tests for Veraxus Parity v2 SFT/DPO datasets & anti-forgetting LoRA defaults."""

from __future__ import annotations

import gzip
import json
import pathlib
import re
import tempfile
import unittest

from ml.training.train_colab_l4 import write_ollama_modelfile

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_V2_DIR = _REPO_ROOT / "ml" / "training" / "datasets_v2"
_GOLDEN_PATH = _REPO_ROOT / "ml" / "eval" / "golden_holdout_v1.jsonl"
_TRAIN_SCRIPT = _REPO_ROOT / "ml" / "training" / "train_colab_l4.py"


def _load_gz(path: pathlib.Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _norm_q(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower()).rstrip("?.!")


class TestParityV2Pipeline(unittest.TestCase):
    def test_v2_sft_size_parity_and_unanswerable_ratio(self) -> None:
        sft_train = _load_gz(_V2_DIR / "veraxus_sft_train.jsonl.gz")
        sft_eval = _load_gz(_V2_DIR / "veraxus_sft_eval.jsonl.gz")
        self.assertGreaterEqual(len(sft_train), 1500)
        self.assertGreaterEqual(len(sft_eval), 120)

        unans_count = 0
        for row in sft_train:
            msgs = row.get("messages") or []
            self.assertEqual([m["role"] for m in msgs], ["system", "user", "assistant"])
            sys_txt = msgs[0]["content"]
            ans_txt = msgs[2]["content"].strip()
            self.assertTrue(
                ("SCHEMA CƠ SỞ DỮ LIỆU THỰC TẾ" in sys_txt) or ("ACTUAL DATABASE SCHEMA" in sys_txt),
                "System prompt must come from runtime build_sql_prompt_parts().",
            )
            self.assertNotIn('{"status":', ans_txt)
            if ans_txt.startswith("UNANSWERABLE:"):
                unans_count += 1
            else:
                self.assertTrue(
                    ans_txt.upper().startswith(("SELECT", "WITH")),
                    f"Expected raw SQL or UNANSWERABLE:, got: {ans_txt[:80]}",
                )

        ratio = unans_count / len(sft_train)
        self.assertGreaterEqual(ratio, 0.04, f"UNANSWERABLE ratio too low: {ratio:.3f}")
        self.assertLessEqual(ratio, 0.09, f"UNANSWERABLE ratio too high: {ratio:.3f}")

    def test_v2_zero_leakage_with_golden_holdout(self) -> None:
        golden = [
            _norm_q(json.loads(line)["query"])
            for line in _GOLDEN_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        golden_set = set(golden)
        sft_train = _load_gz(_V2_DIR / "veraxus_sft_train.jsonl.gz")
        sft_eval = _load_gz(_V2_DIR / "veraxus_sft_eval.jsonl.gz")
        dpo = _load_gz(_V2_DIR / "veraxus_dpo_when2call.jsonl.gz")

        for name, ds in (("sft_train", sft_train), ("sft_eval", sft_eval)):
            overlap = {r["query_norm"] for r in ds} & golden_set
            self.assertFalse(overlap, f"Hold-out leakage detected in {name}: {list(overlap)[:5]}")

        for p in dpo:
            m = re.search(r'(?:User Query|Câu hỏi của người dùng):\s*"([^"]+)"', p.get("prompt", ""))
            self.assertIsNotNone(m, f"Missing User Query line in DPO prompt: {p.get('prompt', '')[-120:]}")
            assert m is not None
            self.assertNotIn(_norm_q(m.group(1)), golden_set)

    def test_v2_dpo_hard_negative_anti_over_refusal_balance(self) -> None:
        dpo = _load_gz(_V2_DIR / "veraxus_dpo_when2call.jsonl.gz")
        self.assertGreaterEqual(len(dpo), 300)
        anti_refusal = sum(
            1
            for p in dpo
            if p["chosen"].strip().upper().startswith(("SELECT", "WITH"))
            and p["rejected"].strip().startswith("UNANSWERABLE:")
        )
        chosen_refusal = sum(1 for p in dpo if p["chosen"].strip().startswith("UNANSWERABLE:"))
        self.assertGreaterEqual(anti_refusal / len(dpo), 0.65)
        self.assertLessEqual(chosen_refusal / len(dpo), 0.12)

    def test_train_colab_l4_anti_forgetting_defaults(self) -> None:
        src = _TRAIN_SCRIPT.read_text(encoding="utf-8")
        self.assertIn("lora_rank: int = 16", src)
        self.assertIn('"learning_rate": 8e-5', src)
        self.assertIn('"learning_rate": 5e-6', src)
        self.assertIn('default="ml/training/datasets_v2"', src)
        with tempfile.TemporaryDirectory() as tmp:
            mf = pathlib.Path(tmp) / "Modelfile"
            write_ollama_modelfile("veraxus-coder-3b-q4_k_m.gguf", mf)
            self.assertIn("PARAMETER temperature 0.1", mf.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
