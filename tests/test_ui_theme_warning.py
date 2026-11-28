"""Aviso al elegir icono cuando el tema ya tiene ese nombre.

Comprueba que sale el diálogo, que la elección se guarda y que el subtítulo
lo refleja. Necesita servidor gráfico y usa XDG_* temporales.
Ejecutar:  python3 tests/test_ui_theme_warning.py
"""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="fti-ui-theme-")
os.environ["XDG_DATA_HOME"] = os.path.join(TMP, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(TMP, "config")
os.environ["XDG_CACHE_HOME"] = os.path.join(TMP, "cache")

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import GLib  # noqa: E402

from filetypeicon import paths, svgicon, ui  # noqa: E402

THEME = "FakeTheme"
base = os.path.join(paths.data_home(), "icons", THEME, "mimetypes", "48")
os.makedirs(base, exist_ok=True)
with open(os.path.join(paths.data_home(), "icons", THEME, "index.theme"), "w",
          encoding="utf-8") as fh:
    fh.write("[Icon Theme]\nName=FakeTheme\nDirectories=mimetypes/48\n\n"
             "[mimetypes/48]\nSize=48\nType=Fixed\nContext=MimeTypes\n")
for nombre in ("model-stl.png", "model-stl-symbolic.png"):
    with open(os.path.join(base, nombre), "wb") as fh:
        fh.write(b"original")

svgicon.active_theme = lambda: THEME

SVG = os.path.join(TMP, "icono.svg")
with open(SVG, "w", encoding="utf-8") as fh:
    fh.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
             '<rect x="2" y="2" width="20" height="20" rx="5" fill="#c0392b"/>'
             '</svg>')

FICHERO = os.path.join(TMP, "pieza.stl")
open(FICHERO, "w").close()

app = ui.App(files=[FICHERO])
state = {}


def check():
    global window
    window = app.get_active_window()
    if window is None:
        app.quit()
        return False
    window.close = lambda *a, **k: state.update(cerrada=True)
    state["hay_conflicto"] = "stl" in window.theme_conflicts
    state["subtitulo_inicial"] = window.svg_row.get_subtitle()

    window.load_svg(SVG)
    state["tras_cargar"] = window.svg_row.get_subtitle()
    dialogo = getattr(window, "theme_dialog", None)
    state["dialogo"] = dialogo is not None
    if dialogo is None:
        state["error"] = "sin diálogo tras cargar el SVG"
        app.quit()
        return False

    # Equivale a pulsar «Sobrescribir en el tema».
    dialogo.emit("response", "overwrite")
    state["decision"] = window.theme_choices.get("stl")
    state["subtitulo_tras"] = window.svg_row.get_subtitle()

    window.apply()
    state["cerrada"] = state.get("cerrada", False)
    state["tema_escrito"] = os.path.exists(
        os.path.join(base, "model-stl.png")) and \
        open(os.path.join(base, "model-stl.png"), "rb").read() != b"original"
    state["simbolico_escrito"] = os.path.exists(
        os.path.join(base, "model-stl-symbolic.png")) and \
        open(os.path.join(base, "model-stl-symbolic.png"), "rb").read() != b"original"
    state["banner"] = window.banner.get_title()
    GLib.timeout_add(800, lambda: app.quit() or False)
    return False


GLib.timeout_add(1200, check)
app.run([sys.argv[0]])

print("conflicto detectado:", state.get("hay_conflicto"))
print("diálogo mostrado:", state.get("dialogo"))
print("subtítulo antes:", state.get("subtitulo_inicial"))
print("subtítulo al cargar SVG:", state.get("tras_cargar"))
print("decisión:", state.get("decision"))
print("subtítulo tras decidir:", state.get("subtitulo_tras"))
print("tema sobrescrito:", state.get("tema_escrito"),
      "| simbólico:", state.get("simbolico_escrito"))
print("ventana cerrada:", state.get("cerrada"))
print("banner:", state.get("banner"))

ok = all([state.get("hay_conflicto") is True,
          state.get("dialogo") is True,
          "no visible" in (state.get("tras_cargar") or ""),
          state.get("decision") == "overwrite",
          "sobrescribe" in (state.get("subtitulo_tras") or ""),
          state.get("tema_escrito") is True,
          state.get("simbolico_escrito") is True,
          state.get("cerrada") is True])   # venía del menú contextual
print("RESULTADO:", "OK" if ok else "FALLO")
sys.exit(0 if ok else 1)
