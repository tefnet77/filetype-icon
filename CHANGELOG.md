# Registro de cambios

Todas las fechas en formato AAAA-MM-DD. El proyecto sigue versionado
semántico (`MAYOR.MENOR.PARCHE`).

## 0.6.1 — 2026-11-28

### Cambiado

- README (ES/EN): aviso de **estado experimental** —sin paquetes ni binarios
  publicados— y aclaración de que el `.deb` se construye en local.
- Se retira la release `v0.6.0` y su etiqueta de GitHub hasta haber probado la
  aplicación en varias distribuciones.

## 0.6.0 — 2026-11-28

### Añadido

- **Empaquetado `.deb`** con `build-deb.sh`: paquete `Architecture: all` que
  instala en `/usr` (código, catálogos, lanzador, entrada de escritorio, icono,
  metadatos AppStream) con dependencias declaradas
  (`python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-adw-1 >= 1.5`, `librsvg2-common`,
  `shared-mime-info`). Incluye entradas de sistema para Nemo, Dolphin y
  PCManFM y la extensión de Nautilus en
  `/usr/share/nautilus-python/extensions/`; lo que es por usuario (script de
  Nautilus, acciones de Thunar) sigue instalándose con
  `filetype-icon --install-integrations`.
- `data/nautilus-extension.py`: extensión de Nautilus válida para las APIs 4.0
  y 3.0 del typelib.

## 0.5.0 — 2026-11-28

### Eliminado

- **AppImage**: se retira el empaquetado (`build-appimage.sh`, el workflow de
  GitHub Actions y los binarios de `dist/`). No aportaba frente a `install.sh`
  (no empaquetaba Python ni GTK), exigía `libfuse2` en Ubuntu y añadía
  ~150–180 ms por arranque; el menú contextual dependía de una ruta fija al
  `.AppImage`.
- La documentación del AppImage en el README (ES/EN), `docs/INSTALL.md` y
  `docs/AI-GENERATED.md`, y el soporte de `APPDIR` en `i18n.py`.
- Las plantillas de `.desktop` y `.nemo_action` siguen en `data/`, pero la
  integración del menú contextual la genera ahora `filetype-icon
  --install-integrations` para el explorador detectado.

## 0.4.0 — 2026-11-28

### Añadido

- **`./install.sh --install-deps [--yes]`**: si faltan dependencias, detecta la
  familia de la distro (Debian/Ubuntu/Mint, Fedora/RHEL, Arch, openSUSE),
  muestra el comando exacto con `sudo`, pide confirmación y lo ejecuta; luego
  vuelve a comprobar. Sin el flag, el instalador solo muestra el comando que hay
  que lanzar (`./install.sh --install-deps` y la línea con los paquetes).
- `filetypeicon/deps.py`: comprobación reutilizable (Python, PyGObject, GTK,
  libadwaita, rasterizador SVG y `update-mime-database`) y `tests/test_deps.py`.

### Cambiado

- El rasterizado intenta primero el cargador SVG de gdk-pixbuf y, si no puede
  usarse (por ejemplo cuando su sandbox de glycin no logra lanzarse), cae a
  librsvg sobre cairo cuando `python3-gi-cairo` está disponible. Así funciona
  tanto en un sistema mínimo como en uno con el stack nuevo.

## 0.3.2 — 2026-11-28

### Cambiado

- `install.sh` (y el AppRun del AppImage) comprueban ahora **todas las
  dependencias obligatorias**: Python ≥ 3.10, GTK ≥ 4.10, libadwaita ≥ 1.5,
  cargador SVG de gdk-pixbuf (`librsvg2-common`) y `update-mime-database`
  (`shared-mime-info`). `gtk-update-icon-cache` y `pgrep` solo avisan porque la
  app funciona sin ellos (con menos comodidad).
- Las tablas de dependencias del README y `docs/INSTALL.md` incluyen
  `shared-mime-info` y ya no listan cairo.

## 0.3.1 — 2026-11-28

### Corregido

- **Error «librsvg cannot draw this SVG: could not find foreign type Context»**
  al elegir un SVG en equipos sin `python3-gi-cairo` (por ejemplo la ISO de
  Ubuntu). El rasterizado pasa a usar el cargador SVG de gdk-pixbuf
  (`PixbufLoader.set_size`), que llama a librsvg sin depender del tipo
  «foreign» de cairo. Ya no hacen falta `python3-gi-cairo`, `python3-cairo` ni
  `gir1.2-rsvg-2.0`; en su lugar se necesita `librsvg2-common`.
- `install.sh` y el AppRun del AppImage comprueban el cargador SVG de
  gdk-pixbuf en vez del typelib de Rsvg, y el mensaje de dependencias apunta a
  los paquetes correctos.

## 0.3.0 — 2026-11-28

### Añadido

- **Integración con el explorador detectado**: `install.sh` busca qué
  exploradores hay instalados y escribe la entrada «Cambiar icono» en el
  formato de cada uno: Nemo (`.nemo_action`), Nautilus (script en
  `~/.local/share/nautilus/scripts` y, si existe `nautilus-python`, extensión
  en el menú principal), Dolphin (`kio/servicemenus`), Thunar (`uca.xml`, con
  copia de seguridad) y PCManFM (`file-manager/actions`). Caja se detecta pero
  todavía no tiene integración.
- `filetype-icon --install-integrations [--bin PATH]`,
  `--uninstall-integrations` y `--file-managers` (JSON) para gestionar la
  integración sin ejecutar el instalador.
- Pruebas `tests/test_integration.py` (escritura, idempotencia del `uca.xml` y
  borrado) y detección de exploradores.

### Cambiado

- `install.sh` y `uninstall.sh` delegan las entradas de menú en la nueva
  detección; el `.nemo_action` ya no se genera a mano.

## 0.2.1 — 2026-11-29

### Cambiado

- Si el idioma del sistema no tiene catálogo, la interfaz pasa a **inglés** en
  vez de quedarse en español. El español sigue siendo el idioma original y se
  usa cuando se pide explícitamente (`LANG=es_ES`, `LANGUAGE=es`).
- Documentación bilingüe: `README.md` y `docs/` llevan la versión en inglés
  después de la española.

## 0.2.0 — 2026-11-29

### Añadido

- **Traducciones**: la interfaz, los avisos y la línea de comandos se traducen
  según el idioma del sistema (`LANGUAGE`, `LC_ALL`, `LC_MESSAGES`, `LANG`).
  Catálogos en inglés, francés, alemán, portugués e italiano (gettext, en
  `po/` y `locale/`). Sin catálogo para el idioma pedido se queda el español,
  que es el idioma original.
- La búsqueda en línea muestra de quién son los iconos: título «Buscar iconos
  en uxwing.com», enlace «Buscando en uxwing.com» siempre visible y pie con la
  licencia, ambos clicables.
- `build-appimage.sh` e `install.sh` copian los catálogos de idioma.

### Cambiado

- Mensajes de error y avisos (`core`, `mimedb`, `svgicon`, `online`) pasan por
  gettext: antes eran cadenas fijas en español.
- Contador de resultados con plural real («1 icono encontrado» / «2 iconos…»).

## 0.1.0 — 2026-11-28

Primera versión publicada.

### Añadido

- Ventana GTK4/libadwaita para cambiar el icono de una extensión.
- Acción **Cambiar icono** en el menú contextual de Nemo
  (`Selection=notnone`, sin carpetas).
- Paquete MIME de usuario con `<glob>`, alias, `sub-class-of` y
  `<generic-icon>` del tipo original; tipo dedicado `application/x-ext-<ext>`
  cuando la extensión comparte tipo con otras.
- Instalación del icono con el nombre del tipo MIME (`model-stl`) en hicolor y
  en el tema activo, con PNG de 16 a 256 px y sus variantes `@2`.
- Validación real del SVG (UTF-16 → UTF-8 y render con librsvg).
- Detección de conflicto de precedencia con el tema: aviso al elegir el icono,
  con opción de **sobrescribir en el tema** (incluida la variante `-symbolic`,
  respetando los directorios que declara su `index.theme`) o instalar sin tocar
  el tema avisando de que no se verá.
- «Restaurar» por extensión: elimina iconos, lo sobrescrito en el tema y
  devuelve el paquete MIME a su estado anterior.
- Línea de comandos: `--plan`, `--apply-ext`, `--restore`, `--list`,
  `--theme keep|overwrite`, `--no-png`, `--no-thumbs`, `--prefs`.
- Preferencias: reiniciar Nemo, generar PNG, borrar miniaturas.
- Búsqueda de iconos en línea (uxwing.com) con caché local.
- Empaquetado: `install.sh`, `uninstall.sh`, `build-appimage.sh` y AppImage
  `x86_64`.
- Diez suites de pruebas (lógica, tema, interfaz).

### Corregido durante el desarrollo

- La ventana se cerraba siempre al aplicar o restaurar, también abierta a mano;
  ahora solo al venir del menú contextual.
- Con instancia única, la selección del menú contextual se quedaba pegada y
  hacía que la ventana se cerrara al reabrirla desde el menú de aplicaciones.
- Los iconos del tema activo se escribían con la estructura de hicolor
  (`48x48/mimetypes`), que Mint-Y no declara: ahora se siguen los directorios
  reales del `index.theme` que aporta el icono.
- Un PNG existente tapaba el SVG nuevo; se generan todos los tamaños.
- Un SVG en UTF-16 se encontraba pero no se rasterizaba; se normaliza a UTF-8.
