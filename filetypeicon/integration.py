"""Integración en el menú contextual de cada explorador de archivos.

Detecta qué exploradores hay instalados y escribe la entrada «Cambiar icono»
en el formato de cada uno. Todo en el ámbito del usuario, sin sudo.
"""

import json
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

from . import paths

ACTION_NAME = "Cambiar icono"
ACTION_COMMENT = "Cambiar el icono de todos los archivos con esta extensión"
ICON = "preferences-desktop-icons"

MANAGERS = (
    {"id": "nemo", "binary": "nemo", "label": "Nemo", "supported": True},
    {"id": "nautilus", "binary": "nautilus", "label": "Nautilus", "supported": True},
    {"id": "dolphin", "binary": "dolphin", "label": "Dolphin", "supported": True},
    {"id": "thunar", "binary": "thunar", "label": "Thunar", "supported": True},
    {"id": "pcmanfm", "binary": "pcmanfm", "label": "PCManFM", "supported": True},
    {"id": "caja", "binary": "caja", "label": "Caja", "supported": False},
)


# --------------------------------------------------------------------------- #
# detección
# --------------------------------------------------------------------------- #

def _running(binary):
    try:
        return subprocess.run(["pgrep", "-x", binary],
                              capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def detect(only=None):
    """Exploradores instalados (con `supported` según haya integración)."""
    found = []
    for manager in MANAGERS:
        if only and manager["id"] not in only:
            continue
        path = shutil.which(manager["binary"])
        if not path:
            continue
        entry = dict(manager)
        entry["binary_path"] = path
        entry["running"] = _running(manager["binary"])
        found.append(entry)
    return found


# --------------------------------------------------------------------------- #
# rutas de cada integración
# --------------------------------------------------------------------------- #

def nemo_action_path():
    return os.path.join(paths.data_home(), "nemo", "actions",
                        "filetype-icon.nemo_action")


def nautilus_script_path():
    return os.path.join(paths.data_home(), "nautilus", "scripts", ACTION_NAME)


def nautilus_extension_path():
    return os.path.join(paths.data_home(), "nautilus-python", "extensions",
                        "filetype-icon.py")


def dolphin_menu_path():
    return os.path.join(paths.data_home(), "kio", "servicemenus",
                        "filetype-icon.desktop")


def pcmanfm_action_path():
    return os.path.join(paths.data_home(), "file-manager", "actions",
                        "filetype-icon.desktop")


def thunar_config_path():
    return os.path.join(paths.config_home(), "Thunar", "uca.xml")


# --------------------------------------------------------------------------- #
# escritura
# --------------------------------------------------------------------------- #

def _write(path, text, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.chmod(path, mode)
    return path


def _remove(path):
    try:
        os.unlink(path)
        return path
    except FileNotFoundError:
        return None


def _nemo(bin_path):
    content = f"""[Nemo Action]
# Selection=notnone: en Nemo, "m" exige MÁS de un elemento seleccionado
# (get_visibility: selected_count > 1) y con un solo fichero la acción no
# aparecería. "notnone" = al menos uno.
Name={ACTION_NAME}
Name[es]={ACTION_NAME}
Comment={ACTION_COMMENT}
Comment[es]={ACTION_COMMENT}
Exec={bin_path} %F
Icon-Name={ICON}
Selection=notnone
Extensions=nodirs;
Quote=double
"""
    return _write(nemo_action_path(), content)


NAUTILUS_SCRIPT = '''#!/usr/bin/python3
"""Script de Nautilus: abre Cambiar icono con la selección actual."""
import os
import subprocess
from urllib.parse import unquote, urlparse

BIN = {bin_path!r}


def selected_files():
    raw = os.environ.get("NAUTILUS_SCRIPT_SELECTED_FILE_PATHS", "")
    files = [line for line in raw.splitlines() if line]
    if files:
        return files
    uris = os.environ.get("NAUTILUS_SCRIPT_SELECTED_URIS", "")
    for uri in (line for line in uris.splitlines() if line):
        parsed = urlparse(uri)
        if parsed.scheme == "file":
            files.append(unquote(parsed.path))
    return files


files = selected_files()
if files:
    subprocess.Popen([BIN, *files], start_new_session=True)
'''


def _nautilus_script(bin_path):
    return _write(nautilus_script_path(), NAUTILUS_SCRIPT.format(bin_path=bin_path),
                  mode=0o755)


NAUTILUS_EXTENSION = '''"""Extensión de Nautilus: entrada «Cambiar icono» en el menú contextual."""
import subprocess

import gi

gi.require_version("Nautilus", {version!r})
from gi.repository import GObject, Nautilus

BIN = {bin_path!r}
LABEL = {label!r}


class FiletypeIconExtension(GObject.GObject, Nautilus.MenuProvider):
    def get_file_items(self, *args):
        files = args[-1] if args else []
        try:
            files = [f for f in files if not f.is_directory()]
        except Exception:
            return []
        if not files:
            return []
        item = Nautilus.MenuItem(name="FiletypeIcon::cambiar_icono",
                                 label=LABEL,
                                 tip="Cambiar el icono de esta extensión")
        item.connect("activate", self._activate, files)
        return [item]

    def _activate(self, _menu, files):
        paths = []
        for item in files:
            try:
                path = item.get_location().get_path()
            except Exception:
                path = None
            if path:
                paths.append(path)
        if paths:
            subprocess.Popen([BIN, *paths], start_new_session=True)
'''


def nautilus_python_version():
    """Versión del typelib de Nautilus disponible (o None si no hay)."""
    code = (
        "import gi\n"
        "for v in ('4.0', '3.0'):\n"
        "    try:\n"
        "        gi.require_version('Nautilus', v)\n"
        "        from gi.repository import Nautilus  # noqa\n"
        "        print(v)\n"
        "        break\n"
        "    except Exception:\n"
        "        pass\n"
    )
    try:
        result = subprocess.run([sys.executable, "-c", code],
                                capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None


def _nautilus_extension(bin_path):
    version = nautilus_python_version()
    if version is None:
        return None  # sin nautilus-python: queda el script
    return _write(nautilus_extension_path(),
                  NAUTILUS_EXTENSION.format(version=version,
                                            bin_path=bin_path,
                                            label=ACTION_NAME))


def _dolphin(bin_path):
    content = f"""[Desktop Entry]
Type=Service
MimeType=all/allfiles;
Actions={ACTION_NAME.replace(' ', '')};

[Desktop Action {ACTION_NAME.replace(' ', '')}]
Name={ACTION_NAME}
Icon={ICON}
Exec={bin_path} %F
"""
    return _write(dolphin_menu_path(), content)


def _pcmanfm(bin_path):
    content = f"""[Desktop Entry]
Type=Action
Name={ACTION_NAME}
Icon={ICON}
Profiles=files;

[Profile files]
Exec={bin_path} %F
"""
    return _write(pcmanfm_action_path(), content)


THUNAR_UID = "filetype-icon"


def _thunar(bin_path):
    """Añade (o actualiza) una acción personalizada en uca.xml."""
    path = thunar_config_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        with open(path, "rb") as fh:
            backup_dir = os.path.join(paths.backups_dir(), "thunar")
            os.makedirs(backup_dir, exist_ok=True)
            with open(os.path.join(backup_dir, "uca.xml.bak"), "wb") as out:
                out.write(fh.read())
        try:
            tree = ET.parse(path)
            root = tree.getroot()
        except ET.ParseError:
            return None  # no se toca un fichero que no sabemos leer
    else:
        root = ET.Element("actions")
        tree = ET.ElementTree(root)
    for action in list(root):
        if action.findtext("unique-id") == THUNAR_UID:
            root.remove(action)
    action = ET.SubElement(root, "action")
    ET.SubElement(action, "icon").text = ICON
    ET.SubElement(action, "name").text = ACTION_NAME
    ET.SubElement(action, "unique-id").text = THUNAR_UID
    ET.SubElement(action, "command").text = f"{bin_path} %F"
    ET.SubElement(action, "description").text = ACTION_COMMENT
    ET.SubElement(action, "patterns").text = "*"
    ET.SubElement(action, "directories")  # vacío: no se muestra en carpetas
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return path


HANDLERS = {
    "nemo": _nemo,
    "nautilus": lambda bin_path: [_nautilus_script(bin_path),
                                  _nautilus_extension(bin_path)],
    "dolphin": _dolphin,
    "thunar": _thunar,
    "pcmanfm": _pcmanfm,
}


# --------------------------------------------------------------------------- #
# instalar / desinstalar
# --------------------------------------------------------------------------- #

def install(bin_path, only=None, managers=None):
    """Escribe la integración de cada explorador detectado."""
    os.makedirs(paths.store_dir(), exist_ok=True)
    results = []
    for manager in (managers if managers is not None else detect(only)):
        entry = {"id": manager["id"], "label": manager["label"],
                 "binary": manager["binary_path"], "files": [],
                 "supported": manager["supported"]}
        handler = HANDLERS.get(manager["id"])
        if handler is None:
            entry["error"] = "sin integración para este explorador"
            results.append(entry)
            continue
        try:
            written = handler(os.path.abspath(bin_path))
        except Exception as exc:  # no tumbar la instalación por uno
            entry["error"] = str(exc)
            results.append(entry)
            continue
        if isinstance(written, str):
            written = [written]
        entry["files"] = [p for p in (written or []) if p]
        results.append(entry)
    return results


def _thunar_remove():
    path = thunar_config_path()
    if not os.path.exists(path):
        return None
    try:
        tree = ET.parse(path)
        root = tree.getroot()
    except ET.ParseError:
        return None
    removed = False
    for action in list(root):
        if action.findtext("unique-id") == THUNAR_UID:
            root.remove(action)
            removed = True
    if removed:
        ET.indent(tree, space="  ")
        tree.write(path, encoding="utf-8", xml_declaration=True)
        return path
    return None


def uninstall():
    """Borra todas las integraciones que haya escrito esta aplicación."""
    removed = []
    for path in (nemo_action_path(), nautilus_script_path(),
                 nautilus_extension_path(), dolphin_menu_path(),
                 pcmanfm_action_path()):
        found = _remove(path)
        if found:
            removed.append(found)
    thunar = _thunar_remove()
    if thunar:
        removed.append(thunar)
    return removed


def report(entries):
    """Resumen legible de lo instalado (para la salida de install.sh)."""
    lines = []
    for entry in entries:
        state = entry["label"]
        if entry.get("error"):
            state += f": {entry['error']}"
        elif entry["files"]:
            state += ": " + ", ".join(os.path.basename(p) for p in entry["files"])
        else:
            state += ": sin cambios"
        lines.append(state)
    return "\n".join(lines)


def as_json(entries):
    return json.dumps(entries, indent=2, ensure_ascii=False)
