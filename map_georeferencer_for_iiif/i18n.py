"""Texts in the language of QGIS. English is the source language."""
from qgis.PyQt.QtCore import QLocale
from qgis.core import QgsSettings

from . import texts_es, texts_fr, texts_pt, texts_zh

LANGUAGES = {"es": texts_es.TEXTS, "fr": texts_fr.TEXTS, "pt": texts_pt.TEXTS, "zh": texts_zh.TEXTS}
# The Chinese texts are in simplified characters, so these stay in English.
TRADITIONAL_CHINESE = {"hant", "tw", "hk", "mo"}


def _texts():
    name = QgsSettings().value("locale/userLocale", "") or QLocale.system().name()
    language, *rest = str(name).lower().replace("-", "_").split("_")
    if language == "zh" and TRADITIONAL_CHINESE.intersection(rest):
        return {}
    return LANGUAGES.get(language, {})


def tr(text, *args):
    text = _texts().get(text, text)
    return text.format(*args) if args else text
