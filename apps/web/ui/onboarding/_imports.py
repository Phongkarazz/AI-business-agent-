from __future__ import annotations
import html
import pathlib
import streamlit as st
from server.shared.config import (
    PROVIDER_CONFIGS,
    OPENROUTER_BASE_URL,
    OLLAMA_BASE_URL,
)
from server.shared.config_store import load_saved_config, save_user_config, clear_saved_config
from server.database.business_upload import save_uploaded_business_files
from server.database.connection import try_connect
from server.shared.i18n import get_current_language
from apps.web.ui.i18n_ui import render_language_switcher_button
from apps.web.ui.branding import render_info_callout, render_veraxus_logo_svg
from apps.web.ui.connection_dialog import show_connecting_dialog

__all__ = [k for k in list(globals()) if not k.startswith("__")]
