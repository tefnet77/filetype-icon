"""Validación, conversión y despliegue del SVG como icono de tipo MIME."""

import io
import os
import warnings
import xml.etree.ElementTree as ET

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf  # noqa: E402

from . import paths
from .i18n import _  # noqa: E402

SIZES = (16, 24, 32, 48, 64, 128, 256)

warnings.filterwarnings("ignore", category=DeprecationWarning)


class SvgError(Exception):
    pass


def normalize(data):
    """Devuelve el SVG en UTF-8 sin BOM, listo para guardar.

    Un SVG guardado en UTF-16 (habitual al exportar desde CAD/Illustrator o
    desde Windows) se "encuentra" pero GTK no lo rasteriza y cae al icono
    genérico en silencio; aquí se convierte antes de instalarlo.
    """
    if not data or not data.strip():
        raise SvgError(_("El archivo está vacío."))
    text = None
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            text = data.decode("utf-16")
        except UnicodeDecodeError as exc:
            raise SvgError(_("UTF-16 ilegible: {error}").format(error=exc)) from exc
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise SvgError(_("El archivo no está en UTF-8 ni en UTF-16."))
    text = text.lstrip("\ufeff \t\r\n")
    if not text.startswith("<"):
        raise SvgError(_("El archivo no parece un SVG (no empieza por «<»)."))
    return text.encode("utf-8")


def _check_root(svg_bytes):
    try:
        root = ET.fromstring(svg_bytes)
    except ET.ParseError as exc:
        raise SvgError(_("XML mal formado: {error}").format(error=exc)) from exc
    tag = root.tag.rsplit("}", 1)[-1]
    if tag.lower() != "svg":
        raise SvgError(_("El elemento raíz es «{tag}», no «svg».").format(tag=tag))


def _render_pixbuf(svg_bytes, size):
    """Rasteriza con el cargador SVG de gdk-pixbuf (sin depender de cairo)."""
    loader = GdkPixbuf.PixbufLoader()
    loader.set_size(int(size), int(size))
    loader.write(svg_bytes)
    loader.close()
    pixbuf = loader.get_pixbuf()
    if pixbuf is None:
        raise SvgError(_("El SVG no se pudo rasterizar."))
    return pixbuf


def _render_cairo(svg_bytes, size):
    """Alternativa clásica: librsvg dibujando sobre cairo."""
    try:
        import cairo
        import gi
        gi.require_version("Rsvg", "2.0")
        from gi.repository import Rsvg
    except Exception as exc:
        raise SvgError(_("No hay un rasterizador SVG disponible: {error}").format(
            error=exc)) from exc
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(size), int(size))
    context = cairo.Context(surface)
    handle = Rsvg.Handle.new_from_data(svg_bytes)
    rect = Rsvg.Rectangle()
    rect.x, rect.y = 0.0, 0.0
    rect.width = rect.height = float(size)
    handle.render_document(context, rect)
    surface.flush()
    return surface


def _raster(svg_bytes, size):
    """Rasteriza con gdk-pixbuf y, si ese cargador falla, con librsvg+cairo.

    Devuelve un GdkPixbuf o un cairo.ImageSurface. El primer método no necesita
    `python3-gi-cairo` (que es lo que provoca «could not find foreign type
    Context» cuando falta); el segundo cubre los sistemas donde el cargador de
    gdk-pixbuf no está operativo (por ejemplo si su sandbox no puede lanzarse).
    """
    try:
        return _render_pixbuf(svg_bytes, size)
    except Exception as first:
        try:
            return _render_cairo(svg_bytes, size)
        except Exception:
            raise first


def coverage(obj):
    """Píxeles con alfa distinto de 0; 0 = icono invisible."""
    if isinstance(obj, GdkPixbuf.Pixbuf):
        width, height = obj.get_width(), obj.get_height()
        channels = obj.get_n_channels()
        if channels < 4:
            return width * height
        stride = obj.get_rowstride()
        data = obj.get_pixels()
        count = 0
        for y in range(height):
            row = data[y * stride:(y + 1) * stride]
            for x in range(width):
                if row[4 * x + 3] > 8:
                    count += 1
        return count
    width, height = obj.get_width(), obj.get_height()
    stride = obj.get_stride()
    data = obj.get_data()
    count = 0
    for y in range(height):
        row = data[y * stride:(y + 1) * stride]
        for x in range(width):
            if row[4 * x + 3] > 8:
                count += 1
    return count


def validate(data):
    """Normaliza y comprueba que el SVG dibuja algo de verdad."""
    svg = normalize(data)
    _check_root(svg)
    for size in (256, 48, 16):
        if coverage(_raster(svg, size)) == 0:
            raise SvgError(_(
                "El SVG se puede leer pero no dibuja nada a {size}px "
                "(¿todo transparente o fuera del viewBox?).").format(size=size))
    return svg


def png_bytes(svg_bytes, size):
    obj = _raster(svg_bytes, size)
    if isinstance(obj, GdkPixbuf.Pixbuf):
        ok, buffer = obj.save_to_bufferv("png", [], [])
        if not ok or buffer is None:
            raise SvgError(_("No se pudo generar el PNG del icono."))
        return bytes(buffer)
    buffer = io.BytesIO()
    obj.write_to_png(buffer)
    return buffer.getvalue()


def _gtk_theme():
    """Tema según Gtk.Settings (solo si GTK ya está inicializado con pantalla)."""
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gtk
        settings = Gtk.Settings.get_default()
        if settings is None:
            return None
        return settings.get_property("gtk-icon-theme-name") or None
    except Exception:
        return None


def _settings_theme():
    """Tema desde GSettings sin abortar cuando el esquema no existe.

    `Gio.Settings.new()` con un esquema ausente llama a `g_error()` y aborta el
    proceso (pasa en Ubuntu, que no tiene org.cinnamon.desktop.interface), así
    que el esquema se comprueba antes con SettingsSchemaSource.
    """
    try:
        import gi
        gi.require_version("Gio", "2.0")
        from gi.repository import Gio
    except Exception:
        return None
    try:
        source = Gio.SettingsSchemaSource.get_default()
    except Exception:
        return None
    if source is None:
        return None
    for schema_id in ("org.cinnamon.desktop.interface",
                      "org.gnome.desktop.interface"):
        try:
            schema = source.lookup(schema_id, True)
        except Exception:
            schema = None
        if schema is None:
            continue
        try:
            value = Gio.Settings.new_full(schema, None, None).get_string("icon-theme")
        except Exception:
            continue
        if value:
            return value
    return None


def _gsettings_theme():
    """Consulta el tema con el binario `gsettings` (proceso aparte, sin abortar)."""
    import subprocess
    for schema in ("org.cinnamon.desktop.interface",
                   "org.gnome.desktop.interface"):
        try:
            result = subprocess.run(["gsettings", "get", schema, "icon-theme"],
                                    capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.SubprocessError):
            continue
        value = (result.stdout or "").strip().strip("'\"")
        if result.returncode == 0 and value:
            return value
    return None


def _ini_theme():
    """Tema desde gtk-4.0/settings.ini o gtk-3.0/settings.ini."""
    for relative in ("gtk-4.0/settings.ini", "gtk-3.0/settings.ini"):
        try:
            with open(os.path.join(paths.config_home(), relative),
                      encoding="utf-8") as fh:
                for line in fh:
                    key, _, value = line.partition("=")
                    if key.strip() == "gtk-icon-theme-name":
                        return value.strip().strip("'\"") or None
        except OSError:
            continue
    return None


def active_theme():
    """Tema de iconos activo, sin depender de un escritorio concreto."""
    for getter in (_gtk_theme, _settings_theme, _gsettings_theme, _ini_theme):
        theme = getter()
        if theme:
            return theme
    return None



def icon_bases():
    """Directorios de tema donde instalar.

    El directorio del tema activo dentro de ~/.local/share/icons gana al del
    sistema; `hicolor` queda como respaldo al cambiar de tema. El nombre del
    icono es el del tipo MIME (`model-obj`): GTK consulta primero ese nombre,
    así que un `model-obj.svg` previo (propio o del tema) taparía cualquier
    nombre alternativo.
    """
    bases = []
    theme = active_theme()
    if theme:
        bases.append(os.path.join(paths.data_home(), "icons", theme))
    hicolor = paths.hicolor_dir()
    if theme != "hicolor":
        bases.append(hicolor)
    return bases


def icon_files(icon_name):
    files = [os.path.join(paths.icons_store_dir(), icon_name + ".svg")]
    for base in icon_bases():
        files.append(os.path.join(base, "scalable", "mimetypes",
                                  icon_name + ".svg"))
        for size in SIZES:
            for scale in (1, 2):
                folder = f"{size}x{size}" + ("@2" if scale == 2 else "")
                files.append(os.path.join(base, folder, "mimetypes",
                                          icon_name + ".png"))
    return files


def install(svg_bytes, icon_name, generate_pngs=True):
    paths.ensure_dirs()
    written = []
    store_svg = os.path.join(paths.icons_store_dir(), icon_name + ".svg")
    with open(store_svg, "wb") as fh:
        fh.write(svg_bytes)
    written.append(store_svg)

    for base in icon_bases():
        scalable = os.path.join(base, "scalable", "mimetypes")
        os.makedirs(scalable, exist_ok=True)
        target = os.path.join(scalable, icon_name + ".svg")
        with open(target, "wb") as fh:
            fh.write(svg_bytes)
        written.append(target)
        if generate_pngs:
            for size in SIZES:
                for scale, suffix in ((1, ""), (2, "@2")):
                    folder = os.path.join(base, f"{size}x{size}{suffix}",
                                          "mimetypes")
                    os.makedirs(folder, exist_ok=True)
                    dest = os.path.join(folder, icon_name + ".png")
                    with open(dest, "wb") as fh:
                        fh.write(png_bytes(svg_bytes, size * scale))
                    written.append(dest)
    return written



def remove(icon_name):
    removed = []
    for path in icon_files(icon_name):
        try:
            os.unlink(path)
            removed.append(path)
        except FileNotFoundError:
            pass
    return removed


def pristine_copy(icon_name):
    return os.path.join(paths.icons_store_dir(), icon_name + ".svg")


# --------------------------------------------------------------------------- #
# temas de iconos: precedencia y sobrescritura
# --------------------------------------------------------------------------- #

SYMBOLIC = "-symbolic"


def theme_base_dirs():
    """Directorios que pueden contener temas, por prioridad."""
    candidates = [os.path.join(paths.data_home(), "icons"),
                  os.path.join(os.path.expanduser("~"), ".icons")]
    candidates += [os.path.join(d, "icons") for d in paths.data_dirs()]
    seen, ordered = set(), []
    for candidate in candidates:
        real = os.path.abspath(candidate)
        if real not in seen:
            seen.add(real)
            ordered.append(real)
    return ordered


def theme_dir(theme):
    """Directorio del tema de mayor prioridad, o None."""
    if not theme:
        return None
    for base in theme_base_dirs():
        candidate = os.path.join(base, theme)
        if os.path.isdir(candidate):
            return candidate
    return None


def _section(parser, name):
    for existing in parser.sections():
        if existing.lower() == name.lower():
            return existing
    return None


def _theme_index_path(theme):
    """index.theme del tema, mirando todos los directorios base.

    El directorio de usuario (`~/.local/share/icons/<tema>`) puede existir solo
    con iconos sueltos y sin `index.theme`; el del sistema es el que declara
    los directorios y la herencia.
    """
    if not theme:
        return None
    for base in theme_base_dirs():
        candidate = os.path.join(base, theme, "index.theme")
        if os.path.isfile(candidate):
            return candidate
    return None


def _theme_file(theme, relative, icon_name):
    """Fichero del icono en ese directorio del tema, si existe en algún base."""
    for base in theme_base_dirs():
        for suffix in (".svg", ".png"):
            candidate = os.path.join(base, theme, relative, icon_name + suffix)
            if os.path.isfile(candidate):
                return candidate
    return None


def _read_index(theme):
    """(directorios declarados, herencia) del index.theme del tema."""
    index = _theme_index_path(theme)
    if not index:
        return {}, []
    import configparser
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    try:
        parser.read(index, encoding="utf-8")
    except (OSError, configparser.Error):
        return {}, []
    main = _section(parser, "Icon Theme")
    if main is None:
        return {}, []
    dirs, inherits = {}, []
    raw_dirs = parser.get(main, "Directories", fallback="") or ""
    raw_inherits = parser.get(main, "Inherits", fallback="") or ""
    inherits = [p.strip() for p in raw_inherits.split(",") if p.strip()]
    for relative in (p.strip() for p in raw_dirs.split(",")):
        if not relative:
            continue
        section = _section(parser, relative)
        meta = {"context": "", "type": "", "size": None, "scale": 1}
        if section is not None:
            meta["context"] = parser.get(section, "Context", fallback="") or ""
            meta["type"] = parser.get(section, "Type", fallback="") or ""
            for key, name in (("Size", "size"), ("Scale", "scale")):
                raw = parser.get(section, key, fallback="") or ""
                if raw:
                    try:
                        meta[name] = int(raw)
                    except ValueError:
                        pass
        dirs[relative] = meta
    return dirs, inherits


def theme_chain(theme=None):
    """Tema activo y sus antecesores, en orden, sin repetir."""
    theme = theme or active_theme()
    chain, seen = [], set()
    while theme and theme not in seen:
        seen.add(theme)
        chain.append(theme)
        _, inherits = _read_index(theme)
        theme = next((t for t in inherits if t not in seen), None)
    return chain


def _is_mimetype_dir(relative, meta):
    context = (meta.get("context") or "").lower()
    if context:
        return context in ("mimetypes", "mime")
    return "mime" in relative.lower()


def theme_icon_hits(icon_name, theme=None):
    """Apariciones del nombre en la cadena antes de hicolor.

    Devuelve [(tema, ruta_relativa, fichero, meta), …]. hicolor no cuenta: es
    el respaldo que usa la aplicación, no un competidor.
    """
    hits = []
    for name in theme_chain(theme):
        if name == "hicolor":
            break
        dirs, _ = _read_index(name)
        for relative, meta in dirs.items():
            if not _is_mimetype_dir(relative, meta):
                continue
            candidate = _theme_file(name, relative, icon_name)
            if candidate:
                hits.append((name, relative, candidate, meta))
    return hits


def theme_conflict(icon_name, theme=None):
    """Conflicto de precedencia para este nombre (y su simbólico), o None.

    Hay conflicto cuando un tema *anterior* a hicolor ya incluye ese nombre: lo
    que se instale en hicolor no se verá mientras ese tema esté activo.
    """
    hits = {}
    for name in (icon_name, icon_name + SYMBOLIC):
        found = theme_icon_hits(name, theme)
        if found:
            hits[name] = found
    if not hits:
        return None
    providers = []
    for found in hits.values():
        for hit in found:
            if hit[0] not in providers:
                providers.append(hit[0])
    return {
        "active": theme or active_theme(),
        "icon_name": icon_name,
        "providers": providers,
        "hits": hits,
        "symbolic": (icon_name + SYMBOLIC) in hits,
    }


def _theme_write_plan(icon_name, theme):
    """[(ruta_destino, tipo, tamaño_px)] para sobrescribir en el tema.

    Se siguen los directorios que declara el propio tema: Mint-Y usa
    `mimetypes/48` y `@2x`, no el esquema de hicolor (`48x48/mimetypes`, `@2`).
    """
    base = os.path.join(paths.data_home(), "icons", theme)
    dirs, _ = _read_index(theme)
    mimetype_dirs = {rel: meta for rel, meta in dirs.items()
                     if _is_mimetype_dir(rel, meta)}
    if not mimetype_dirs:
        mimetype_dirs = {"scalable/mimetypes": {"context": "MimeTypes",
                                                "type": "Scalable",
                                                "size": 48, "scale": 1}}
    plan = []
    for relative, meta in sorted(mimetype_dirs.items()):
        scalable = (relative.endswith("scalable")
                    or (meta.get("type") or "").lower() == "scalable")
        folder = os.path.join(base, relative)
        for name in (icon_name, icon_name + SYMBOLIC):
            if scalable:
                plan.append((os.path.join(folder, name + ".svg"), "svg", None))
            else:
                size = meta.get("size") or 48
                scale = meta.get("scale") or 1
                plan.append((os.path.join(folder, name + ".png"), "png",
                             size * scale))
    return plan


def theme_icon_files(icon_name, theme):
    """Ficheros que la aplicación escribiría (o escribió) en ese tema."""
    return [path for path, _kind, _size in _theme_write_plan(icon_name, theme)]


def install_into_theme(svg_bytes, icon_name, theme, generate_pngs=True):
    """Sobrescribe el icono (y el simbólico) en la copia de usuario del tema."""
    written = []
    for path, kind, size in _theme_write_plan(icon_name, theme):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if kind == "svg":
            with open(path, "wb") as fh:
                fh.write(svg_bytes)
        elif generate_pngs:
            with open(path, "wb") as fh:
                fh.write(png_bytes(svg_bytes, size))
        else:
            continue
        written.append(path)
    return written


def remove_from_theme(icon_name, theme):
    removed = []
    for path in theme_icon_files(icon_name, theme):
        try:
            os.unlink(path)
            removed.append(path)
        except FileNotFoundError:
            pass
    return removed
