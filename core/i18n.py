                                                                                    
from __future__ import annotations

import locale
import os

from core.translations import get as _get_translation

LANG_ES = "es"
LANG_EN = "en"
LANG_CA = "ca"
LANG_PT = "pt"
LANG_JA = "ja"
LANG_KO = "ko"
LANG_TR = "tr"
LANG_FR = "fr"
LANG_IT = "it"
LANG_PL = "pl"
LANG_RU = "ru"

SUPPORTED = [LANG_ES, LANG_EN, LANG_CA, LANG_PT, LANG_JA, LANG_KO, LANG_TR, LANG_FR, LANG_IT, LANG_PL, LANG_RU]

_current_lang: str = LANG_EN

def detect_system_language() -> str:
\
\
\
\
       
    for env_var in ("LANGUAGE", "LANG", "LC_ALL", "LC_MESSAGES"):
        val = os.environ.get(env_var, "")
        if val:
            code = val.split(".")[0].split("_")[0].lower()
            if code in SUPPORTED:
                return code

    try:
        loc = locale.getlocale()[0]
        if loc:
            code = loc.split("_")[0].lower()
            if code in SUPPORTED:
                return code
    except Exception:
        pass

    return LANG_EN

def set_language(lang: str) -> None:
                                                                      
    global _current_lang
    if lang in ("", "auto"):
        _current_lang = detect_system_language()
    elif lang in SUPPORTED:
        _current_lang = lang
    else:
        _current_lang = LANG_EN

def get_current_language() -> str:
    return _current_lang

def tr(key: str, **kwargs) -> str:
\
\
\
\
       
    text = _get_translation(_current_lang, key, fallback_lang=LANG_EN)
    if text is None:
        text = key
    if kwargs:
        try:
            text = text.format(**kwargs)
        except (KeyError, IndexError):
            pass
    return text

def tr_category(cat: str) -> str:
                                                                         
    key = "cat_" + cat.lower().replace(" ", "_")
    result = tr(key)
    return result if result != key else cat

_current_lang = LANG_EN
