"""Preferencias persistentes (JSON sencillo, sin esquemas GSettings)."""

import json
import os

from . import paths

DEFAULTS = {
    # Reiniciar Nemo (ventanas + escritorio) automáticamente al aplicar.
    "restart_nemo": False,
    # Generar PNG en 16..256 para que el SVG no quede "tapado" ni borroso.
    "generate_pngs": True,
    # Borrar la miniatura en caché de los ficheros seleccionados.
    "clear_thumbnails": True,
}


def load():
    cfg = dict(DEFAULTS)
    try:
        with open(paths.config_path(), "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return cfg
    if isinstance(data, dict):
        for key, value in data.items():
            if key in DEFAULTS and isinstance(value, bool):
                cfg[key] = value
    return cfg


def save(cfg):
    path = paths.config_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({k: bool(cfg.get(k, DEFAULTS[k])) for k in DEFAULTS}, fh,
                  indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def set_value(key, value):
    cfg = load()
    cfg[key] = bool(value)
    save(cfg)
    return cfg
