"""Acceso a la base de datos MIME de shared-mime-info.

Se parsean los paquetes XML de XDG_DATA_DIRS / XDG_DATA_HOME y se aplican las
reglas de matching de shared-mime-info. Así el resultado coincide con el que
verá Nemo pero no depende de cachés por proceso (GIO memoriza la base de datos
y una extensión recién registrada no aparecería hasta reiniciar el cliente).
"""

import fnmatch
import os
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

from . import paths
from .i18n import _

NS = "http://www.freedesktop.org/standards/shared-mime-info"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

GENERIC_TYPES = {
    "application/octet-stream",
    "application/x-unknown",
    "application/x-unknown-content-type",
}

_cache = {"signature": None, "db": None}


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def package_files():
    files = []
    for directory in reversed(paths.data_dirs()):
        pkg_dir = os.path.join(directory.rstrip("/"), "mime", "packages")
        try:
            names = sorted(os.listdir(pkg_dir))
        except OSError:
            continue
        files.extend(os.path.join(pkg_dir, n) for n in names if n.endswith(".xml"))
    try:
        names = sorted(os.listdir(paths.user_packages_dir()))
    except OSError:
        names = []
    files.extend(os.path.join(paths.user_packages_dir(), n)
                 for n in names if n.endswith(".xml"))
    return files


def _signature(files):
    sig = []
    for path in files:
        try:
            st = os.stat(path)
        except OSError:
            continue
        sig.append((path, st.st_mtime_ns, st.st_size))
    return tuple(sig)


def _new_record():
    return {
        "comments": {},
        "aliases": [],
        "globs": [],          # dicts: pattern, weight, case_sensitive
        "subclass": [],
        "generic_icon": None,
        "files": [],
    }


def _parse_file(path, db):
    try:
        tree = ET.parse(path)
    except (ET.ParseError, OSError):
        return
    for node in tree.getroot():
        if _local(node.tag) != "mime-type":
            continue
        mime = node.get("type")
        if not mime:
            continue
        rec = db.setdefault(mime, _new_record())
        if path not in rec["files"]:
            rec["files"].append(path)
        for child in node:
            name = _local(child.tag)
            if name == "comment":
                lang = child.get(XML_LANG) or "C"
                text = (child.text or "").strip()
                if text:
                    rec["comments"][lang] = text
            elif name == "alias":
                alias = child.get("type")
                if alias and alias not in rec["aliases"]:
                    rec["aliases"].append(alias)
            elif name == "glob":
                pattern = child.get("pattern")
                if not pattern:
                    continue
                try:
                    weight = int(child.get("weight", "50"))
                except ValueError:
                    weight = 50
                rec["globs"].append({
                    "pattern": pattern,
                    "weight": weight,
                    "case_sensitive": child.get("case-sensitive") == "true",
                })
            elif name == "sub-class-of":
                parent = child.get("type")
                if parent and parent not in rec["subclass"]:
                    rec["subclass"].append(parent)
            elif name == "generic-icon":
                icon = child.get("name")
                if icon:
                    rec["generic_icon"] = icon


def database():
    files = package_files()
    sig = _signature(files)
    if _cache["signature"] == sig and _cache["db"] is not None:
        return _cache["db"]
    db = {}
    for path in files:
        _parse_file(path, db)
    _cache["signature"] = sig
    _cache["db"] = db
    return db


def invalidate():
    _cache["signature"] = None
    _cache["db"] = None


def type_info(mime):
    return database().get(mime)


def user_package_for(mime):
    """Paquete de usuario que define este tipo, si existe."""
    info = type_info(mime) or {}
    user_dir = os.path.abspath(paths.user_packages_dir())
    for path in info.get("files", []):
        if os.path.abspath(os.path.dirname(path)) == user_dir:
            return path
    return None


def _glob_score(pattern, name, case_sensitive):
    """Devuelve una puntuación comparable o None si no casa."""
    has_wild = any(ch in pattern for ch in "*?[")
    if not has_wild:
        if (pattern == name) if case_sensitive else (pattern.lower() == name.lower()):
            return (2, 0, len(pattern))  # literal: gana a cualquier patrón
        return None
    target = name if case_sensitive else name.lower()
    pat = pattern if case_sensitive else pattern.lower()
    if not fnmatch.fnmatchcase(target, pat):
        return None
    suffix = pattern.startswith("*.") and pattern.count("*") == 1
    return (1 if suffix else 0, 0, len(pattern))


def _gio_guess(name):
    """Tipo según GIO (la misma implementación que usa Nemo)."""
    try:
        import gi
        gi.require_version("Gio", "2.0")
        from gi.repository import Gio
        guessed = Gio.content_type_guess(name, None)[0]
        return guessed or None
    except Exception:
        return None


def guess_type_for_name(name):
    """Tipo MIME que shared-mime-info asignaría a un nombre de fichero.

    GIO es la fuente autoritativa (sus desempates entre globs iguales no están
    documentados); el matcher propio solo se usa si GIO no está disponible.
    """
    guessed = _gio_guess(name)
    if guessed:
        return guessed
    best_type, best_score = None, None
    for mime, rec in database().items():
        for glob in rec["globs"]:
            score = _glob_score(glob["pattern"], name, glob["case_sensitive"])
            if score is None:
                continue
            score = (score[0], glob["weight"], score[2])
            if best_score is None or score > best_score:
                best_type, best_score = mime, score
    return best_type or "application/octet-stream"



def guess_type_for_ext(ext):
    return guess_type_for_name("x." + ext.lstrip("."))


def is_generic(mime):
    return mime in GENERIC_TYPES or mime.startswith("application/x-unknown")


def extensions_of(mime):
    """Extensiones simples (`*.ext`) declaradas por un tipo."""
    info = type_info(mime) or {}
    exts = set()
    for glob in info.get("globs", []):
        pattern = glob["pattern"]
        if pattern.startswith("*.") and pattern.count("*") == 1 and pattern.count(".") == 1:
            exts.add(pattern[2:].lower())
    return exts


def sanitize_ext(ext):
    clean = "".join(ch if (ch.isalnum() or ch in "+_-") else "-" for ch in ext.lower())
    return clean.strip("-")[:40] or "sin-extension"


def icon_name_for_type(mime):
    """El icono se instala con el nombre del tipo MIME (con guiones).

    GTK resuelve el GIcon consultando primero `<mime>` y solo después el
    `<generic-icon>`; un nombre propio (`ftype-obj`) quedaría tapado por un
    `model-obj.svg` preexistente —del usuario o del tema—. Por eso se usa el
    nombre del tipo, con copia de seguridad de lo que se pisa.
    """
    return mime.replace("/", "-")



def dedicated_type(mime, ext):
    top = mime.split("/")[0] if "/" in mime else "application"
    if top in ("inode", "text", "multipart", "message"):
        top = "application"
    return f"{top}/x-ext-{sanitize_ext(ext)}"


@dataclass
class Plan:
    ext: str
    mime: str
    target_mime: str
    icon_name: str
    dedicated: bool = False
    generic: bool = False
    shared_with: list = field(default_factory=list)
    user_package: str | None = None
    sub_class: str | None = None
    warnings: list = field(default_factory=list)

    @property
    def current_icon_names(self):
        info = type_info(self.mime) or {}
        names = [self.mime.replace("/", "-")]
        generic = info.get("generic_icon")
        if generic:
            names.insert(0, generic)
        return names


def plan_for_ext(ext):
    """Decide qué tipo MIME hay que tocar para dar icono a una sola extensión."""
    ext = ext.strip().lstrip(".").lower()
    mime = guess_type_for_ext(ext)
    info = type_info(mime) or {}
    others = sorted(extensions_of(mime) - {ext})
    generic = is_generic(mime)
    dedicated = generic or bool(others) or not info.get("globs")
    target = dedicated_type(mime, ext) if dedicated else mime

    plan = Plan(
        ext=ext,
        mime=mime,
        target_mime=target,
        icon_name=icon_name_for_type(target),
        dedicated=dedicated,
        generic=generic,
        shared_with=others,
    )
    if dedicated and not generic:
        plan.sub_class = mime

    existing = type_info(target)
    plan.user_package = user_package_for(target)

    if generic:
        plan.warnings.append(_(
            "«.{ext}» no tiene un tipo de archivo propio. Se creará el tipo "
            "«{target}» solo para esta extensión.").format(ext=ext, target=target))
    elif others:
        plan.warnings.append(_(
            "El tipo «{mime}» también lo usan: {others}. Para no tocarlas se "
            "creará el tipo «{target}» solo para «.{ext}».").format(
                mime=mime, others=", ".join("." + e for e in others),
                target=target, ext=ext))
    if dedicated and existing is None:
        plan.warnings.append(_(
            "Al cambiar el tipo de archivo, el doble clic puede dejar de abrir "
            "el programa habitual en algunos casos; el programa predeterminado "
            "se hereda del tipo original cuando es posible."))
    return plan
