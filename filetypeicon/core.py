"""Lógica de aplicación/restauración: paquete MIME + iconos + refresco."""

import datetime
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

from . import mimedb, paths, svgicon
from .i18n import _

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
NS = mimedb.NS
ET.register_namespace("", NS)


class ApplyError(Exception):
    pass


# --------------------------------------------------------------------------- #
# utilidades
# --------------------------------------------------------------------------- #

def _now():
    return datetime.datetime.now().strftime("%Y%m%d-%H%M%S")


def backup_file(path):
    if not os.path.exists(path):
        return None
    dest_dir = os.path.join(paths.backups_dir(), _now())
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, os.path.basename(path))
    shutil.copy2(path, dest)
    return dest


def _backup_existing_icons(icon_name, extra=()):
    """Copia los iconos que ya ocupen el nombre, para poder recuperarlos a mano."""
    mapping = {}
    stamp = None
    icons_root = os.path.join(paths.data_home(), "icons")
    for path in list(svgicon.icon_files(icon_name)) + list(extra):
        if not os.path.exists(path):
            continue
        stamp = stamp or _now()
        try:
            relative = os.path.relpath(path, icons_root)
        except ValueError:
            relative = os.path.basename(path)
        dest = os.path.join(paths.backups_dir(), stamp, "icons", relative)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(path, dest)
        mapping[path] = dest
    return mapping


def update_mime_database():
    directory = paths.user_mime_dir()
    os.makedirs(directory, exist_ok=True)
    try:
        result = subprocess.run(["update-mime-database", directory],
                                capture_output=True, text=True, timeout=120)
    except FileNotFoundError as exc:
        raise ApplyError(_("No está instalado «update-mime-database».")) from exc
    if result.returncode != 0:
        raise ApplyError(_("update-mime-database falló: {error}").format(
            error=(result.stderr or result.stdout).strip()))
    mimedb.invalidate()


def update_icon_cache(extra_dirs=()):
    """Refresca la caché de cada tema tocado; si no, GTK ignora los iconos.

    Un directorio de usuario como ~/.local/share/icons/hicolor puede no tener
    index.theme y aun así tener un icon-theme.cache antiguo: GTK lo usa y no
    ve los ficheros añadidos después (el icono "no cambia" sin motivo aparente).
    """
    for theme_dir in list(svgicon.icon_bases()) + [d for d in extra_dirs if d]:
        if not os.path.isdir(theme_dir):
            continue
        try:
            result = subprocess.run(["gtk-update-icon-cache", "-f", "-t", theme_dir],
                                    capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            continue
        cache = os.path.join(theme_dir, "icon-theme.cache")
        if result.returncode != 0 and os.path.exists(cache):
            try:
                os.unlink(cache)  # sin herramienta, mejor sin caché que con una obsoleta
            except OSError:
                pass


def clear_thumbnails(file_paths):
    removed = 0
    for path in file_paths:
        try:
            uri = "file://" + os.path.abspath(path)
            digest = hashlib.md5(uri.encode("utf-8", "surrogateescape")).hexdigest()
        except Exception:
            continue
        for size in ("normal", "large", "x-large", "xx-large", "fail"):
            directory = os.path.join(paths.thumbnails_dir(), size)
            try:
                names = os.listdir(directory)
            except OSError:
                continue
            for name in names:
                if name.split(".")[0] == digest:
                    try:
                        os.unlink(os.path.join(directory, name))
                        removed += 1
                    except OSError:
                        pass
    return removed


def _verify_type(ext):
    """Qué tipo ve un proceso nuevo, consultando solo el nombre (sin sniffing)."""
    code = (
        "import sys, gi\n"
        "gi.require_version('Gio', '2.0')\n"
        "from gi.repository import Gio\n"
        "print(Gio.content_type_guess(sys.argv[1], None)[0])\n"
    )
    try:
        result = subprocess.run([sys.executable, "-c", code, f"x.{ext}"],
                                capture_output=True, text=True, timeout=30)
        return result.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


# --------------------------------------------------------------------------- #
# paquete MIME
# --------------------------------------------------------------------------- #

def _comment_element(parent, lang, text):
    attrs = {} if lang in (None, "C") else {XML_LANG: lang}
    node = _sub(parent, "comment", attrs)
    node.text = text
    return node


def _sub(parent, local, attrs=None):
    """Elemento hijo en el namespace de shared-mime-info.

    Crearlo con el tag pelado lo dejaría fuera del namespace (y del XML, si el
    documento usa prefijos) y shared-mime-info lo ignoraría sin avisar.
    """
    return ET.SubElement(parent, f"{{{NS}}}{local}", attrs or {})


def _local_name(elem):
    return elem.tag.rsplit("}", 1)[-1] if isinstance(elem.tag, str) else ""


def _parse_keep_comments(path):
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    return ET.parse(path, parser=parser)


def _copy_namespaced(elem):
    """Reconstruye el árbol con el namespace por defecto (sin prefijos ns0)."""
    if elem.tag is ET.Comment:
        return ET.Comment(elem.text or "")
    if not isinstance(elem.tag, str):
        return None
    new = ET.Element(f"{{{NS}}}{_local_name(elem)}", dict(elem.attrib))
    new.text = elem.text
    new.tail = elem.tail
    for child in elem:
        copied = _copy_namespaced(child)
        if copied is not None:
            new.append(copied)
    return new


def _add_definition(mime_type_node, info, icon_name, ext, dedicated,
                    sub_class=None):
    comments = dict((info or {}).get("comments") or {})
    if dedicated:
        comments = {k: v for k, v in comments.items()}
        comments.setdefault("es", f"Archivo {ext.upper()}")
        comments.setdefault("en", f"{ext.upper()} file")
    elif not comments:
        comments = {"es": f"Archivo {ext.upper()}", "en": f"{ext.upper()} file"}
    ordered = []
    if "C" in comments:
        ordered.append(("C", comments["C"]))
    ordered += sorted((k, v) for k, v in comments.items() if k != "C")
    for lang, text in ordered:
        _comment_element(mime_type_node, lang, text)

    if not dedicated:
        for alias in (info or {}).get("aliases", []):
            _sub(mime_type_node, "alias", {"type": alias})
        for parent in (info or {}).get("subclass", []):
            _sub(mime_type_node, "sub-class-of", {"type": parent})
    elif sub_class:
        _sub(mime_type_node, "sub-class-of", {"type": sub_class})

    if dedicated:
        globs = [{"pattern": f"*.{ext}", "weight": 80, "case_sensitive": False}]
    else:
        globs = list((info or {}).get("globs") or [])
        if not any(g["pattern"].lower() == f"*.{ext}".lower() for g in globs):
            globs.append({"pattern": f"*.{ext}", "weight": 50,
                          "case_sensitive": False})
    for glob in globs:
        attrs = {"pattern": glob["pattern"], "weight": str(glob["weight"])}
        if glob.get("case_sensitive"):
            attrs["case-sensitive"] = "true"
        _sub(mime_type_node, "glob", attrs)

    _sub(mime_type_node, "generic-icon", {"name": icon_name})


def write_package(plan):
    """Crea o actualiza el paquete de usuario del tipo destino."""
    paths.ensure_dirs()
    target = plan.target_mime
    existing = mimedb.user_package_for(target)
    info = mimedb.type_info(target) or {}
    backup = None

    if existing:
        backup = backup_file(existing)
        tree = _parse_keep_comments(existing)
        root = tree.getroot()
        node = None
        for child in root:
            if _local_name(child) == "mime-type" and child.get("type") == target:
                node = child
                break
        if node is None:
            raise ApplyError(_("El paquete {package} no define «{type}».").format(
                package=existing, type=target))
        for child in list(node):
            if _local_name(child) == "generic-icon":
                node.remove(child)
        _sub(node, "generic-icon", {"name": plan.icon_name})
        if not any(child.get("pattern", "").lower() == f"*.{plan.ext}".lower()
                   for child in node
                   if _local_name(child) == "glob"):
            _sub(node, "glob", {"pattern": f"*.{plan.ext}", "weight": "80"})
        tree = ET.ElementTree(_copy_namespaced(root))
        ET.indent(tree, space="  ")
        tree.write(existing, encoding="utf-8", xml_declaration=True)
        created = False
    else:
        root = ET.Element(f"{{{NS}}}mime-info")
        node = _sub(root, "mime-type", {"type": target})
        _add_definition(node, info, plan.icon_name, plan.ext, plan.dedicated,
                        sub_class=plan.sub_class)
        tree = ET.ElementTree(root)
        ET.indent(tree, space="  ")
        filename = target.replace("/", "-") + ".xml"
        existing = os.path.join(paths.user_packages_dir(), filename)
        tree.write(existing, encoding="utf-8", xml_declaration=True)
        created = True

    update_mime_database()
    return {"package": existing, "created": created, "backup": backup}



# --------------------------------------------------------------------------- #
# manifiesto
# --------------------------------------------------------------------------- #

def _load_manifest():
    try:
        with open(paths.manifest_path(), "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict) and isinstance(data.get("entries"), dict):
            return data
    except (OSError, ValueError):
        pass
    return {"version": 1, "entries": {}}


def _save_manifest(manifest):
    paths.ensure_dirs()
    tmp = paths.manifest_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, paths.manifest_path())


def installed():
    entries = []
    for ext, entry in sorted(_load_manifest()["entries"].items()):
        entry = dict(entry)
        entry["present"] = any(os.path.exists(p)
                               for p in svgicon.icon_files(entry["icon_name"]))
        entries.append(entry)
    return entries


# --------------------------------------------------------------------------- #
# aplicar / restaurar
# --------------------------------------------------------------------------- #

def apply_to_ext(ext, svg_path, files=(), generate_pngs=None,
                 clear_thumbs=None, theme_mode="keep"):
    """Instala el icono para una extensión.

    theme_mode:
      keep      — se escribe en hicolor; si el tema activo ya tiene ese nombre,
                  el tema gana y el icono no se verá (queda anotado).
      overwrite — además se sobrescribe el icono del tema (y su simbólico) en
                  la copia de usuario, siguiendo los directorios que declara.
    """
    ext = ext.strip().lstrip(".").lower()
    if not ext or "/" in ext:
        raise ApplyError(_("Extensión no válida: «{ext}».").format(ext=ext))
    plan = mimedb.plan_for_ext(ext)

    try:
        with open(svg_path, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        raise ApplyError(_("No se puede leer {path}: {error}").format(
            path=svg_path, error=exc)) from exc
    try:
        svg = svgicon.validate(raw)
    except svgicon.SvgError as exc:
        raise ApplyError(_("SVG no válido: {error}").format(error=exc)) from exc

    conflict = svgicon.theme_conflict(plan.icon_name)
    overwrite_theme = (str(theme_mode).lower() in ("overwrite", "theme", "both")
                       and conflict is not None)
    theme_name = conflict["providers"][0] if conflict else None

    manifest = _load_manifest()
    previous = manifest["entries"].get(ext)

    if (previous and previous.get("icon_name") == plan.icon_name
            and previous.get("target_mime") == plan.target_mime):
        overwritten = dict(previous.get("overwritten") or {})
    else:
        if previous:
            svgicon.remove(previous["icon_name"])
            previous_theme = (previous.get("theme") or {}).get("name")
            if previous_theme:
                svgicon.remove_from_theme(previous["icon_name"], previous_theme)
        extra = svgicon.theme_icon_files(plan.icon_name, theme_name) if theme_name else ()
        overwritten = _backup_existing_icons(plan.icon_name, extra=extra)

    written = svgicon.install(svg, plan.icon_name, generate_pngs is not False)
    theme_dirs = []
    if overwrite_theme:
        written.extend(svgicon.install_into_theme(
            svg, plan.icon_name, theme_name, generate_pngs is not False))
        theme_dirs.append(os.path.join(paths.data_home(), "icons", theme_name))
    built = write_package(plan)
    update_icon_cache(extra_dirs=theme_dirs)

    backup = built["backup"] or (previous or {}).get("backup")
    if backup and not os.path.exists(backup):
        backup = None

    entry = {
        "ext": ext,
        "mime": plan.mime,
        "target_mime": plan.target_mime,
        "icon_name": plan.icon_name,
        "dedicated": bool(plan.dedicated),
        "shared_with": plan.shared_with,
        "package": built["package"],
        "created_package": bool(built["created"]),
        "backup": backup,
        "overwritten": overwritten,
        "theme": {"conflict": conflict is not None, "name": theme_name,
                  "active": (conflict or {}).get("active") or svgicon.active_theme(),
                  "overwrite": bool(overwrite_theme)},
        "svg": svgicon.pristine_copy(plan.icon_name),
        "pngs": generate_pngs is not False,
        "applied_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    manifest["entries"][ext] = entry
    _save_manifest(manifest)

    thumbs = 0
    if clear_thumbs:
        thumbs = clear_thumbnails(files)

    observed = _verify_type(ext)
    warnings = list(plan.warnings)
    if conflict and not overwrite_theme:
        warnings.append(_(
            "El tema «{theme}» ya incluye un icono para «{icon}» (vía "
            "{providers}); el instalado no se verá mientras ese tema esté "
            "activo.").format(theme=conflict["active"], icon=plan.icon_name,
                              providers=", ".join(conflict["providers"])))
    if observed and observed != plan.target_mime:
        warnings.append(_(
            "El sistema sigue viendo «{type}» para .{ext}; puede hacer falta "
            "reiniciar Nemo o volver a iniciar sesión.").format(
                type=observed, ext=ext))

    return {
        "ok": True,
        "ext": ext,
        "type": plan.mime,
        "target_mime": plan.target_mime,
        "icon_name": plan.icon_name,
        "dedicated": bool(plan.dedicated),
        "package": built["package"],
        "backup": backup,
        "files": written,
        "thumbnails_removed": thumbs,
        "warnings": warnings,
        "observed_type": observed,
        "theme": entry["theme"],
        "visible": (conflict is None) or overwrite_theme,
    }


def apply_many(exts, svg_path, files=(), generate_pngs=None, clear_thumbs=None,
               theme_modes=None):
    results, errors = [], []
    for ext in exts:
        try:
            results.append(apply_to_ext(
                ext, svg_path, files=files,
                generate_pngs=generate_pngs,
                clear_thumbs=clear_thumbs,
                theme_mode=(theme_modes or {}).get(ext, "keep")))
        except ApplyError as exc:
            errors.append({"ext": ext, "error": str(exc)})
    return {"results": results, "errors": errors}


def _strip_generic_icon(package):
    """Deja el paquete sin `<generic-icon>`: manda el icono del sistema."""
    tree = _parse_keep_comments(package)
    removed = 0
    for node in tree.getroot():
        if _local_name(node) != "mime-type":
            continue
        for child in list(node):
            if _local_name(child) == "generic-icon":
                node.remove(child)
                removed += 1
    if removed:
        tree = ET.ElementTree(_copy_namespaced(tree.getroot()))
        ET.indent(tree, space="  ")
        tree.write(package, encoding="utf-8", xml_declaration=True)
    return removed


def restore_ext(ext):
    """Deshace lo que hizo la aplicación y deja el icono genérico del sistema.

    No se devuelve el icono personalizado anterior: se eliminan los ficheros
    instalados, el paquete MIME vuelve a su contenido previo sin `generic-icon`
    (para que resuelva el del sistema) y lo pisado queda solo en backups.
    """
    ext = ext.strip().lstrip(".").lower()
    manifest = _load_manifest()
    entry = manifest["entries"].get(ext)
    if not entry:
        raise ApplyError(_("«.{ext}» no tiene un icono instalado por esta "
                           "aplicación.").format(ext=ext))

    removed = svgicon.remove(entry["icon_name"])
    theme_info = entry.get("theme") or {}
    if theme_info.get("overwrite") and theme_info.get("name"):
        removed += svgicon.remove_from_theme(entry["icon_name"],
                                             theme_info["name"])

    package = entry.get("package")
    package_state = None
    if package:
        if entry.get("created_package"):
            try:
                os.unlink(package)
                package_state = "deleted"
            except FileNotFoundError:
                package_state = "missing"
        elif entry.get("backup") and os.path.exists(entry["backup"]):
            shutil.copy2(entry["backup"], package)
            _strip_generic_icon(package)
            package_state = "reverted"

    update_mime_database()
    theme_dirs = []
    if theme_info.get("overwrite") and theme_info.get("name"):
        theme_dirs.append(os.path.join(paths.data_home(), "icons",
                                       theme_info["name"]))
    update_icon_cache(extra_dirs=theme_dirs)

    manifest["entries"].pop(ext, None)
    _save_manifest(manifest)

    observed = _verify_type(ext)
    return {"ok": True, "ext": ext, "removed": removed,
            "package_state": package_state,
            "kept_backups": sorted((entry.get("overwritten") or {}).values()),
            "observed_type": observed}



# --------------------------------------------------------------------------- #
# reinicio de Nemo
# --------------------------------------------------------------------------- #

def _pids(name):
    try:
        out = subprocess.run(["pgrep", "-x", name], capture_output=True,
                             text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [int(p) for p in out.split() if p.isdigit()]


def _environ_of(pid):
    try:
        with open(f"/proc/{pid}/environ", "rb") as fh:
            raw = fh.read()
    except OSError:
        return None
    env = {}
    for chunk in raw.split(b"\0"):
        if b"=" in chunk:
            key, value = chunk.split(b"=", 1)
            env[key.decode("utf-8", "replace")] = value.decode("utf-8", "replace")
    return env


def session_env():
    """Entorno gráfico real (Wayland/X11) tomado de un proceso de la sesión."""
    for name in ("nemo-desktop", "nemo", "cinnamon", "gnome-shell"):
        for pid in _pids(name):
            env = _environ_of(pid)
            if env and (env.get("WAYLAND_DISPLAY") or env.get("DISPLAY")):
                env.setdefault("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
                return env
    return dict(os.environ)


def restart_nemo(directories=(), timeout=6.0):
    """Cierra Nemo y su escritorio y los vuelve a lanzar con el entorno real."""
    env = session_env()
    had_windows = bool(_pids("nemo"))
    if had_windows:
        try:
            subprocess.run(["nemo", "-q"], capture_output=True, timeout=20)
        except (OSError, subprocess.SubprocessError):
            pass

    desktop_pids = _pids("nemo-desktop")
    for pid in desktop_pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    deadline = time.monotonic() + timeout
    while _pids("nemo-desktop") and time.monotonic() < deadline:
        time.sleep(0.2)
    for pid in _pids("nemo-desktop"):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass

    launched = []
    try:
        subprocess.Popen(["nemo-desktop"], env=env, start_new_session=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        launched.append("nemo-desktop")
    except OSError:
        pass

    for directory in list(dict.fromkeys(d for d in directories if d))[:3]:
        try:
            subprocess.Popen(["nemo", directory], env=env, start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            launched.append(directory)
        except OSError:
            pass
    return {"restarted": bool(launched), "launched": launched,
            "had_windows": had_windows, "env": bool(env.get("DISPLAY") or env.get("WAYLAND_DISPLAY"))}
