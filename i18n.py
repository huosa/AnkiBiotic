"""
AnkiBiotic - Internationalization (i18n) Module
Supports 11 languages + Auto-detect matching Anki's active UI language:
en, ar, zh_CN, es, de, fr, pt_BR, ja, ko, ru, tr.
"""

import os
import json
from typing import Dict, Any, List, Tuple

SUPPORTED_LANGUAGES: List[Tuple[str, str]] = [
    ("en", "English"),
    ("ar", "العربية (Arabic - RTL)"),
    ("zh_CN", "简体中文 (Simplified Chinese)"),
    ("es", "Español (Spanish)"),
    ("de", "Deutsch (German)"),
    ("fr", "Français (French)"),
    ("pt_BR", "Português Brasileiro (Portuguese)"),
    ("ja", "日本語 (Japanese)"),
    ("ko", "한국어 (Korean)"),
    ("ru", "Русский (Russian)"),
    ("tr", "Türkçe (Turkish)"),
]

SUPPORTED_LANG_CODES = {code for code, _ in SUPPORTED_LANGUAGES}

_LOCALE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "locales")
_LOCALE_CACHE: Dict[str, Dict[str, Any]] = {}


def normalize_lang_code(raw_code: str) -> str:
    """Map any Anki or OS locale code to one of AnkiBiotic's 11 supported languages (fallback: 'en')."""
    if not raw_code:
        return "en"
    code = str(raw_code).strip().replace("-", "_")
    low = code.lower()

    if code in SUPPORTED_LANG_CODES:
        return code
    if low == "zh_cn":
        return "zh_CN"
    if low == "pt_br":
        return "pt_BR"

    if low.startswith("ar"):
        return "ar"
    if low.startswith("en"):
        return "en"
    if low.startswith("zh"):
        return "zh_CN"
    if low.startswith("es"):
        return "es"
    if low.startswith("de"):
        return "de"
    if low.startswith("fr"):
        return "fr"
    if low.startswith("pt"):
        return "pt_BR"
    if low.startswith("ja"):
        return "ja"
    if low.startswith("ko"):
        return "ko"
    if low.startswith("ru"):
        return "ru"
    if low.startswith("tr"):
        return "tr"

    return "en"


def resolve_lang(lang: str = "auto") -> str:
    """Resolve 'auto' (or empty) to Anki's active UI language, or normalize an explicit code."""
    if not lang or str(lang).strip().lower() == "auto":
        try:
            from .config import detect_anki_lang
            return detect_anki_lang()
        except Exception:
            try:
                from config import detect_anki_lang
                return detect_anki_lang()
            except Exception:
                return "en"
    return normalize_lang_code(lang)


def _load_locale_file(code: str) -> Dict[str, Any]:
    path = os.path.join(_LOCALE_DIR, f"{code}.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception as e:
            print(f"[AnkiBiotic] Error loading locale {code}: {e}")
    return {}


def get_t(lang: str = "auto") -> Dict[str, Any]:
    """Return translation dictionary for the given/detected language with English fallback for any missing key."""
    resolved = resolve_lang(lang)
    if resolved in _LOCALE_CACHE:
        return _LOCALE_CACHE[resolved]

    base = _LOCALE_CACHE.get("en")
    if base is None:
        base = _load_locale_file("en")
        _LOCALE_CACHE["en"] = base

    if resolved == "en":
        return base

    merged = dict(base)
    merged.update(_load_locale_file(resolved))
    _LOCALE_CACHE[resolved] = merged
    return merged


def get_js_locale(lang: str = "auto") -> Dict[str, Any]:
    """Extract structured client-side localization data for ankibiotic.js."""
    t = get_t(lang)
    return {
        "lang": t.get("lang", "en"),
        "dir": t.get("dir", "ltr"),
        "months_short": t.get("months_short", []),
        "months_full": t.get("months_full", []),
        "weekdays_sun": t.get("weekdays_sun", []),
        "weekdays_short_sun": t.get("weekdays_short_sun", []),
        "hm_levels": t.get("hm_levels", []),
        "hm_modal_reviewed_desc": t.get("hm_modal_reviewed_desc", ""),
        "hm_modal_empty_desc": t.get("hm_modal_empty_desc", ""),
        "hm_edit_event": t.get("hm_edit_event", "Edit"),
        "hm_delete_event": t.get("hm_delete_event", "Delete"),
        "hm_no_events": t.get("hm_no_events", ""),
        "hm_weeks_unit": t.get("hm_weeks_unit", " Weeks"),
        "hm_year_label": t.get("hm_year_label", "Year {year}"),
        "hm_review_unit": t.get("hm_review_unit", " reviews"),
        "hm_date_order": t.get("hm_date_order", "mdy"),
    }


def get_supported_languages() -> List[Tuple[str, str]]:
    """Return list of (code, display_name) for supported languages."""
    return list(SUPPORTED_LANGUAGES)
