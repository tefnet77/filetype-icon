"""Diálogo de búsqueda en línea sin red: resultados y selección.

Necesita servidor gráfico. Ejecutar: python3 tests/test_ui_online.py
"""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="fti-ui-online-")
os.environ["XDG_DATA_HOME"] = os.path.join(TMP, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(TMP, "config")
os.environ["XDG_CACHE_HOME"] = os.path.join(TMP, "cache")

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import GLib  # noqa: E402

from filetypeicon import ui  # noqa: E402

SVG_OK = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
          b'<rect width="24" height="24" fill="#3366cc"/></svg>')
SVG_BAD = b"no soy un svg"

app = ui.App(files=[])
state = {}


def build_dialog():
    window = app.get_active_window()
    picked = []

    def on_pick(data, title, page):
        picked.append((data, title))
        window.load_svg_bytes(data, title, page)

    dialog = ui.OnlineDialog("", on_pick)
    dialog.present(window)

    good = {"title": "STL File Icon", "page": "https://uxwing.com/x/",
            "svg": "https://uxwing.com/x.svg", "data": SVG_OK}
    bad = {"title": "Roto", "page": "https://uxwing.com/y/",
           "svg": "https://uxwing.com/y.svg", "data": SVG_BAD}

    dialog._show_results([good])
    children = 0
    child = dialog.grid.get_first_child()
    while child is not None:
        children += 1
        child = child.get_next_sibling()
    state["tiles"] = children
    state["status"] = dialog.status.get_text()

    # Un SVG inválido no debe seleccionarse.
    dialog._pick(bad)
    state["picked_after_bad"] = len(picked)
    # Uno válido sí, y el diálogo se cierra dejando el icono en la ventana.
    dialog._pick(good)
    state["picked_after_good"] = len(picked)
    state["title"] = picked[0][1] if picked else None
    state["window_has_svg"] = window.svg_bytes is not None
    state["preview_visible"] = window.preview_box.get_visible()
    state["apply_sensitive"] = window.apply_button.get_sensitive()
    app.quit()
    return False


GLib.timeout_add(1000, build_dialog)
app.run([sys.argv[0]])

print("iconos en la cuadrícula:", state.get("tiles"))
print("estado:", state.get("status"))
print("seleccionado tras SVG roto:", state.get("picked_after_bad"))
print("seleccionado tras SVG válido:", state.get("picked_after_good"))
print("título usado:", state.get("title"))
print("ventana con SVG:", state.get("window_has_svg"))
print("previsualización visible:", state.get("preview_visible"))
print("aplicar activo:", state.get("apply_sensitive"))

ok = all([state.get("tiles") == 1,
          state.get("picked_after_bad") == 0,
          state.get("picked_after_good") == 1,
          state.get("title") == "STL File Icon",
          state.get("window_has_svg") is True,
          state.get("preview_visible") is True,
          state.get("apply_sensitive") is False])  # sin ficheros no hay extensión
print("RESULTADO:", "OK" if ok else "FALLO")
sys.exit(0 if ok else 1)
