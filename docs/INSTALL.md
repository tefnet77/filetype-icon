# Instalación

[English](#installation) · **Español**

Tres formas, de menos a más invasiva. Todas son por usuario: **no hace falta
`sudo`** ni para instalar ni para desinstalar (solo para instalar dependencias
del sistema).

## 1. AppImage

```sh
chmod +x filetype-icon-*.AppImage
./filetype-icon-*.AppImage
```

El AppImage **no empaqueta** Python, GTK ni libadwaita: usa los del sistema. Al
arrancar comprueba las dependencias y, si falta alguna, lo dice.

### Integrarlo en el menú y en Nemo

Con [AppImageLauncher](https://github.com/TheAssassin/AppImageLauncher) basta
con ejecutarlo una vez. A mano:

```sh
mkdir -p ~/.local/bin ~/.local/share/applications ~/.local/share/nemo/actions
cp filetype-icon-*.AppImage ~/.local/bin/filetype-icon.AppImage
chmod +x ~/.local/bin/filetype-icon.AppImage
```

`~/.local/share/applications/filetype-icon.desktop`:

```ini
[Desktop Entry]
Type=Application
Name=Cambiar icono
Comment=Cambiar el icono de todos los archivos de una extensión
Exec=/home/TU_USUARIO/.local/bin/filetype-icon.AppImage %F
Icon=filetype-icon
Terminal=false
Categories=Utility;
```

`~/.local/share/nemo/actions/filetype-icon.nemo_action`:

```ini
[Nemo Action]
Name=Cambiar icono
Comment=Cambiar el icono de todos los archivos con esta extensión
Exec=/home/TU_USUARIO/.local/bin/filetype-icon.AppImage %F
Icon-Name=preferences-desktop-icons
Selection=notnone
Extensions=nodirs;
Quote=double
```

Después: `update-desktop-database ~/.local/share/applications` y reiniciar Nemo
(`nemo -q`, o cerrar sesión).

## 2. Script de instalación

```sh
git clone https://github.com/tefnet77/filetype-icon.git
cd filetype-icon
./install.sh
```

Deja:

```
~/.local/bin/filetype-icon
~/.local/share/filetype-icon/app/filetypeicon/
~/.local/share/applications/filetype-icon.desktop
~/.local/share/nemo/actions/filetype-icon.nemo_action
```

Desinstalar, restaurando antes todos los iconos aplicados:

```sh
./uninstall.sh
```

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

Y copiar las plantillas de `data/` sustituyendo `@BIN@` por la ruta del
lanzador, igual que hace `install.sh`.

## Dependencias

### Debian / Ubuntu / Linux Mint

```sh
sudo apt install python3 python3-gi python3-gi-cairo python3-cairo \
                 gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-rsvg-2.0
```

En Mint 21/Ubuntu 22.04 las versiones de GTK (4.6) y libadwaita (1.1) son
demasiado antiguas: hacen falta **GTK ≥ 4.10** y **libadwaita ≥ 1.5**.

### Fedora

```sh
sudo dnf install python3 python3-gobject python3-cairo gtk4 libadwaita librsvg2
```

### Arch / Manjaro

```sh
sudo pacman -S python python-gobject python-cairo gtk4 libadwaita librsvg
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

Three ways, from least to most invasive. All of them are per-user: **no `sudo`
needed** to install or uninstall (only to install system dependencies).

## 1. AppImage

```sh
chmod +x filetype-icon-*.AppImage
./filetype-icon-*.AppImage
```

The AppImage does **not** bundle Python, GTK or libadwaita: it uses the system
ones. On startup it checks the dependencies and tells you if anything is
missing.

### Adding it to the menu and to Nemo

With [AppImageLauncher](https://github.com/TheAssassin/AppImageLauncher) just
run it once. By hand:

```sh
mkdir -p ~/.local/bin ~/.local/share/applications ~/.local/share/nemo/actions
cp filetype-icon-*.AppImage ~/.local/bin/filetype-icon.AppImage
chmod +x ~/.local/bin/filetype-icon.AppImage
```

`~/.local/share/applications/filetype-icon.desktop`:

```ini
[Desktop Entry]
Type=Application
Name=Change icon
Comment=Change the icon of every file with one extension
Exec=/home/YOUR_USER/.local/bin/filetype-icon.AppImage %F
Icon=filetype-icon
Terminal=false
Categories=Utility;
```

`~/.local/share/nemo/actions/filetype-icon.nemo_action`:

```ini
[Nemo Action]
Name=Change icon
Comment=Change the icon of every file with this extension
Exec=/home/YOUR_USER/.local/bin/filetype-icon.AppImage %F
Icon-Name=preferences-desktop-icons
Selection=notnone
Extensions=nodirs;
Quote=double
```

Then: `update-desktop-database ~/.local/share/applications` and restart Nemo
(`nemo -q`, or log out).

## 2. Install script

```sh
git clone https://github.com/tefnet77/filetype-icon.git
cd filetype-icon
./install.sh
```

It leaves:

```
~/.local/bin/filetype-icon
~/.local/share/filetype-icon/app/filetypeicon/
~/.local/share/filetype-icon/app/locale/
~/.local/share/applications/filetype-icon.desktop
~/.local/share/nemo/actions/filetype-icon.nemo_action
```

Uninstall, restoring every applied icon first:

```sh
./uninstall.sh
```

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

And copy the templates from `data/` replacing `@BIN@` with the launcher path,
just like `install.sh` does.

## Dependencies

### Debian / Ubuntu / Linux Mint

```sh
sudo apt install python3 python3-gi python3-gi-cairo python3-cairo \
                 gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-rsvg-2.0
```

On Mint 21/Ubuntu 22.04 the GTK (4.6) and libadwaita (1.1) versions are too
old: you need **GTK ≥ 4.10** and **libadwaita ≥ 1.5**.

### Fedora

```sh
sudo dnf install python3 python3-gobject python3-cairo gtk4 libadwaita librsvg2
```

### Arch / Manjaro

```sh
sudo pacman -S python python-gobject python-cairo gtk4 libadwaita librsvg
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
