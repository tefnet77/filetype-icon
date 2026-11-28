# Cambiar icono · filetype-icon

Utilidad de escritorio para Linux que cambia el icono de **todos los archivos
de una extensión** (`*.stl`, `*.obj`, `*.json`…) creando el paquete MIME de
usuario correspondiente y colocando el icono donde GTK lo va a encontrar.

Interfaz GTK4 + libadwaita, acción en el menú contextual de Nemo y línea de
comandos para automatizar.

> **Aviso: proyecto generado con asistencia de IA.** El código, la
> documentación y el empaquetado AppImage se escribieron con ayuda de un agente
> de IA.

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
- [Compilar el AppImage](#compilar-el-appimage)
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
GNOME/Cinnamon. La integración del menú contextual es para Nemo. La ventana y
la línea de comandos funcionan en cualquier escritorio que tenga las
bibliotecas.

| Componente | Mínimo | Notas |
|---|---|---|
| Python | 3.10 | anotaciones `str \| None` |
| GTK | 4.10 | `Gtk.FileDialog` |
| libadwaita | 1.5 | `Adw.AlertDialog`, `Adw.PreferencesDialog`, `Adw.AboutDialog` |
| PyGObject (`python3-gi`) | 3.42 | |
| PyGObject-cairo (`python3-gi-cairo`) | 3.42 | dibujar el SVG con cairo |
| librsvg (`gi.repository.Rsvg`) | 2.40 | rasterizar a PNG |
| pycairo | 1.20 | dibujo a PNG |
| Nemo | 5.x | opcional: solo la acción del menú contextual |

Probado **únicamente** en:

- **Linux Mint 27** (Cinnamon, sesión **Wayland**), kernel 7.3.6
- GTK 4.22.4 · libadwaita 1.9.1 · Python 3.14.4 · PyGObject 3.56.2 · pycairo
- Tema de iconos **Mint-Y-Teal** (herencia `Mint-Y → Adwaita → hicolor`)

**No probado** en: KDE Plasma, XFCE, GNOME puro, otros compositores Wayland,
pantallas HiDPI fraccionarias, ni temas de iconos que no sigan el estándar de
`index.theme`. Nada de esto está garantizado; los parches son bienvenidos.

## Instalación

### AppImage (sin instalar)

1. Descarga `filetype-icon-<versión>-x86_64.AppImage` desde **Releases**.
2. Dale permisos y ejecútalo:

```sh
chmod +x filetype-icon-*.AppImage
./filetype-icon-*.AppImage
```

El AppImage **no incluye** Python ni GTK: usa los del sistema. Necesitas los
paquetes de la tabla anterior. En Debian/Ubuntu/Mint:

```sh
sudo apt install python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-rsvg-2.0
```

Si falta algo, el AppImage lo dice al arrancar en vez de fallar en silencio.
Para integrarlo en el menú y en Nemo, ver [`docs/INSTALL.md`](docs/INSTALL.md).

### Instalación en el usuario (script)

```sh
git clone https://github.com/tefnet77/filetype-icon.git
cd filetype-icon
./install.sh
```

Copia la aplicación a `~/.local/share/filetype-icon/app`, deja el lanzador en
`~/.local/bin/filetype-icon`, la entrada de menú en
`~/.local/share/applications/` y la acción de Nemo en
`~/.local/share/nemo/actions/`. Sin `sudo`.

Desinstalar (restaura antes los iconos aplicados):

```sh
./uninstall.sh
```

Pasos manuales y dependencias por distro: [`docs/INSTALL.md`](docs/INSTALL.md).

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
LANGUAGE=fr ./filetype-icon-*.AppImage
```

Para añadir un idioma: copia `po/en.po` a `po/xx.po`, traduce, y compila con
`msgfmt -o locale/xx/LC_MESSAGES/filetype-icon.mo po/xx.po`. Añade el código a
`LANGUAGES` en `filetypeicon/i18n.py` para que aparezca en la documentación.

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
filetypeicon/cli.py      argumentos y modo sin interfaz
data/                    plantillas .desktop, .nemo_action y metadatos AppStream
assets/                  icono de la aplicación
po/                      traducciones (gettext)
locale/                  catálogos compilados (.mo)
tests/                   pruebas aisladas en XDG_DATA_HOME temporal
docs/                    instalación, diseño y aviso de IA
build-appimage.sh        empaquetado reproducible del AppImage
install.sh, uninstall.sh instalación/desinstalación en el usuario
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

## Compilar el AppImage

```sh
./build-appimage.sh
# -> dist/filetype-icon-<versión>-x86_64.AppImage
```

El script monta un AppDir con el paquete, el lanzador, la entrada de escritorio
y el icono, y usa `appimagetool` (lo descarga si no está). Ver
[`docs/INSTALL.md`](docs/INSTALL.md).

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

GTK4 + libadwaita interface, a Nemo context-menu action and a command line for
automation.

> **Notice: project generated with AI assistance.** The code, the documentation
> and the AppImage packaging were written with the help of an AI agent.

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
- [Building the AppImage](#building-the-appimage)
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
GNOME/Cinnamon world. The context-menu integration is for Nemo. The window and
the command line work on any desktop that has the libraries.

| Component | Minimum | Notes |
|---|---|---|
| Python | 3.10 | `str \| None` annotations |
| GTK | 4.10 | `Gtk.FileDialog` |
| libadwaita | 1.5 | `Adw.AlertDialog`, `Adw.PreferencesDialog`, `Adw.AboutDialog` |
| PyGObject (`python3-gi`) | 3.42 | |
| PyGObject-cairo (`python3-gi-cairo`) | 3.42 | drawing the SVG with cairo |
| librsvg (`gi.repository.Rsvg`) | 2.40 | rasterising to PNG |
| pycairo | 1.20 | PNG drawing |
| Nemo | 5.x | optional: only the context-menu action |

Tested **only** on:

- **Linux Mint 27** (Cinnamon, **Wayland** session), kernel 7.3.6
- GTK 4.22.4 · libadwaita 1.9.1 · Python 3.14.4 · PyGObject 3.56.2 · pycairo
- **Mint-Y-Teal** icon theme (chain `Mint-Y → Adwaita → hicolor`)

**Not tested** on: KDE Plasma, XFCE, plain GNOME, other Wayland compositors,
fractional HiDPI screens, or icon themes that do not follow the `index.theme`
standard. None of this is guaranteed; patches welcome.

## Installation

### AppImage (nothing to install)

1. Download `filetype-icon-<version>-x86_64.AppImage` from **Releases**.
2. Make it executable and run it:

```sh
chmod +x filetype-icon-*.AppImage
./filetype-icon-*.AppImage
```

The AppImage does **not** bundle Python or GTK: it uses the system ones. You
need the packages from the table above. On Debian/Ubuntu/Mint:

```sh
sudo apt install python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-rsvg-2.0
```

If something is missing, the AppImage says so on startup instead of failing
silently. To add it to the menu and to Nemo, see
[`docs/INSTALL.md`](docs/INSTALL.md).

### Per-user install (script)

```sh
git clone https://github.com/tefnet77/filetype-icon.git
cd filetype-icon
./install.sh
```

It copies the application to `~/.local/share/filetype-icon/app`, drops the
launcher in `~/.local/bin/filetype-icon`, the menu entry in
`~/.local/share/applications/` and the Nemo action in
`~/.local/share/nemo/actions/`. No `sudo`.

Uninstall (restores the icons applied first):

```sh
./uninstall.sh
```

Manual steps and per-distro dependencies: [`docs/INSTALL.md`](docs/INSTALL.md).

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
LANGUAGE=fr ./filetype-icon-*.AppImage
```

To add a language: copy `po/en.po` to `po/xx.po`, translate it, and compile
with `msgfmt -o locale/xx/LC_MESSAGES/filetype-icon.mo po/xx.po`. Add the code
to `LANGUAGES` in `filetypeicon/i18n.py`.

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
filetypeicon/cli.py      arguments and headless mode
data/                    .desktop, .nemo_action and AppStream templates
assets/                  application icon
po/                      translations (gettext)
locale/                  compiled catalogues (.mo)
tests/                   isolated tests in a temporary XDG_DATA_HOME
docs/                    installation, design and AI notice
build-appimage.sh        reproducible AppImage packaging
install.sh, uninstall.sh per-user install/uninstall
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

## Building the AppImage

```sh
./build-appimage.sh
# -> dist/filetype-icon-<version>-x86_64.AppImage
```

The script assembles an AppDir with the package, the launcher, the desktop
entry and the icon, and uses `appimagetool` (downloading it if needed). See
[`docs/INSTALL.md`](docs/INSTALL.md).

## Licence

MIT. See [`LICENSE`](LICENSE).

Icons downloaded from uxwing.com keep **their** licence: the online search only
downloads the SVG you pick and it is not distributed with the program.
