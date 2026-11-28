"""Comprobación (y opcional instalación) de las dependencias del sistema.

Se ejecuta desde `install.sh` antes de copiar nada:

    python3 -m filetypeicon.deps --check       # estado, exit 1 si falta algo
    python3 -m filetypeicon.deps --command     # comando para instalar lo que falta
    python3 -m filetypeicon.deps --install     # lo ejecuta (pide confirmación)

No importa GTK ni el resto de la aplicación a nivel de módulo: así funciona
incluso cuando faltan las dependencias que tiene que detectar.
"""

import os
import shlex
import shutil
import subprocess
import sys

REQUIREMENTS = {
    "gi": "PyGObject (módulo gi)",
    "gtk": "GTK 4.10 o superior",
    "adw": "libadwaita 1.5 o superior",
    "svg": "rasterizador SVG (gdk-pixbuf o librsvg+cairo)",
    "mime": "update-mime-database (shared-mime-info)",
}

#: Paquete de cada requisito según la familia de distro.
PACKAGES = {
    "debian": {"gi": "python3-gi", "gtk": "gir1.2-gtk-4.0",
               "adw": "gir1.2-adw-1", "svg": "librsvg2-common",
               "mime": "shared-mime-info"},
    "fedora": {"gi": "python3-gobject", "gtk": "gtk4", "adw": "libadwaita",
               "svg": "librsvg2", "mime": "shared-mime-info"},
    "arch": {"gi": "python-gobject", "gtk": "gtk4", "adw": "libadwaita",
             "svg": "librsvg", "mime": "shared-mime-info"},
    "suse": {"gi": "python3-gobject", "gtk": "gtk4", "adw": "libadwaita",
             "svg": "librsvg2", "mime": "shared-mime-info"},
}

COMMANDS = {
    "debian": ["apt-get", "install", "-y"],
    "fedora": ["dnf", "install", "-y"],
    "arch": ["pacman", "-S", "--needed", "--noconfirm"],
    "suse": ["zypper", "install", "-y"],
}


def parse_os_release(text):
    """Devuelve (ID, ID_LIKE en minúsculas) de /etc/os-release."""
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values.get("ID", "").lower(), values.get("ID_LIKE", "").lower()


def distro_family(text=None):
    """Familia de paquetes: debian, fedora, arch, suse o None."""
    if text is None:
        try:
            with open("/etc/os-release", encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            text = ""
    distro_id, like = parse_os_release(text)
    haystack = " ".join((distro_id, like))
    if any(name in haystack for name in
           ("debian", "ubuntu", "mint", "pop", "elementary", "kali")):
        return "debian"
    if any(name in haystack for name in
           ("fedora", "rhel", "centos", "rocky", "almalinux")):
        return "fedora"
    if any(name in haystack for name in ("arch", "manjaro", "endeavouros")):
        return "arch"
    if any(name in haystack for name in ("suse", "opensuse", "sles")):
        return "suse"
    return None


def _missing_gi():
    try:
        import gi  # noqa: F401
    except Exception:
        return True
    return False


def _svg_ok():
    """¿Hay alguna forma de rasterizar un SVG: gdk-pixbuf o librsvg+cairo?"""
    svg = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 8 8">'
           b'<rect width="8" height="8" fill="#000"/></svg>')
    try:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
        loader = GdkPixbuf.PixbufLoader()
        loader.set_size(16, 16)
        loader.write(svg)
        loader.close()
        if loader.get_pixbuf() is not None:
            return True
    except Exception:
        pass
    try:
        import cairo
        import gi
        gi.require_version("Rsvg", "2.0")
        from gi.repository import Rsvg
        handle = Rsvg.Handle.new_from_data(svg)
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 16, 16)
        rect = Rsvg.Rectangle()
        rect.x = rect.y = 0.0
        rect.width = rect.height = 16.0
        handle.render_document(cairo.Context(surface), rect)
        return True
    except Exception:
        return False


def check():
    """Lista de ids que faltan, en orden de importancia."""
    missing = []
    if sys.version_info < (3, 10):
        missing.append("python")
    if _missing_gi():
        missing.append("gi")
        return missing  # sin PyGObject no se puede comprobar el resto
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gtk
        if (Gtk.get_major_version(), Gtk.get_minor_version()) < (4, 10):
            missing.append("gtk")
    except Exception:
        missing.append("gtk")
    try:
        import gi
        gi.require_version("Adw", "1")
        from gi.repository import Adw
        if (Adw.MAJOR_VERSION, Adw.MINOR_VERSION) < (1, 5):
            missing.append("adw")
    except Exception:
        missing.append("adw")
    if not _svg_ok():
        missing.append("svg")
    if shutil.which("update-mime-database") is None:
        missing.append("mime")
    return missing


def packages_for(family, missing):
    table = PACKAGES.get(family or "", {})
    return [table[name] for name in missing if name in table]


def command_for(family, packages, sudo=True):
    base = COMMANDS.get(family or "")
    if base is None or not packages:
        return []
    command = list(base) + packages
    if sudo and os.geteuid() != 0:
        command = ["sudo"] + command
    return command


def describe(family, missing):
    """Líneas legibles: qué falta, con qué paquete se arregla."""
    table = PACKAGES.get(family or "", {})
    lines = []
    for name in missing:
        label = REQUIREMENTS.get(name, name)
        package = table.get(name)
        lines.append(f"- {label}" + (f"  →  {package}" if package else ""))
    return lines


def _confirm(prompt):
    try:
        with open("/dev/tty", "r+", encoding="utf-8") as tty:
            tty.write(prompt)
            tty.flush()
            return tty.readline().strip().lower() in ("s", "si", "sí", "y", "yes")
    except OSError:
        return False


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    family = distro_family()
    missing = check()

    if "--check" in argv or not argv:
        if missing:
            print("Faltan dependencias:")
            for line in describe(family, missing):
                print(line)
        else:
            print("Dependencias: OK")
        return 1 if missing else 0

    if "--command" in argv:
        packages = packages_for(family, missing)
        command = command_for(family, packages)
        print(shlex.join(command) if command else "")
        return 0 if command else 1

    if "--install" in argv:
        if not missing:
            print("No falta nada.")
            return 0
        if "python" in missing:
            print("Este instalador no puede actualizar Python; hazlo con tu distro "
                  "(se necesita 3.10 o superior).")
            return 1
        packages = packages_for(family, missing)
        command = command_for(family, packages)
        if not command:
            print("No sé qué paquetes instalar en esta distribución. Faltan:")
            for line in describe(family, missing):
                print(line)
            return 1
        print("Se van a instalar: " + " ".join(packages))
        print("Comando: " + shlex.join(command))
        if "--yes" not in argv and not _confirm("¿Continuar? [s/N] "):
            print("Cancelado.")
            return 1
        try:
            result = subprocess.run(command)
        except OSError as exc:
            print(f"No se pudo ejecutar: {exc}")
            return 1
        if result.returncode != 0:
            print("La instalación de paquetes falló.")
            return result.returncode
        still = check()
        if still:
            print("Siguen faltando: " + ", ".join(still))
            return 1
        print("Dependencias instaladas: OK")
        return 0

    print("Uso: python3 -m filetypeicon.deps [--check|--command|--install [--yes]]")
    return 2


if __name__ == "__main__":
    sys.exit(main())
