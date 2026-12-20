"""Framework-agnostic internationalization (i18n) catalog and helpers for Veraxus (VI / EN)."""

from __future__ import annotations

from contextvars import ContextVar
from typing import Any, Callable, Optional

from server.shared.i18n.vi import VI_TRANSLATIONS
from server.shared.i18n.en import EN_TRANSLATIONS

TRANSLATIONS: dict[str, dict[str, str]] = {"vi": VI_TRANSLATIONS, "en": EN_TRANSLATIONS}

_LANG_CTX: ContextVar[str] = ContextVar("veraxus_lang", default="vi")
_LANG_GETTER: Optional[Callable[[], Optional[str]]] = None
_LANG_SETTER: Optional[Callable[[str], None]] = None


def register_language_store(
    getter: Callable[[], Optional[str]],
    setter: Callable[[str], None],
) -> None:
    """Allow UI layer (e.g. Streamlit) to bind session-scoped language storage."""
    global _LANG_GETTER, _LANG_SETTER
    _LANG_GETTER = getter
    _LANG_SETTER = setter


def get_current_language() -> str:
    """Trả về mã ngôn ngữ hiện tại ('vi' hoặc 'en'), mặc định là 'vi'."""
    if _LANG_GETTER is not None:
        try:
            lang = _LANG_GETTER()
            if lang in ("vi", "en"):
                return lang
        except Exception:
            pass
    lang = _LANG_CTX.get()
    return lang if lang in ("vi", "en") else "vi"


def set_current_language(lang: str) -> None:
    """Cập nhật ngôn ngữ hiện tại ('vi' hoặc 'en')."""
    if lang not in ("vi", "en"):
        return
    _LANG_CTX.set(lang)
    if _LANG_SETTER is not None:
        try:
            _LANG_SETTER(lang)
        except Exception:
            pass


def t(key: str, lang: Optional[str] = None, **kwargs: Any) -> str:
    """Tra cứu bản dịch theo key cho ngôn ngữ hiện tại."""
    target_lang = lang or get_current_language()
    lang_dict = TRANSLATIONS.get(target_lang, TRANSLATIONS["vi"])
    fallback_dict = TRANSLATIONS.get("vi", {})
    text = lang_dict.get(key, fallback_dict.get(key, key))
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
