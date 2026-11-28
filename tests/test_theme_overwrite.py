"""Precedencia del tema: detectar el conflicto y sobrescribir (o no).

Aislado en XDG_* temporales, con un tema de prueba con la misma estructura que
Mint-Y (`mimetypes/48`, `mimetypes/scalable`, `@2x`). Ejecutar:
    python3 tests/test_theme_overwrite.py
"""

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="fti-theme-")
os.environ["XDG_DATA_HOME"] = os.path.join(TMP, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(TMP, "config")
os.environ["XDG_CACHE_HOME"] = os.path.join(TMP, "cache")

from filetypeicon import core, paths, svgicon  # noqa: E402

THEME = "FakeTheme"
SVG_BYTES = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
             b'<rect x="2" y="2" width="20" height="20" rx="5" fill="#2e86de"/>'
             b'</svg>')
ORIGINAL = b"icono-original-del-tema"

SVG = os.path.join(TMP, "icono.svg")
with open(SVG, "wb") as fh:
    fh.write(SVG_BYTES)

base = os.path.join(paths.data_home(), "icons", THEME)
os.makedirs(base, exist_ok=True)
DIRS = [("mimetypes/16", 16, 1, "Fixed"),
        ("mimetypes/48", 48, 1, "Fixed"),
        ("mimetypes/48@2x", 48, 2, "Fixed"),
        ("mimetypes/scalable", 48, 1, "Scalable")]
with open(os.path.join(base, "index.theme"), "w", encoding="utf-8") as fh:
    fh.write("[Icon Theme]\nName=FakeTheme\nComment=prueba\n"
             f"Directories={','.join(d[0] for d in DIRS)}\n")
    for rel, size, scale, kind in DIRS:
        fh.write(f"\n[{rel}]\nSize={size}\nScale={scale}\nType={kind}\n"
                 "Context=MimeTypes\n")

# Iconos del tema que compiten: el normal y el simbólico.
COMPETIDORES = [(rel, kind) for rel, _s, _e, kind in DIRS]
for rel, kind in COMPETIDORES:
    for nombre in ("model-stl", "model-stl-symbolic"):
        ruta = os.path.join(base, rel, nombre + (".svg" if kind == "Scalable" else ".png"))
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "wb") as fh:
            fh.write(ORIGINAL)

svgicon.active_theme = lambda: THEME   # el tema activo, sin escritorio real

estado = {}
conflicto = svgicon.theme_conflict("model-stl")
estado["detecta"] = conflicto is not None
estado["proveedores"] = conflicto["providers"] if conflicto else []
estado["simbólico"] = bool(conflicto and conflicto["symbolic"])


def intactos():
    for rel, kind in COMPETIDORES:
        for nombre in ("model-stl", "model-stl-symbolic"):
            ruta = os.path.join(base, rel, nombre + (".svg" if kind == "Scalable" else ".png"))
            with open(ruta, "rb") as fh:
                if fh.read() != ORIGINAL:
                    return False
    return True


# --- keep: no debe tocar el tema y debe avisar ------------------------------
r_keep = core.apply_to_ext("stl", SVG, generate_pngs=True, clear_thumbs=False,
                           theme_mode="keep")
estado["keep_visible"] = r_keep["visible"]
estado["keep_intacto"] = intactos()
estado["keep_avisa"] = any("no se verá" in w for w in r_keep["warnings"])

# --- overwrite: icono + simbólico, respetando tamaños del tema --------------
r_over = core.apply_to_ext("stl", SVG, generate_pngs=True, clear_thumbs=False,
                           theme_mode="overwrite")
esperados = [os.path.join(base, rel, nombre + (".svg" if kind == "Scalable" else ".png"))
             for rel, kind in COMPETIDORES
             for nombre in ("model-stl", "model-stl-symbolic")]
estado["over_visible"] = r_over["visible"]
estado["over_ficheros"] = all(os.path.exists(p) for p in esperados)
estado["over_cambiados"] = not intactos()
estado["over_manifest"] = bool((r_over.get("theme") or {}).get("overwrite"))

# El PNG de 48@2x debe haberse generado a 96 px
try:
    import gi
    gi.require_version("GdkPixbuf", "2.0")
    from gi.repository import GdkPixbuf
    pb = GdkPixbuf.Pixbuf.new_from_file(os.path.join(base, "mimetypes/48@2x",
                                                     "model-stl.png"))
    estado["over_escala"] = (pb.get_width(), pb.get_height()) == (96, 96)
except Exception as exc:  # pragma: no cover
    estado["over_escala"] = f"error: {exc}"

# --- restaurar: devuelve el tema a su estado -------------------------------
r_rest = core.restore_ext("stl")
estado["rest_originales"] = not any(os.path.exists(p) for p in esperados)
estado["rest_incluye_tema"] = any(THEME in p for p in r_rest["removed"])

print("detecta:", estado["detecta"], "| proveedores:", estado["proveedores"],
      "| simbólico:", estado["simbólico"])
print("keep: visible =", estado["keep_visible"], "| tema intacto:",
      estado["keep_intacto"], "| avisa:", estado["keep_avisa"])
print("overwrite: visible =", estado["over_visible"], "| ficheros:",
      estado["over_ficheros"], "| cambiados:", estado["over_cambiados"],
      "| manifiesto:", estado["over_manifest"], "| 48@2x=96px:", estado["over_escala"])
print("restaurar: sin ficheros nuestros =", estado["rest_originales"],
      "| toca el tema:", estado["rest_incluye_tema"])

ok = all([estado["detecta"], THEME in estado["proveedores"],
          estado["simbólico"] is True,
          estado["keep_visible"] is False, estado["keep_intacto"],
          estado["keep_avisa"], estado["over_visible"] is True,
          estado["over_ficheros"], estado["over_cambiados"],
          estado["over_manifest"], estado["over_escala"] is True,
          estado["rest_originales"], estado["rest_incluye_tema"]])
print("RESULTADO:", "OK" if ok else "FALLO")
sys.exit(0 if ok else 1)
