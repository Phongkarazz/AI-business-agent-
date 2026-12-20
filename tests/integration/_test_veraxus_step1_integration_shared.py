"""Integration tests for Veraxus Bước 1: DataMate upload/workspace + run_agent bridge."""


from __future__ import annotations


import json


import pathlib


import shutil


import sys


import tempfile


import unittest


from types import SimpleNamespace


PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


from server.database.business_upload import (
    UPLOAD_WORKSPACES_ROOT,
    WORKSPACE_CACHE_ROOT,
    attach_datamate_sqlite_udfs,
    build_datamate_workspace_engine,
    build_knowledge_from_sqlite_path,
    compose_connection_schema,
    resolve_database_connection,
    save_uploaded_business_files,
)


from server.database.query_runner import read_sql_capped


from server.llm.agent import run_agent


from server.llm.datamate_bridge import augment_vietnamese_query_with_temporal


class _FakeUploadFile:
    def __init__(self, name: str, data: bytes) -> None:
        self.name = name
        self._data = data

    def getvalue(self) -> bytes:
        return self._data


class _QueuedOpenAIClient:
    """Minimal mock compatible with VeraxusClientLLMBackend._call_openai."""

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls: list[dict] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if not self._responses:
            raise AssertionError("No queued LLM responses left")
        content = self._responses.pop(0)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))]
        )


class _TestVeraxusStep1IntegrationBase:
    def setUp(self) -> None:
        self._tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="veraxus_step1_"))
        self._upload_slug = f"test_step1_{self._tmp_dir.name}"
        self._ws_dir = self._tmp_dir / "shop_ws"
        self._ws_dir.mkdir(parents=True, exist_ok=True)
        (self._ws_dir / "orders.csv").write_text(
            "order_id,order_date,customer_name,product_name,qty,total_amount,status\n"
            "1,2026-10-01,Nguyễn Văn An,Yến Sào Tinh Chế,2,3000000,completed\n"
            "2,2026-10-02,Trần Thị Bình,Yến Thô Đảo,1,1800000,completed\n"
            "3,2026-10-03,Lê Minh Châu,Nước Yến Hũ,5,750000,cancelled\n"
            "4,2026-10-04,Phạm Quốc Dũng,Yến Sào Tinh Chế,3,4500000,completed\n"
            "5,2026-10-04,Nguyễn Văn An,Nước Yến Hũ,4,600000,completed\n",
            encoding="utf-8",
        )
        (self._ws_dir / "README.md").write_text(
            "# Cửa hàng Yến Mẫn\n"
            "- Không tính đơn cancelled khi tính doanh thu thực.\n"
            "- Bảng chính: orders.\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        shutil.rmtree(self._tmp_dir, ignore_errors=True)
        uploaded_dir = UPLOAD_WORKSPACES_ROOT / self._upload_slug
        if uploaded_dir.exists():
            shutil.rmtree(uploaded_dir, ignore_errors=True)
        for cache_stem in (self._upload_slug, "shop_ws", "yen_sao_ws", "multi_tbl_ws"):
            cache_file = WORKSPACE_CACHE_ROOT / f"{cache_stem}.sqlite"
            if cache_file.exists():
                cache_file.unlink()
        if WORKSPACE_CACHE_ROOT.exists() and not any(WORKSPACE_CACHE_ROOT.iterdir()):
            WORKSPACE_CACHE_ROOT.rmdir()
        if UPLOAD_WORKSPACES_ROOT.exists() and not any(UPLOAD_WORKSPACES_ROOT.iterdir()):
            UPLOAD_WORKSPACES_ROOT.rmdir()



__all__ = [k for k in list(globals()) if not k.startswith("__")]
