"""Rutas XDG usadas por la aplicación."""

import os

APP_ID = "org.filetypeicon.FiletypeIcon"
SLUG = "filetype-icon"


def _xdg(var, default):
    value = os.environ.get(var)
    return value if value else os.path.expanduser(default)


def data_home():
    return _xdg("XDG_DATA_HOME", "~/.local/share")


def config_home():
    return _xdg("XDG_CONFIG_HOME", "~/.config")


def cache_home():
    return _xdg("XDG_CACHE_HOME", "~/.cache")


def data_dirs():
    value = os.environ.get("XDG_DATA_DIRS")
    dirs = [p for p in value.split(":") if p] if value else []
    return dirs or ["/usr/local/share", "/usr/share"]


# --- almacén propio ---------------------------------------------------------

def store_dir():
    return os.path.join(data_home(), SLUG)


def icons_store_dir():
    return os.path.join(store_dir(), "icons")


def backups_dir():
    return os.path.join(store_dir(), "backups")


def manifest_path():
    return os.path.join(store_dir(), "manifest.json")


def config_path():
    return os.path.join(config_home(), SLUG, "config.json")


# --- base de datos MIME -----------------------------------------------------

def user_mime_dir():
    return os.path.join(data_home(), "mime")


def user_packages_dir():
    return os.path.join(user_mime_dir(), "packages")


# --- iconos -----------------------------------------------------------------

def hicolor_dir():
    return os.path.join(data_home(), "icons", "hicolor")


def thumbnails_dir():
    return os.path.join(cache_home(), "thumbnails")


def ensure_dirs():
    for path in (store_dir(), icons_store_dir(), backups_dir(),
                 user_packages_dir(), os.path.dirname(config_path())):
        os.makedirs(path, exist_ok=True)
