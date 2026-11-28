# Registro de cambios

Todas las fechas en formato AAAA-MM-DD. El proyecto sigue versionado
semántico (`MAYOR.MENOR.PARCHE`).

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
