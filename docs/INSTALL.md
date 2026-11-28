# Instalación

[English](#installation) · **Español**

Tres formas: instalación por usuario (sin `sudo`), paquete `.deb` (en el
sistema, con `sudo`) y manual. La app se comporta igual en las tres; solo
cambia dónde quedan los ficheros.

## 1. Script de instalación

```sh
git clone https://github.com/tefnet77/filetype-icon.git
cd filetype-icon
./install.sh
```

Comprueba antes de copiar nada: Python ≥ 3.10, GTK ≥ 4.10, libadwaita ≥ 1.5,
rasterizador SVG (gdk-pixbuf o librsvg+cairo) y `update-mime-database`. Si
falta algo, muestra qué paquete lo cubre y el comando a lanzar:

```sh
./install.sh --install-deps          # detecta la distro y lo instala con sudo
./install.sh --install-deps --yes    # sin preguntar
```

Deja:

```
~/.local/bin/filetype-icon
~/.local/share/filetype-icon/app/filetypeicon/
~/.local/share/applications/filetype-icon.desktop
~/.local/share/nemo/actions/filetype-icon.nemo_action      (si hay Nemo)
~/.local/share/nautilus/scripts/Cambiar icono              (si hay Nautilus)
```

La integración se escribe para cada explorador detectado (Nemo, Nautilus,
Dolphin, Thunar, PCManFM); `filetype-icon --file-managers` dice cuáles ve.

Desinstalar, restaurando antes todos los iconos aplicados:

```sh
./uninstall.sh
```

## 2. Paquete .deb

```sh
./build-deb.sh
sudo apt install ./dist/filetype-icon_<versión>_all.deb
```

`Architecture: all`, instala en `/usr` y declara las dependencias
(`python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-adw-1 >= 1.5`, `librsvg2-common`,
`shared-mime-info`). Deja entradas de sistema para Nemo, Dolphin y PCManFM, y
la extensión de Nautilus (requiere `python3-nautilus`). El script de Nautilus y
las acciones de Thunar son por usuario: `filetype-icon --install-integrations`.

## 3. Manual

```sh
install -d ~/.local/bin ~/.local/share/filetype-icon/app
cp -r filetypeicon ~/.local/share/filetype-icon/app/
```

Crear `~/.local/bin/filetype-icon`:

```sh
#!/bin/sh
PYTHONPATH="$HOME/.local/share/filetype-icon/app${PYTHONPATH:+:$PYTHONPATH}" \
  exec /usr/bin/python3 -m filetypeicon "$@"
```

Para la entrada de menú, copia `data/filetype-icon.desktop.in` sustituyendo
`@BIN@` por la ruta del lanzador. Para el menú contextual, ejecuta una vez:

```sh
filetype-icon --install-integrations --bin "$HOME/.local/bin/filetype-icon"
```

Escribe la entrada del explorador detectado (`--file-managers` dice cuáles ve).

## Dependencias

### Debian / Ubuntu / Linux Mint

```sh
sudo apt install python3 python3-gi \
                 gir1.2-gtk-4.0 gir1.2-adw-1 librsvg2-common shared-mime-info
```

En Mint 21/Ubuntu 22.04 las versiones de GTK (4.6) y libadwaita (1.1) son
demasiado antiguas: hacen falta **GTK ≥ 4.10** y **libadwaita ≥ 1.5**.

### Fedora

```sh
sudo dnf install python3 python3-gobject gtk4 libadwaita librsvg2 shared-mime-info
```

### Arch / Manjaro

```sh
sudo pacman -S python python-gobject gtk4 libadwaita librsvg shared-mime-info
```

### Comprobar versiones

```sh
python3 - <<'EOF'
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw
print("GTK", Gtk.get_major_version(), Gtk.get_minor_version())
print("Adw", Adw.get_major_version(), Adw.get_minor_version())
EOF
```

## Problemas frecuentes

| Síntoma | Causa / solución |
|---|---|
| `ModuleNotFoundError: No module named 'gi'` | El `python3` que se ejecuta no es el del sistema. El lanzador usa `/usr/bin/python3`; comprueba que tiene `python3-gi` |
| La ventana no abre y no hay mensaje | Lánzalo desde una terminal para ver el error: `filetype-icon` |
| El icono no aparece en Nemo | Reinicia Nemo (`nemo -q`) o activa la preferencia de reinicio automático; puede haber una miniatura en caché |
| El icono se ve con otro tema | Se instaló en hicolor y el tema nuevo ya tenía ese nombre: vuelve a aplicar con «Sobrescribir en el tema» |
| «Restaurar» no cambia el icono | Igual que arriba: Nemo cachea el nombre por fichero; reinícialo |

---

# Installation

**English** · [Español](#instalación)

Three ways: per-user install (no `sudo`), a `.deb` package (system-wide, needs
`sudo`) and manual. The app behaves the same in all three; only the file
locations change.

## 1. Install script

```sh
git clone https://github.com/tefnet77/filetype-icon.git
cd filetype-icon
./install.sh
```

It checks before copying anything: Python ≥ 3.10, GTK ≥ 4.10, libadwaita ≥ 1.5,
an SVG rasteriser (gdk-pixbuf or librsvg+cairo) and `update-mime-database`. If
something is missing it shows the package that covers it and the command to
run:

```sh
./install.sh --install-deps          # detects the distro and installs with sudo
./install.sh --install-deps --yes    # without asking
```

It leaves:

```
~/.local/bin/filetype-icon
~/.local/share/filetype-icon/app/filetypeicon/
~/.local/share/filetype-icon/app/locale/
~/.local/share/applications/filetype-icon.desktop
~/.local/share/nemo/actions/filetype-icon.nemo_action      (if Nemo is present)
~/.local/share/nautilus/scripts/Cambiar icono              (if Nautilus is present)
```

The integration is written for every detected file manager (Nemo, Nautilus,
Dolphin, Thunar, PCManFM); `filetype-icon --file-managers` lists them.

Uninstall, restoring every applied icon first:

```sh
./uninstall.sh
```

## 2. .deb package

```sh
./build-deb.sh
sudo apt install ./dist/filetype-icon_<version>_all.deb
```

`Architecture: all`, installs under `/usr` and declares the dependencies
(`python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-adw-1 >= 1.5`, `librsvg2-common`,
`shared-mime-info`). It ships system-wide entries for Nemo, Dolphin and
PCManFM, plus the Nautilus extension (needs `python3-nautilus`). The Nautilus
script and Thunar actions are per user: `filetype-icon
--install-integrations`.

## 3. Manual

```sh
install -d ~/.local/bin ~/.local/share/filetype-icon/app
cp -r filetypeicon locale ~/.local/share/filetype-icon/app/
```

Create `~/.local/bin/filetype-icon`:

```sh
#!/bin/sh
PYTHONPATH="$HOME/.local/share/filetype-icon/app${PYTHONPATH:+:$PYTHONPATH}" \
  exec /usr/bin/python3 -m filetypeicon "$@"
```

For the menu entry, copy `data/filetype-icon.desktop.in` replacing `@BIN@`
with the launcher path. For the context menu, run once:

```sh
filetype-icon --install-integrations --bin "$HOME/.local/bin/filetype-icon"
```

It writes the entry for the detected file manager (`--file-managers` lists
them).

## Dependencies

### Debian / Ubuntu / Linux Mint

```sh
sudo apt install python3 python3-gi \
                 gir1.2-gtk-4.0 gir1.2-adw-1 librsvg2-common shared-mime-info
```

On Mint 21/Ubuntu 22.04 the GTK (4.6) and libadwaita (1.1) versions are too
old: you need **GTK ≥ 4.10** and **libadwaita ≥ 1.5**.

### Fedora

```sh
sudo dnf install python3 python3-gobject gtk4 libadwaita librsvg2 shared-mime-info
```

### Arch / Manjaro

```sh
sudo pacman -S python python-gobject gtk4 libadwaita librsvg shared-mime-info
```

### Checking versions

```sh
python3 - <<'EOF'
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
gi.require_foreign("cairo")
from gi.repository import Gtk, Adw
print("GTK", Gtk.get_major_version(), Gtk.get_minor_version())
print("Adw", Adw.get_major_version(), Adw.get_minor_version())
EOF
```

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `ModuleNotFoundError: No module named 'gi'` | The `python3` being run is not the system one. The launcher uses `/usr/bin/python3`; check it has `python3-gi` |
| The window does not open and there is no message | Run it from a terminal to see the error: `filetype-icon` |
| The icon does not show in Nemo | Restart Nemo (`nemo -q`) or enable the auto-restart preference; there may be a cached thumbnail |
| The icon changes when you switch theme | It was installed in hicolor and the new theme already had that name: apply again with “Overwrite in the theme” |
| “Restore” does not change the icon | Same as above: Nemo caches the name per file; restart it |
