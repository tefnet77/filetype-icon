"""Extensión de Nautilus para «Cambiar icono».

Se instala en `/usr/share/nautilus-python/extensions/` con el paquete .deb.
Requiere `python3-nautilus`; si no está, Nautilus simplemente no carga el
fichero.
"""

import subprocess

import gi

try:
    gi.require_version("Nautilus", "4.0")
except ValueError:
    gi.require_version("Nautilus", "3.0")

from gi.repository import GObject, Nautilus  # noqa: E402

BIN = "/usr/bin/filetype-icon"
LABEL = "Cambiar icono"


class FiletypeIconExtension(GObject.GObject, Nautilus.MenuProvider):
    def get_file_items(self, *args):
        files = args[-1] if args else []
        try:
            files = [f for f in files if not f.is_directory()]
        except Exception:
            return []
        if not files:
            return []
        item = Nautilus.MenuItem(name="FiletypeIcon::cambiar_icono",
                                 label=LABEL,
                                 tip="Cambiar el icono de esta extensión")
        item.connect("activate", self._activate, files)
        return [item]

    def _activate(self, _menu, files):
        paths = []
        for item in files:
            try:
                path = item.get_location().get_path()
            except Exception:
                path = None
            if path:
                paths.append(path)
        if paths:
            subprocess.Popen([BIN, *paths], start_new_session=True)
