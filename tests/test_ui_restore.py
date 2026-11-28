"""Restaurar con la app abierta a mano: NO debe cerrar la ventana.

Necesita servidor gráfico. Usa XDG_* temporales.
Ejecutar:  python3 tests/test_ui_restore.py
"""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="fti-ui-restore-")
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

# Estado previo: un icono aplicado que la ventana podrá restaurar.
core.apply_to_ext("stl", SVG, generate_pngs=False)
installed_before = [e["ext"] for e in core.installed()]

# Sin ficheros: como abrirla desde el menú de aplicaciones.
app = ui.App(files=[])
state = {"installed_before": installed_before}


def check():
    global window
    window = app.get_active_window()
    if window is None:
        app.quit()
        return False
    state["selection_locked"] = window.selection_locked
    window.connect("close-request",
                   lambda *_: state.update(closed_after_restore=True) or False)
    state["preview_visible"] = window.preview_box.get_visible()
    state["apply_sensitive"] = window.apply_button.get_sensitive()
    window.confirm_restore("stl")

    dialog = window.restore_dialog
    if dialog is None:
        state["error"] = "sin diálogo"
        app.quit()
        return False
    # Equivale a pulsar el botón «Restaurar».
    dialog.emit("response", "restore")
    state["banner"] = window.banner.get_revealed()
    state["banner_text"] = window.banner.get_title()
    GLib.timeout_add(1500, lambda: app.quit() or False)
    return False


GLib.timeout_add(1200, check)
app.run([sys.argv[0]])

state["installed_after"] = [e["ext"] for e in core.installed()]
state["icon_file"] = os.path.exists(
    os.path.join(paths.hicolor_dir(), "scalable", "mimetypes", "model-stl.svg"))

print("instalado antes:", state["installed_before"])
print("selection_locked:", state.get("selection_locked"))
print("ventana cerrada tras restaurar:", state.get("closed_after_restore"))
print("banner:", state.get("banner"), "|", state.get("banner_text"))
print("previsualización visible sin SVG:", state.get("preview_visible"))
print("botón aplicar activo sin SVG:", state.get("apply_sensitive"))
print("instalado después:", state["installed_after"])
print("icono aún en disco:", state["icon_file"])

ok = all([state["installed_before"] == ["stl"],
          state.get("selection_locked") is False,
          state.get("closed_after_restore") is not True,
          state.get("banner") is True,
          state.get("preview_visible") is False,
          state.get("apply_sensitive") is False,
          state["installed_after"] == [],
          state["icon_file"] is False])
print("RESULTADO:", "OK" if ok else "FALLO")
sys.exit(0 if ok else 1)
