"""Pruebas de la lógica, aisladas en XDG_DATA_HOME temporal.

Se ejecutan con pytest o directamente: python3 tests/test_core.py
"""

import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="fti-test-")
os.environ["XDG_DATA_HOME"] = os.path.join(TMP, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(TMP, "config")
os.environ["XDG_CACHE_HOME"] = os.path.join(TMP, "cache")
os.environ.pop("XDG_DATA_DIRS", None)

from filetypeicon import core, mimedb, paths, svgicon  # noqa: E402

SIMPLE_SVG = b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">
  <rect x="3" y="3" width="18" height="18" rx="4" fill="#c0392b"/>
</svg>
"""


def svg_file(name, payload=SIMPLE_SVG):
    path = os.path.join(TMP, name)
    with open(path, "wb") as fh:
        fh.write(payload)
    return path


def icon_names(mime):
    """Iconos que GIO asocia al tipo, en un proceso nuevo (sin caché)."""
    code = "\n".join([
        "import sys, gi",
        "gi.require_version('Gio', '2.0')",
        "from gi.repository import Gio",
        "print(','.join(Gio.content_type_get_icon(sys.argv[1]).get_names()))",
    ])
    out = subprocess.run([sys.executable, "-c", code, mime],
                         capture_output=True, text=True).stdout.strip()
    return out.split(",") if out else []


def query_type(ext):
    """Tipo por nombre, en un proceso nuevo (sin caché de este proceso)."""
    sys.path.insert(0, ROOT)
    code = (
        "import sys, gi\n"
        "gi.require_version('Gio', '2.0')\n"
        "from gi.repository import Gio\n"
        "print(Gio.content_type_guess(sys.argv[1], None)[0])\n"
    )
    out = subprocess.run([sys.executable, "-c", code, "x." + ext],
                         capture_output=True, text=True).stdout.strip()
    return out


def test_extension_detection():
    assert mimedb.guess_type_for_ext("stl") == "model/stl"
    assert mimedb.guess_type_for_ext("jpg") == "image/jpeg"
    assert mimedb.guess_type_for_ext("zzzz") == "application/octet-stream"
    # Los globs ambiguos (.obj lo reclaman model/obj y application/x-tgif) se
    # resuelven como lo haga GIO, no con un desempate propio.
    for ext in ("obj", "step", "3mf", "tar.gz"):
        assert mimedb.guess_type_for_ext(ext) == query_type(ext), ext


def test_plan_unique_type():
    plan = mimedb.plan_for_ext("stl")
    assert plan.mime == "model/stl"
    assert plan.dedicated is False
    assert plan.target_mime == "model/stl"
    assert plan.icon_name == "model-stl"


def test_plan_shared_type_is_isolated():
    plan = mimedb.plan_for_ext("jpg")
    assert plan.dedicated is True
    assert plan.target_mime == "image/x-ext-jpg"
    assert "jpeg" in plan.shared_with


def test_plan_generic_type():
    plan = mimedb.plan_for_ext("kicad_pcb")
    assert plan.mime == "application/octet-stream"
    assert plan.dedicated is True
    assert plan.target_mime == "application/x-ext-kicad_pcb"


def test_svg_validation():
    utf16 = b"\xff\xfe" + SIMPLE_SVG.decode().encode("utf-16-le")
    assert svgicon.normalize(utf16).startswith(b"<svg")
    for bad in (b"", b"no soy un svg", b"<html></html>",
                b'<svg xmlns="http://www.w3.org/2000/svg"/>'):
        try:
            svgicon.validate(bad)
        except svgicon.SvgError:
            pass
        else:
            raise AssertionError(f"debió rechazarse: {bad[:40]!r}")


def test_apply_and_restore_unique_type():
    svg = svg_file("icon.svg")
    result = core.apply_to_ext("stl", svg, generate_pngs=True)
    assert result["observed_type"] == "model/stl"
    assert os.path.exists(result["package"])
    text = open(result["package"], encoding="utf-8").read()
    assert 'generic-icon name="model-stl"' in text, text
    assert query_type("stl") == "model/stl"
    installed_svg = os.path.join(paths.hicolor_dir(), "scalable",
                                 "mimetypes", "model-stl.svg")
    assert os.path.exists(installed_svg)
    assert b"#c0392b" in open(installed_svg, "rb").read()  # es nuestro SVG
    assert os.path.exists(os.path.join(paths.hicolor_dir(), "48x48",
                                       "mimetypes", "model-stl.png"))
    cache = os.path.join(paths.hicolor_dir(), "icon-theme.cache")
    assert os.path.exists(cache), "falta refrescar icon-theme.cache"
    assert b"model-stl" in open(cache, "rb").read()


    core.restore_ext("stl")
    assert query_type("stl") == "model/stl"
    assert not os.path.exists(installed_svg)
    assert not os.path.exists(result["package"])  # lo creamos nosotros


def test_apply_does_not_touch_sibling_extension():
    svg = svg_file("icon.jpg.svg")
    result = core.apply_to_ext("jpg", svg)
    assert result["target_mime"] == "image/x-ext-jpg"
    assert query_type("jpg") == "image/x-ext-jpg"
    assert query_type("jpeg") == "image/jpeg"
    assert query_type("JPG") == "image/x-ext-jpg"
    core.restore_ext("jpg")
    assert query_type("jpg") == "image/jpeg"


def test_existing_user_package_is_preserved():
    package = os.path.join(paths.user_packages_dir(), "model-stl.xml")
    os.makedirs(os.path.dirname(package), exist_ok=True)
    with open(package, "w", encoding="utf-8") as fh:
        fh.write("""<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="model/stl">
    <comment>Mi comentario</comment>
    <comment xml:lang="es">Modelo STL personalizado</comment>
    <glob pattern="*.stl"/>
    <alias type="model/x.stl-ascii"/>
    <generic-icon name="otro-icono"/>
  </mime-type>
</mime-info>
""")
    svg = svg_file("icon2.svg")
    result = core.apply_to_ext("stl", svg)
    assert result["backup"] and os.path.exists(result["backup"])
    text = open(package, encoding="utf-8").read()
    assert "Mi comentario" in text
    assert "model/x.stl-ascii" in text
    assert "otro-icono" not in text
    assert "model-stl" in text
    # El generic-icon debe quedar DENTRO del namespace: con el tag pelado
    # shared-mime-info lo ignora en silencio y el tipo vuelve al genérico.
    import xml.etree.ElementTree as ET
    root = ET.parse(package).getroot()
    icons = [e for e in root.iter() if str(e.tag).endswith("generic-icon")]
    assert icons and icons[0].get("name") == "model-stl", icons
    assert str(icons[0].tag).startswith("{"), icons[0].tag
    core.restore_ext("stl")
    text = open(package, encoding="utf-8").read()
    # Vuelve el contenido propio del paquete, pero sin icono personalizado:
    # manda el genérico del sistema.
    assert "otro-icono" not in text
    assert "model-stl" not in text
    assert "Mi comentario" in text
    assert "model/x.stl-ascii" in text
    assert "image-x-generic" in icon_names("model/stl")


def test_existing_icon_is_backed_up_but_not_restored():
    """Restaurar deja el icono genérico; no reinstala el personalizado previo."""
    original = os.path.join(paths.hicolor_dir(), "scalable", "mimetypes",
                            "model-stl.svg")
    os.makedirs(os.path.dirname(original), exist_ok=True)
    user_svg = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
                b'<rect width="24" height="24" fill="#123456"/></svg>')
    with open(original, "wb") as fh:
        fh.write(user_svg)
    core.apply_to_ext("stl", svg_file("icon5.svg"))
    with open(original, "rb") as fh:
        assert b"#123456" not in fh.read(), "el icono del usuario debe pisarse"
    entry = [e for e in core.installed() if e["ext"] == "stl"][0]
    assert entry["overwritten"], entry
    core.restore_ext("stl")
    assert not os.path.exists(original), "no debe volver el icono personalizado"
    saved = [p for p in entry["overwritten"].values() if os.path.exists(p)]
    assert saved, "lo pisado se conserva en la copia de seguridad"


def test_apply_many_reports_errors():
    svg = svg_file("icon3.svg")
    out = core.apply_many(["obj", "../mala"], svg, generate_pngs=False)
    assert len(out["results"]) == 1
    assert out["errors"] and out["errors"][0]["ext"] == "../mala"
    core.restore_ext("obj")


def test_theme_detection_survives_missing_schemas():
    """En Ubuntu no existe org.cinnamon.desktop.interface: no debe abortar.

    Gio.Settings.new() con un esquema ausente llama a g_error() (GLib-GIO-ERROR,
    Aborted), un crash que no se puede capturar con try/except.
    """
    import subprocess
    empty = os.path.join(TMP, "no-schemas")
    os.makedirs(empty, exist_ok=True)
    env = dict(os.environ)
    env["GSETTINGS_SCHEMA_DIR"] = empty
    code = ("import sys\n"
            f"sys.path.insert(0, {ROOT!r})\n"
            "from filetypeicon import svgicon\n"
            "print(svgicon._settings_theme())\n"
            "print(svgicon.active_theme())\n")
    result = subprocess.run([sys.executable, "-c", code], env=env,
                            capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert "GLib-GIO-ERROR" not in result.stderr, result.stderr


def test_nemo_action_semantics():
    """La acción debe verse con UN fichero seleccionado y no en carpetas."""
    import configparser
    path = os.path.join(ROOT, "data", "filetype-icon.nemo_action.in")
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(path)
    section = cfg["Nemo Action"]
    assert section["Selection"] == "notnone", section["Selection"]
    assert section["Extensions"].strip().rstrip(";") in ("nodirs", "any")
    assert "%F" in section["Exec"]


if __name__ == "__main__":
    failed = []
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:
                failed.append(name)
                print(f"FAIL {name}: {exc!r}")
    shutil.rmtree(TMP, ignore_errors=True)
    print(f"\n{len(failed)} fallos" if failed else "\nTodo OK")
    sys.exit(1 if failed else 0)
