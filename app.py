"""Thin Streamlit Cloud & Docker entrypoint forwarding to apps/web/app.py."""

import pathlib
import runpy
import sys

_ROOT = str(pathlib.Path(__file__).resolve().parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

runpy.run_path(str(pathlib.Path(_ROOT) / "apps" / "web" / "app.py"), run_name="__main__")
