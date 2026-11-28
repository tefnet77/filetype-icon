"""Traducciones de la interfaz (gettext).

Los textos fuente están en español; las traducciones viven en `locale/` (o en
`$APPDIR/usr/share/filetype-icon/locale` dentro del AppImage). El idioma se
elige con el locale del sistema (LANGUAGE, LC_ALL, LC_MESSAGES, LANG) y, si no
hay catálogo para ese idioma, se queda el español.
"""

import gettext
import os

from . import paths

DOMAIN = "filetype-icon"

#: Idiomas con catálogo propio (además del español, que es el original).
LANGUAGES = {
    "es": "Español",
    "en": "English",
    "fr": "Français",
    "de": "Deutsch",
    "pt": "Português",
    "it": "Italiano",
}

_catalog = gettext.NullTranslations()
_language = "es"


def _locale_dirs():
    dirs = []
    appdir = os.environ.get("APPDIR")
    if appdir:
        dirs.append(os.path.join(appdir, "usr", "share", "filetype-icon",
                                 "locale"))
    here = os.path.dirname(os.path.abspath(__file__))
    dirs.append(os.path.join(os.path.dirname(here), "locale"))
    dirs.append(os.path.join(paths.data_home(), "locale"))
    dirs.append("/usr/local/share/locale")
    dirs.append("/usr/share/locale")
    return dirs


def _env_languages():
    """Códigos de idioma pedidos por el entorno, en orden de preferencia."""
    raw = (os.environ.get("LANGUAGE") or os.environ.get("LC_ALL")
           or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "")
    codes = []
    for item in raw.replace(":", " ").split():
        code = item.split(".")[0].split("@")[0]
        if not code or code in ("C", "POSIX"):
            continue
        base = code.split("_")[0].lower()
        for candidate in (code, base):
            if candidate not in codes:
                codes.append(candidate)
    return codes


def _load(codes):
    """Primer catálogo encontrado para esos códigos, o None."""
    for directory in _locale_dirs():
        if not os.path.isdir(directory):
            continue
        try:
            return gettext.translation(DOMAIN, directory, languages=codes,
                                       fallback=False)
        except (OSError, ValueError):
            continue
    return None


def setup():
    """Carga el catálogo del idioma del sistema.

    Orden: idioma pedido → inglés si no hay catálogo → español (original).
    Idempotente.
    """
    global _catalog, _language
    codes = _env_languages()

    # El español es el idioma original (no tiene catálogo): si se pide, se usa
    # tal cual, sin caer al inglés.
    for code in codes:
        if code.split("_")[0].lower() == "es":
            _catalog = gettext.NullTranslations()
            _language = "es"
            return _language

    catalog = _load(codes) if codes else None
    if catalog is None:
        # Sin catálogo para el idioma pedido: inglés por defecto.
        catalog = _load(["en"])
    if catalog is None:
        _catalog = gettext.NullTranslations()
        _language = "es"
        return _language

    _catalog = catalog
    _language = (catalog.info().get("language")
                 or (codes[0] if codes else "en")).split("_")[0].lower()
    return _language


def language():
    return _language


def _(message):
    """Traduce un texto. Sin catálogo devuelve el original (español)."""
    return _catalog.gettext(message)


def ngettext(singular, plural, count):
    return _catalog.ngettext(singular, plural, count)
