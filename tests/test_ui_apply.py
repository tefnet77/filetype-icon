"""Prueba de integración de la UI sin tocar el escritorio.

Necesita un servidor gráfico (Wayland/X11). Usa XDG_DATA_HOME temporal.
Ejecutar:  python3 tests/test_ui_apply.py
"""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="fti-ui-")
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
             '<rect x="2" y="2" width="20" height="20" rx="5" fill="#2e86de"/>'
             '<circle cx="12" cy="12" r="4" fill="#ffffff"/></svg>')

file_path = os.path.join(TMP, "pieza.stl")
open(file_path, "w").close()

app = ui.App(files=[file_path], svg=SVG)
state = {}


def check():
    global window
    window = app.get_active_window()
    state["window"] = window is not None
    state["exts"] = list(window.exts) if window else []
    state["svg_loaded"] = window.svg_bytes is not None if window else False
    state["apply_enabled"] = (window.apply_button.get_sensitive()
                              if window else False)
    state["add_row_visible"] = window.add_row.get_visible() if window else None
    state["selection_locked"] = window.selection_locked if window else None
    state["resizable"] = window.get_resizable() if window else None
    state["preview_visible"] = window.preview_box.get_visible() if window else None
    state["decoration_layout"] = (window.header.get_decoration_layout()
                                  if window else None)
    if window is None:
        app.quit()
        return False
    # close() destruye en el siguiente ciclo: se registra con la señal.
    window.connect("close-request",
                   lambda *_: state.update(closed_after_apply=True) or False)
    window.apply()
    state["rows_after_apply"] = len(window.installed_rows)
    # Red de seguridad por si cerrar la ventana no acabara con la aplicación.
    GLib.timeout_add(1500, lambda: app.quit() or False)
    return False


GLib.timeout_add(1200, check)
app.run([sys.argv[0]])

state["icon_installed"] = os.path.exists(
    os.path.join(paths.hicolor_dir(), "scalable", "mimetypes", "model-stl.svg"))
state["package"] = os.path.join(paths.user_packages_dir(), "model-stl.xml")
state["package_written"] = os.path.exists(state["package"])

print("ventana:", state.get("window"))
print("extensiones:", state.get("exts"))
print("svg cargado:", state.get("svg_loaded"))
print("aplicar activo:", state.get("apply_enabled"))
print("fila añadir extensión visible:", state.get("add_row_visible"))
print("ventana cerrada tras aplicar:", state.get("closed_after_apply"))
print("filas instaladas:", state.get("rows_after_apply"))
print("icono en disco:", state.get("icon_installed"))
print("paquete escrito:", state.get("package_written"))

ok = all([state.get("window"), state.get("exts") == ["stl"],
          state.get("svg_loaded"), state.get("apply_enabled"),
          state.get("add_row_visible") is False,
          state.get("selection_locked") is True,
          state.get("resizable") is False,
          state.get("preview_visible") is True,
          "minimize" not in (state.get("decoration_layout") or ""),
          "maximize" not in (state.get("decoration_layout") or ""),
          state.get("closed_after_apply") is True,
          state.get("rows_after_apply") == 1, state.get("icon_installed"),
          state.get("package_written")])
if state.get("package_written"):
    print("--- paquete ---")
    print(open(state["package"], encoding="utf-8").read())
core.restore_ext("stl")
print("RESULTADO:", "OK" if ok else "FALLO")
sys.exit(0 if ok else 1)
