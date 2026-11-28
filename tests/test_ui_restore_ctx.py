"""Restaurar desde el menú contextual (con ficheros): SÍ debe cerrar.

Necesita servidor gráfico. Usa XDG_* temporales.
Ejecutar:  python3 tests/test_ui_restore_ctx.py
"""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="fti-ui-restore-ctx-")
os.environ["XDG_DATA_HOME"] = os.path.join(TMP, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(TMP, "config")
os.environ["XDG_CACHE_HOME"] = os.path.join(TMP, "cache")

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import GLib  # noqa: E402

from filetypeicon import core, paths, ui  # noqa: E402

SVG = os.path.join(TMP, "icono.svg")
with open(SVG, "w", encoding="utf-8") as fh:
    fh.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
             '<rect x="2" y="2" width="20" height="20" rx="5" fill="#2e86de"/></svg>')

FILE = os.path.join(TMP, "pieza.stl")
open(FILE, "w").close()

core.apply_to_ext("stl", SVG, generate_pngs=False)

app = ui.App(files=[FILE])
state = {}


def check():
    window = app.get_active_window()
    if window is None:
        app.quit()
        return False
    state["selection_locked"] = window.selection_locked
    window.connect("close-request",
                   lambda *_: state.update(closed_after_restore=True) or False)
    window.confirm_restore("stl")
    dialog = window.restore_dialog
    if dialog is None:
        state["error"] = "sin diálogo"
        app.quit()
        return False
    dialog.emit("response", "restore")
    GLib.timeout_add(1500, lambda: app.quit() or False)
    return False


GLib.timeout_add(1200, check)
app.run([sys.argv[0]])

state["installed_after"] = [e["ext"] for e in core.installed()]

print("selection_locked:", state.get("selection_locked"))
print("ventana cerrada tras restaurar:", state.get("closed_after_restore"))
print("instalado después:", state["installed_after"])

ok = all([state.get("selection_locked") is True,
          state.get("closed_after_restore") is True,
          state["installed_after"] == []])
print("RESULTADO:", "OK" if ok else "FALLO")
sys.exit(0 if ok else 1)
