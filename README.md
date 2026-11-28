# Cambiar icono · filetype-icon

Utilidad de escritorio para Linux que cambia el icono de **todos los archivos
de una extensión** (`*.stl`, `*.obj`, `*.json`…) creando el paquete MIME de
usuario correspondiente y colocando el icono donde GTK lo va a encontrar.

Interfaz GTK4 + libadwaita, entrada en el menú contextual de tu explorador de
archivos (Nemo, Nautilus, Dolphin, Thunar, PCManFM) y línea de comandos para
automatizar.

> **Aviso: proyecto generado con asistencia de IA.** El código y la
> documentación se escribieron con ayuda de un agente de IA.
>
> **Estado: experimental.** No hay paquetes ni binarios publicados: se instala
> desde el código (script o `.deb` que generes tú) y no se considera probado
> hasta validarlo en varias distribuciones. Son esperables fallos y cambios.

**Español** · [English](#english)

---

## Índice

- [Qué hace](#qué-hace)
- [Compatibilidad](#compatibilidad)
- [Instalación](#instalación)
- [Uso](#uso)
- [Cómo funciona por dentro](#cómo-funciona-por-dentro)
- [Línea de comandos](#línea-de-comandos)
- [Preferencias](#preferencias)
- [Pruebas](#pruebas)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Licencia](#licencia)

## Qué hace

- Cambia el icono de un tipo de archivo completo, no de un fichero suelto.
- Si el tipo lo comparten varias extensiones (`.jpg`/`.jpeg`, `.step`/`.stp`),
  crea un tipo propio (`application/x-ext-<ext>`) para no tocar las demás.
- Instala el icono con **el nombre que GTK consulta** (`model-stl`), no con uno
  inventado: es la única forma de que gane a los iconos del sistema.
- Genera los PNG 16–256 px (y `@2`) para que no quede tapado por un PNG viejo
  ni se vea borroso.
- Valida el SVG de verdad (UTF-16 → UTF-8 y render real con librsvg): un SVG
  ilegible se ignora en silencio en GTK y acabarías viendo el icono genérico.
- Detecta cuándo **el tema de iconos activo ya incluye ese icono** y avisa antes
  de instalar: puedes sobrescribirlo en el tema (incluida su variante
  `-symbolic`) o instalarlo igualmente sabiendo que no se verá.
- «Restaurar» deshace todo: iconos, paquete MIME y lo sobrescrito en el tema.
- Interfaz y avisos **en el idioma del sistema** (es, en, fr, de, pt, it).

## Compatibilidad

Pensado para escritorios Linux con **GTK 4 y libadwaita**, es decir, el mundo
GNOME/Cinnamon. `install.sh` detecta los exploradores instalados y escribe la
entrada «Cambiar icono» en el formato de cada uno (Nemo, Nautilus, Dolphin,
Thunar, PCManFM); Caja todavía no está soportado. La ventana y la línea de
comandos funcionan en cualquier escritorio que tenga las bibliotecas.

| Componente | Mínimo | Notas |
|---|---|---|
| Python | 3.10 | anotaciones `str \| None` |
| GTK | 4.10 | `Gtk.FileDialog` |
| libadwaita | 1.5 | `Adw.AlertDialog`, `Adw.PreferencesDialog`, `Adw.AboutDialog` |
| PyGObject (`python3-gi`) | 3.42 | |
| librsvg2-common | 2.40 | cargador SVG de gdk-pixbuf (rasterizar a PNG) |
| GdkPixbuf (`gi.repository.GdkPixbuf`) | 2.42 | dibujo y PNG |
| shared-mime-info (`update-mime-database`) | — | aplicar el paquete MIME |
| Explorador | — | opcional: Nemo, Nautilus, Dolphin, Thunar o PCManFM |

Probado **únicamente** en:

- **Linux Mint 27** (Cinnamon, sesión **Wayland**), kernel 7.3.6
- GTK 4.22.4 · libadwaita 1.9.1 · Python 3.14.4 · PyGObject 3.56.2
- Tema de iconos **Mint-Y-Teal** (herencia `Mint-Y → Adwaita → hicolor`)

**No probado** en: KDE Plasma, XFCE, GNOME puro, otros compositores Wayland,
pantallas HiDPI fraccionarias, ni temas de iconos que no sigan el estándar de
`index.theme`. Nada de esto está garantizado; los parches son bienvenidos.

## Instalación

### Instalación en el usuario (script)

```sh
git clone https://github.com/tefnet77/filetype-icon.git
cd filetype-icon
./install.sh
```

Antes de copiar nada, `install.sh` comprueba: Python ≥ 3.10, GTK ≥ 4.10,
libadwaita ≥ 1.5, un rasterizador SVG (cargador de gdk-pixbuf o librsvg+cairo)
y `update-mime-database` (shared-mime-info). Si falta `gtk-update-icon-cache` o
`pgrep`, avisa pero sigue. No instala paquetes: solo verifica.

Si falta algo, el instalador termina diciendo cómo arreglarlo:

```
Faltan dependencias:
- GTK 4.10 o superior  →  gir1.2-gtk-4.0
...
Instálalas con:
    ./install.sh --install-deps
```

`--install-deps` detecta la familia de la distro (Debian/Ubuntu/Mint,
Fedora/RHEL, Arch, openSUSE), muestra el comando exacto con `sudo`, pide
confirmación y lo ejecuta; después vuelve a comprobar. `--yes` evita la
pregunta.

Copia la aplicación a `~/.local/share/filetype-icon/app`, deja el lanzador en
`~/.local/bin/filetype-icon`, la entrada de menú en
`~/.local/share/applications/` y la integración del menú contextual en cada
explorador detectado (Nemo, Nautilus, Dolphin, Thunar, PCManFM). Sin `sudo`.

Desinstalar (restaura antes los iconos aplicados):

```sh
./uninstall.sh
```

Pasos manuales y dependencias por distro: [`docs/INSTALL.md`](docs/INSTALL.md).

### Paquete .deb (Debian, Ubuntu, Mint)

No hay `.deb` publicado: se construye en local.

```sh
./build-deb.sh
sudo apt install ./dist/filetype-icon_<versión>_all.deb
```

Es un paquete `Architecture: all` que instala todo en `/usr` (código,
catálogos, lanzador, entrada de escritorio, icono y metadatos) y declara las
dependencias. Deja la entrada de menú contextual de sistema para **Nemo,
Dolphin y PCManFM**, y la extensión de **Nautilus** (necesita
`python3-nautilus`). Lo que solo puede ser por usuario —script de Nautilus y
acciones de Thunar— se instala con `filetype-icon --install-integrations`.

Antes de `apt remove`, cada usuario debería restaurar sus iconos
(`filetype-icon --list` y `--restore EXT`); el paquete no toca los `$HOME`.

## Uso

### Desde Nemo

Clic derecho sobre uno o varios archivos → **Cambiar icono**. La ventana llega
con la extensión ya puesta; elige el SVG (o búscalo en línea) y pulsa
**Aplicar**. Al venir de una selección, la ventana se cierra al terminar.

### Abierta a mano

Desde el menú de aplicaciones puedes escribir la extensión a mano y aplicar a
varias de golpe. En este caso la ventana **no se cierra** tras aplicar o
restaurar: muestra un aviso y sigue abierta para cambiar otras extensiones.

### Restaurar

La lista «Iconos personalizados» muestra lo que ha tocado la aplicación, con un
botón **Restaurar** por extensión. Deja el tipo como estaba y elimina los iconos
instalados, incluidos los sobrescritos en el tema. Lo pisado queda en
`~/.local/share/filetype-icon/backups/` por si hace falta a mano.

### Para que se vea el cambio

Nemo guarda el icono de cada fichero al cargar la vista, así que después de
aplicar o restaurar es probable que sigas viendo el anterior. Para refrescarlo:

- pulsa **F5** en la ventana de Nemo, o
- reinicia Nemo: `nemo -q` (y vuelve a abrirlo), o cierra sesión.

Si activas la preferencia **Reiniciar Nemo automáticamente**, la aplicación lo
hace sola al terminar. Lo mismo vale para el escritorio: si el icono no cambia
ahí, reinicia `nemo-desktop` o la sesión.

## Cómo funciona por dentro

1. **Tipo MIME.** Se pregunta a GIO qué tipo corresponde a la extensión. Si el
   tipo lo comparten más extensiones se crea un tipo dedicado
   `application/x-ext-<ext>` para no arrastrarlas.
2. **Paquete de usuario.** Se escribe
   `~/.local/share/mime/packages/<tipo>.xml` con los `<glob>`, alias,
   `sub-class-of` y `<generic-icon>` del tipo original, apuntando al icono
   nuevo. Después `update-mime-database`.
3. **Nombre del icono.** `model/stl` → `model-stl`. GTK consulta ese nombre
   antes que el genérico; un nombre propio quedaría tapado por el del tema.
4. **Dónde se instala.** `~/.local/share/icons/hicolor/…` (último eslabón de la
   cadena, sirve con cualquier tema) y el directorio del tema activo.
5. **Precedencia.** Si el tema activo o un antecesor ya tiene ese nombre, gana
   el suyo. Se detecta recorriendo `Inherits=` y los directorios declarados en
   cada `index.theme`, y se ofrece sobrescribirlo en la copia de usuario del
   tema que lo aporta, respetando su estructura real (`mimetypes/48`, `@2x`…),
   incluida la variante `-symbolic`.
6. **Caché.** `gtk-update-icon-cache` sobre cada directorio tocado. Un
   `icon-theme.cache` obsoleto hace que GTK ignore los iconos nuevos.
7. **Clientes.** Nemo guarda el icono de cada fichero al cargar la vista; por eso
   existe la opción de reiniciarlo (`nemo -q` + `nemo-desktop`) al aplicar o
   restaurar.

Detalles finos (PNG que gana al SVG, SVG en UTF-16, `lookup_by_gicon` que elige
el genérico) están explicados en [`docs/DESIGN.md`](docs/DESIGN.md).

## Línea de comandos

```sh
filetype-icon                       # abre la interfaz
filetype-icon --plan stl            # qué haría, sin tocar nada (incluye theme_conflict)
filetype-icon --apply-ext stl --svg icono.svg
filetype-icon --apply-ext json --svg icono.svg --theme overwrite
filetype-icon --list                # extensiones con icono propio (JSON)
filetype-icon --restore stl
filetype-icon --version
```

Opciones: `--no-png` (solo SVG), `--no-thumbs` (no borrar miniaturas),
`--prefs` (abrir preferencias), `--theme keep|overwrite`.

`--plan` y `--apply-ext` escupen JSON con `warnings`, `theme` y `visible`, para
usarlos desde scripts.

## Preferencias

- **Reiniciar Nemo automáticamente** tras aplicar o restaurar (por omisión,
  desactivado).
- **Generar PNG 16–256** (recomendado).
- **Borrar la miniatura en caché** de los archivos seleccionados.

## Idiomas

La interfaz, los avisos y la ayuda de la línea de comandos se traducen según el
idioma del sistema, en este orden: `LANGUAGE`, `LC_ALL`, `LC_MESSAGES`, `LANG`.

| Idioma | Código | Estado |
|---|---|---|
| Español | `es` | original (textos fuente) |
| Inglés | `en` | completo |
| Francés | `fr` | completo |
| Alemán | `de` | completo |
| Portugués | `pt` | completo |
| Italiano | `it` | completo |

Si el idioma pedido no tiene catálogo, la aplicación usa **inglés**. El español
es el idioma original de los textos, así que pedirlo (`es`, `es_ES`…) devuelve
los textos tal cual. Los textos están en
`po/<idioma>.po` (gettext) y los catálogos compilados en
`locale/<idioma>/LC_MESSAGES/filetype-icon.mo`.

Para probar otro idioma sin cambiar la sesión:

```sh
LANGUAGE=en filetype-icon
```

Para añadir un idioma: copia `po/en.po` a `po/xx.po`, traduce, y compila con
`msgfmt -o locale/xx/LC_MESSAGES/filetype-icon.mo po/xx.po`. Añade el código a
`LANGUAGES` en `filetypeicon/i18n.py` para que aparezca en la documentación.

## Ubuntu / GNOME

La app funciona igual en GNOME (probada en la ISO de Ubuntu): el tema se
detecta con `Gtk.Settings`, luego GSettings (comprobando antes que el esquema
exista: `org.cinnamon.desktop.interface` no está en Ubuntu y `Gio.Settings.new`
aborta el proceso si falta) y, como último recurso, `gsettings` o
`gtk-*/settings.ini`.

En Nautilus la entrada se instala como **script** (`~/.local/share/nautilus/
scripts/Cambiar icono`), así que aparece en clic derecho → **Scripts** →
«Cambiar icono». Si está instalado `nautilus-python` (`python3-nautilus`), se
añade además una extensión (`~/.local/share/nautilus-python/extensions/`) que
muestra la entrada en el menú principal, sin el submenú **Scripts**. Ambas
reciben la selección tal cual; las carpetas se ignoran.

## Pruebas

```sh
python3 tests/test_core.py             # lógica MIME, aislada en XDG temporal
python3 tests/test_online.py           # parser de uxwing (sin red)
python3 tests/test_i18n.py             # traducciones y vuelta al español
python3 tests/test_theme_overwrite.py  # conflicto de tema: detectar, sobrescribir, restaurar
python3 tests/test_ui_apply.py         # interfaz real (necesita pantalla)
python3 tests/test_ui_restore.py       # restaurar sin selección no cierra
python3 tests/test_ui_restore_ctx.py   # restaurar con selección sí cierra
python3 tests/test_ui_reactivate.py    # la selección del menú no se queda pegada
python3 tests/test_ui_theme_warning.py # diálogo de aviso y sobrescritura del tema
python3 tests/test_ui_online.py        # diálogo de búsqueda con resultados falsos
python3 tests/test_ui_installed.py     # filtro de la lista instalada
python3 tests/test_integration.py      # integración por explorador (sin escritorio)
python3 tests/test_deb.py              # construye el .deb y valida su contenido
```

Las de interfaz necesitan sesión gráfica y que **no haya otra instancia de la
aplicación abierta**: la app es de instancia única, así que una ventana abierta
hace que las pruebas se queden sin ventana propia y fallen. Todas usan `XDG_*`
temporales: no tocan los iconos ni el escritorio reales.

## Estructura del repositorio

```
filetypeicon/mimedb.py   base MIME (globs, alias, comentarios) y plan
filetypeicon/svgicon.py  validación, PNGs, temas de iconos y sobrescritura
filetypeicon/core.py     paquete MIME, manifiesto, restaurar, reiniciar Nemo
filetypeicon/ui.py       ventana GTK4/libadwaita
filetypeicon/integration.py  entrada de menú por explorador (Nemo, Nautilus…)
filetypeicon/cli.py      argumentos y modo sin interfaz
data/                    plantillas .desktop, .nemo_action y metadatos AppStream
assets/                  icono de la aplicación
po/                      traducciones (gettext)
locale/                  catálogos compilados (.mo)
tests/                   pruebas aisladas en XDG_DATA_HOME temporal
docs/                    instalación, diseño y aviso de IA
install.sh, uninstall.sh instalación/desinstalación en el usuario
build-deb.sh             empaquetado .deb para Debian/Ubuntu/Mint
```

Archivos que crea en el usuario:

```
~/.local/share/mime/packages/<tipo>.xml
~/.local/share/icons/<tema-activo>/{scalable,16x16..256x256}/mimetypes/<tipo>.{svg,png}
~/.local/share/icons/hicolor/{scalable,16x16..256x256}/mimetypes/<tipo>.{svg,png}
~/.local/share/icons/<tema del sistema>/mimetypes/<tamaño>/<tipo>[-symbolic].{svg,png}
                                          (solo al sobrescribir en el tema)
~/.local/share/filetype-icon/manifest.json   (qué se aplicó y copias de seguridad)
~/.config/filetype-icon/config.json          (preferencias)
```

## Licencia

MIT. Ver [`LICENSE`](LICENSE).

Los iconos descargados desde uxwing.com conservan **su** licencia: la búsqueda
en línea solo descarga el SVG que elijas y no se distribuye con el programa.

---

# English

[Español](#cambiar-icono--filetype-icon) · **English**

Desktop utility for Linux that changes the icon of **every file with one
extension** (`*.stl`, `*.obj`, `*.json`…) by writing the matching user MIME
package and placing the icon where GTK will look for it.

GTK4 + libadwaita interface, a context-menu entry in your file manager (Nemo,
Nautilus, Dolphin, Thunar, PCManFM) and a command line for scripting.

> **Notice: project generated with AI assistance.** The code and the
> documentation were written with the help of an AI agent.
>
> **Status: experimental.** No packages or binaries are published: install it
> from source (the script, or a `.deb` you build yourself) and treat it as
> untested until it has been validated on several distributions. Breakage and
> changes are expected.

## Contents

- [What it does](#what-it-does)
- [Compatibility](#compatibility)
- [Installation](#installation)
- [Usage](#usage)
- [How it works](#how-it-works)
- [Command line](#command-line)
- [Preferences](#preferences)
- [Languages](#languages)
- [Tests](#tests)
- [Repository layout](#repository-layout)
- [Licence](#licence)

## What it does

- Changes the icon of a whole file type, not of a single file.
- When several extensions share a type (`.jpg`/`.jpeg`, `.step`/`.stp`), it
  creates a type of its own (`application/x-ext-<ext>`) so the others are left
  alone.
- Installs the icon under **the name GTK asks for** (`model-stl`), not an
  invented one: that is the only way to beat the system icons.
- Generates the 16–256 px PNGs (and `@2`) so the icon is neither hidden behind
  an old PNG nor blurry.
- Really validates the SVG (UTF-16 → UTF-8 and an actual librsvg render): an
  unreadable SVG is skipped silently by GTK and you end up seeing the generic
  icon.
- Detects when **the active icon theme already draws that icon** and warns
  before installing: you may overwrite it in the theme (including its
  `-symbolic` variant) or install anyway knowing it will not show.
- “Restore” undoes everything: icons, MIME package and whatever was overwritten
  in the theme.
- Interface and messages **in the system language** (es, en, fr, de, pt, it).

## Compatibility

Meant for Linux desktops with **GTK 4 and libadwaita**, that is, the
GNOME/Cinnamon world. `install.sh` detects the file managers present and writes
the “Cambiar icono” entry in each one’s format (Nemo, Nautilus, Dolphin,
Thunar, PCManFM); Caja is not supported yet. The window and the command line
work on any desktop that has the libraries.

| Component | Minimum | Notes |
|---|---|---|
| Python | 3.10 | `str \| None` annotations |
| GTK | 4.10 | `Gtk.FileDialog` |
| libadwaita | 1.5 | `Adw.AlertDialog`, `Adw.PreferencesDialog`, `Adw.AboutDialog` |
| PyGObject (`python3-gi`) | 3.42 | |
| librsvg2-common | 2.40 | gdk-pixbuf SVG loader (rasterising to PNG) |
| GdkPixbuf (`gi.repository.GdkPixbuf`) | 2.42 | drawing and PNG |
| shared-mime-info (`update-mime-database`) | — | applying the MIME package |
| Nemo | 5.x | optional: Nemo, Nautilus, Dolphin, Thunar or PCManFM |

Tested **only** on:

- **Linux Mint 27** (Cinnamon, **Wayland** session), kernel 7.3.6
- GTK 4.22.4 · libadwaita 1.9.1 · Python 3.14.4 · PyGObject 3.56.2
- **Mint-Y-Teal** icon theme (chain `Mint-Y → Adwaita → hicolor`)

**Not tested** on: KDE Plasma, XFCE, plain GNOME, other Wayland compositors,
fractional HiDPI screens, or icon themes that do not follow the `index.theme`
standard. None of this is guaranteed; patches welcome.

## Installation

### Per-user install (script)

```sh
git clone https://github.com/tefnet77/filetype-icon.git
cd filetype-icon
./install.sh
```

Before copying anything, `install.sh` checks: Python ≥ 3.10, GTK ≥ 4.10,
libadwaita ≥ 1.5, an SVG rasteriser (gdk-pixbuf loader or librsvg+cairo) and
`update-mime-database` (shared-mime-info). If `gtk-update-icon-cache` or
`pgrep` are missing it warns and carries on. It installs nothing: it only
verifies.

If something is missing it ends by telling you how to fix it:

```
Missing dependencies:
- GTK 4.10 or newer  →  gir1.2-gtk-4.0
...
Install them with:
    ./install.sh --install-deps
```

`--install-deps` detects the distro family (Debian/Ubuntu/Mint, Fedora/RHEL,
Arch, openSUSE), prints the exact `sudo` command, asks for confirmation and
runs it; afterwards it re-checks. `--yes` skips the question.

It copies the application to `~/.local/share/filetype-icon/app`, drops the
launcher in `~/.local/bin/filetype-icon`, the menu entry in
`~/.local/share/applications/` and the context-menu integration for every
detected file manager (Nemo, Nautilus, Dolphin, Thunar, PCManFM). No `sudo`.

Uninstall (restores the icons applied first):

```sh
./uninstall.sh
```

Manual steps and per-distro dependencies: [`docs/INSTALL.md`](docs/INSTALL.md).

### .deb package (Debian, Ubuntu, Mint)

No `.deb` is published: build it locally.

```sh
./build-deb.sh
sudo apt install ./dist/filetype-icon_<version>_all.deb
```

An `Architecture: all` package that installs everything under `/usr` (code,
catalogues, launcher, desktop entry, icon and metadata) and declares the
dependencies. It leaves the system-wide context-menu entry for **Nemo, Dolphin
and PCManFM**, and the **Nautilus** extension (needs `python3-nautilus`). What
can only be per user —the Nautilus script and Thunar actions— is installed with
`filetype-icon --install-integrations`.

Before `apt remove`, each user should restore their icons
(`filetype-icon --list` and `--restore EXT`); the package never touches
`$HOME`.

## Usage

### From Nemo

Right-click one or more files → **Change icon**. The window opens with the
extension already filled in; pick the SVG (or search online) and press
**Apply**. When opened from a selection, the window closes when it is done.

### Opened by hand

From the application menu you can type the extension and apply to several at
once. In this case the window **stays open** after applying or restoring: it
shows a message and lets you keep working on other extensions.

### Restoring

The “Custom icons” list shows what the application has touched, with a
**Restore** button per extension. It leaves the type as it was and removes the
installed icons, including those overwritten in the theme. Whatever was
replaced stays in `~/.local/share/filetype-icon/backups/` for manual recovery.

### Making the change visible

Nemo remembers each file's icon when it loads a view, so after applying or
restoring you will probably still see the old one. To refresh it:

- press **F5** in the Nemo window, or
- restart Nemo: `nemo -q` (then reopen it), or log out and back in.

If you enable the **Restart Nemo automatically** preference, the application
does it for you when it finishes. The same goes for the desktop: if the icon
does not change there, restart `nemo-desktop` or the session.

## How it works

1. **MIME type.** GIO is asked which type matches the extension. If several
   extensions share it, a dedicated type `application/x-ext-<ext>` is created
   so the others are not dragged along.
2. **User package.** `~/.local/share/mime/packages/<type>.xml` is written with
   the original `<glob>`, alias, `sub-class-of` and `<generic-icon>` entries,
   pointing at the new icon. Then `update-mime-database`.
3. **Icon name.** `model/stl` → `model-stl`. GTK looks that name up before the
   generic one; a made-up name would be hidden by the theme's.
4. **Where it goes.** `~/.local/share/icons/hicolor/…` (last link of the chain,
   works with any theme) and the active theme directory.
5. **Precedence.** If the active theme or one of its ancestors already has that
   name, its icon wins. This is detected by walking `Inherits=` and the
   directories declared in each `index.theme`, and you are offered to overwrite
   it in the user copy of the theme that provides it, honouring its real layout
   (`mimetypes/48`, `@2x`…), including the `-symbolic` variant.
6. **Cache.** `gtk-update-icon-cache` on every directory touched. A stale
   `icon-theme.cache` makes GTK ignore new icons.
7. **Clients.** Nemo remembers each file's icon when it loads a view, hence the
   option to restart it (`nemo -q` + `nemo-desktop`) after applying or
   restoring.

Finer details (a PNG beating the SVG, UTF-16 SVGs, `lookup_by_gicon` picking
the generic icon) are explained in [`docs/DESIGN.md`](docs/DESIGN.md).

## Command line

```sh
filetype-icon                       # opens the interface
filetype-icon --plan stl            # what it would do, changes nothing (includes theme_conflict)
filetype-icon --apply-ext stl --svg icon.svg
filetype-icon --apply-ext json --svg icon.svg --theme overwrite
filetype-icon --list                # extensions with a custom icon (JSON)
filetype-icon --restore stl
filetype-icon --version
```

Options: `--no-png` (SVG only), `--no-thumbs` (keep thumbnails),
`--prefs` (open preferences), `--theme keep|overwrite`.

`--plan` and `--apply-ext` print JSON with `warnings`, `theme` and `visible`,
ready to be used from scripts.

## Preferences

- **Restart Nemo automatically** after applying or restoring (off by default).
- **Generate 16–256 PNGs** (recommended).
- **Delete the cached thumbnail** of the selected files.

## Languages

The interface, messages and command-line help are translated from the system
language, in this order: `LANGUAGE`, `LC_ALL`, `LC_MESSAGES`, `LANG`.

| Language | Code | Status |
|---|---|---|
| Spanish | `es` | source (original texts) |
| English | `en` | complete |
| French | `fr` | complete |
| German | `de` | complete |
| Portuguese | `pt` | complete |
| Italian | `it` | complete |

If the requested language has no catalogue, the application uses **English**.
Spanish is the original language of the texts, so asking for it (`es`,
`es_ES`…) returns them unchanged. Texts live in `po/<language>.po` (gettext)
and the compiled catalogues in
`locale/<language>/LC_MESSAGES/filetype-icon.mo`.

To try another language without changing the session:

```sh
LANGUAGE=en filetype-icon
```

To add a language: copy `po/en.po` to `po/xx.po`, translate it, and compile
with `msgfmt -o locale/xx/LC_MESSAGES/filetype-icon.mo po/xx.po`. Add the code
to `LANGUAGES` in `filetypeicon/i18n.py`.

## Ubuntu / GNOME

The app works the same on GNOME (tested on the Ubuntu live ISO): the icon theme
is read from `Gtk.Settings`, then GSettings (checking the schema exists first:
Ubuntu has no `org.cinnamon.desktop.interface` and `Gio.Settings.new` aborts the
process when it is missing), then `gsettings` or `gtk-*/settings.ini`.

In Nautilus the entry is installed as a **script**
(`~/.local/share/nautilus/scripts/Cambiar icono`), so it shows up under
right-click → **Scripts** → “Cambiar icono”. When `nautilus-python`
(`python3-nautilus`) is installed, an extension is added too
(`~/.local/share/nautilus-python/extensions/`) with the entry in the main menu,
without the **Scripts** submenu. Both receive the current selection; folders are
ignored.

## Tests

```sh
python3 tests/test_core.py             # MIME logic, isolated in a temporary XDG
python3 tests/test_online.py           # uxwing parser (no network)
python3 tests/test_i18n.py             # translations and English fallback
python3 tests/test_theme_overwrite.py  # theme conflict: detect, overwrite, restore
python3 tests/test_ui_apply.py         # real interface (needs a display)
python3 tests/test_ui_restore.py       # restoring without a selection keeps the window
python3 tests/test_ui_restore_ctx.py   # restoring with a selection closes it
python3 tests/test_ui_reactivate.py    # the menu selection does not stick
python3 tests/test_ui_theme_warning.py # warning dialog and theme overwrite
python3 tests/test_ui_online.py        # search dialog with fake results
python3 tests/test_ui_installed.py     # installed-list filter
python3 tests/test_integration.py      # per-file-manager integration (no desktop)
python3 tests/test_deb.py              # builds the .deb and checks its contents
```

The UI tests need a graphical session and **no other instance of the
application running**: the app is single-instance, so an open window leaves the
tests without a window of their own and they fail. All of them use temporary
`XDG_*` directories: they never touch your real icons or desktop.

## Repository layout

```
filetypeicon/mimedb.py   MIME database (globs, aliases, comments) and plan
filetypeicon/svgicon.py  validation, PNGs, icon themes and overwriting
filetypeicon/core.py     MIME package, manifest, restore, restart Nemo
filetypeicon/ui.py       GTK4/libadwaita window
filetypeicon/integration.py  per-file-manager menu entry (Nemo, Nautilus…)
filetypeicon/cli.py      arguments and headless mode
data/                    .desktop, .nemo_action and AppStream templates
assets/                  application icon
po/                      translations (gettext)
locale/                  compiled catalogues (.mo)
tests/                   isolated tests in a temporary XDG_DATA_HOME
docs/                    installation, design and AI notice
install.sh, uninstall.sh per-user install/uninstall
build-deb.sh             .deb packaging for Debian/Ubuntu/Mint
```

Files it creates in your home directory:

```
~/.local/share/mime/packages/<type>.xml
~/.local/share/icons/<active-theme>/{scalable,16x16..256x256}/mimetypes/<type>.{svg,png}
~/.local/share/icons/hicolor/{scalable,16x16..256x256}/mimetypes/<type>.{svg,png}
~/.local/share/icons/<system theme>/mimetypes/<size>/<type>[-symbolic].{svg,png}
                                          (only when overwriting in the theme)
~/.local/share/filetype-icon/manifest.json   (what was applied and backups)
~/.config/filetype-icon/config.json          (preferences)
```

## Licence

MIT. See [`LICENSE`](LICENSE).

Icons downloaded from uxwing.com keep **their** licence: the online search only
downloads the SVG you pick and it is not distributed with the program.
