# Notas de diseño

[English](#design-notes) · **Español**

Documento interno: por qué el programa hace lo que hace. Escrito con asistencia
de IA a partir del desarrollo (ver [`AI-GENERATED.md`](AI-GENERATED.md)).

## Cómo decide qué tocar

El icono de un tipo de archivo es propiedad del **tipo MIME**, no del sufijo.
Por eso, cuando una extensión comparte tipo con otras (`.jpg`/`.jpeg`,
`.step`/`.stp`, `.blend`/`.blender`), la aplicación crea un tipo dedicado solo
para la extensión elegida (`image/x-ext-jpg`, `model/x-ext-step`, …) con
`sub-class-of` del original: así no cambia ninguna otra extensión y la
aplicación predeterminada se hereda.

Si el tipo no existe (`.kicad_pcb`, `.fbx`), se crea desde cero; en ese caso el
doble clic puede dejar de abrir el programa habitual, porque el tipo de archivo
cambia.

Extensiones que solo tienen un glob (`.stl`, `.obj`, `.3mf`, `.mtl`) se tocan
directamente, sin crear nada nuevo.

## La acción de Nemo

`Selection=notnone` — con `m` Nemo exige más de un elemento seleccionado
(`selected_count > 1`) y la entrada desaparecería al hacer clic en un solo
fichero. `Extensions=nodirs;` evita mostrarla sobre carpetas.

La fila «Añadir extensión» solo se muestra cuando la ventana se abre sin
ficheros (menú de aplicaciones o terminal); al venir del menú contextual la
extensión se deduce del fichero y esa fila se oculta, y la extensión queda
fija (sin ×): para cambiarla se vuelve a lanzar la acción. En ese modo la lista
de «Iconos personalizados» se filtra a la selección: si `.stl` también tiene
icono, no aparece al gestionar un `.obj`. La ventana no es redimensionable y su
`Adw.HeaderBar` usa `set_decoration_layout(":close")`, así que solo muestra el
botón de cerrar (sin minimizar ni maximizar).

## Cierre de la ventana

- Lanzada desde el menú contextual (con ficheros): aplicar o restaurar cierra la
  ventana; es una utilidad de usar y tirar.
- Abierta a mano (sin ficheros): se queda abierta con un aviso en el banner,
  para poder seguir con otras extensiones.
- `App.initial_files` se consume una sola vez en `do_activate` y `set_files`
  rehace las extensiones cuando la selección cambia; sin eso, con instancia
  única, la selección del menú contextual se quedaba pegada y la ventana se
  cerraba aunque la abrieras desde el menú de aplicaciones.

## Nombre del icono y precedencia

El icono se instala con el nombre del tipo MIME (`model-obj`), no con uno
propio: al resolver el `GIcon`, GTK consulta primero ese nombre y solo después
el `<generic-icon>`, así que un `model-obj.svg` que ya exista —propio o del
tema— taparía cualquier nombre alternativo. Si ya hay un icono con ese nombre,
se copia a `~/.local/share/filetype-icon/backups/<fecha>/icons/…` y «Restaurar»
no lo reinstala: elimina los iconos instalados y deja que mande el genérico del
sistema (`image-x-generic` y compañía), de modo que pulsar Restaurar siempre
devuelve el aspecto de fábrica, no la personalización anterior.

### Cuando el tema ya incluye ese icono

hicolor es el último eslabón de la cadena: si un tema anterior
(`Mint-Y-Teal → Mint-Y → …`) ya tiene un icono con ese nombre, gana el suyo y
lo instalado no se verá. Antes de instalar se detecta ese conflicto recorriendo
`Inherits=` y los directorios que cada `index.theme` declara, y al elegir el SVG
sale un aviso con dos salidas:

- **Sobrescribir en el tema**: escribe el icono (y su `-symbolic`) en la copia
  de usuario del tema que lo aporta, `~/.local/share/icons/<tema>/…`,
  respetando su estructura real —Mint-Y usa `mimetypes/48` y `@2x`, no
  `48x48/mimetypes`—. Se mantiene además la copia en hicolor, para que al
  cambiar de tema siga habiendo icono.
- **Instalar sin cambiar el tema**: comportamiento de siempre; se avisa de que
  no se verá mientras ese tema esté activo (también en `warnings` del JSON y en
  el subtítulo de la fila del icono).

«Restaurar» borra ambos: lo de hicolor y lo sobrescrito en el tema.

El `index.theme` se busca en **todos** los directorios base, no solo en el de
mayor prioridad: `~/.local/share/icons/<tema>` puede existir con iconos sueltos
y sin `index.theme`, y el del sistema es el que declara directorios y herencia.

## Trampas de GTK que el código evita

- **Un PNG gana al SVG**: si existe `48x48/mimetypes/x.png`, el `scalable/x.svg`
  nuevo no se consulta nunca. Por eso se generan todos los tamaños.
- **SVG en UTF-16**: `lookup_icon` devuelve la ruta igual, pero gdk-pixbuf no lo
  decodifica y GTK cae al icono genérico en silencio. Se normaliza a UTF-8 al
  validar, y se comprueba el dibujo real con librsvg (cobertura de píxeles).
- **`lookup_by_gicon` elige mal** cuando la lista de nombres lleva además el
  genérico del tipo: con `model-stl, image-x-generic, …` GTK puede devolver
  `image-x-generic`. Por eso el paquete de usuario deja `<generic-icon>`
  apuntando al nombre propio, para que no haya competencia.
- **Caché de iconos obsoleta**: un `icon-theme.cache` más antiguo que los
  ficheros nuevos se usa igualmente; hay que refrescarlo o borrarlo.
- **Miniaturas**: si existe una miniatura del fichero, Nemo la muestra en vez del
  icono. La preferencia «borrar miniaturas» limpia las claves
  `md5(file://ruta)` en `~/.cache/thumbnails/{normal,large,fail}`.

## Búsqueda en línea

El botón «Buscar en línea» abre un buscador que consulta `uxwing.com` con la
extensión seleccionada (`.stl` → búsqueda «stl»), lista los iconos encontrados
y descarga el SVG que elijas directamente en la ventana, listo para «Aplicar».
Los SVG se cachean en `~/.cache/filetype-icon/online/`. Los iconos son de
uxwing.com: revisa su licencia antes de redistribuirlos.

## Preferencias

- Reiniciar Nemo automáticamente después de aplicar **o restaurar** (por
  omisión, desactivado). Nemo guarda el nombre del icono de cada fichero al
  cargar la vista: si restauras y no lo reinicias, sigue pidiendo el icono
  borrado y muestra el de «desconocido», que parece un documento genérico.
- Generar PNG 16–256 (recomendado: un PNG existente gana al SVG nuevo).
- Borrar la miniatura en caché de los archivos seleccionados.

---

# Design notes

**English** · [Español](#notas-de-diseño)

Internal document: why the program does what it does. Written with AI assistance
based on the development (see [`AI-GENERATED.md`](AI-GENERATED.md)).

## How it decides what to touch

A file type's icon belongs to the **MIME type**, not to the suffix. That is why,
when an extension shares its type with others (`.jpg`/`.jpeg`, `.step`/`.stp`,
`.blend`/`.blender`), the application creates a dedicated type just for the
chosen extension (`image/x-ext-jpg`, `model/x-ext-step`, …) with
`sub-class-of` the original: no other extension changes and the default
application is inherited.

If the type does not exist (`.kicad_pcb`, `.fbx`), it is created from scratch;
in that case double-click may stop opening the usual program, because the file
type changes.

Extensions with a single glob (`.stl`, `.obj`, `.3mf`, `.mtl`) are touched
directly, without creating anything new.

## The Nemo action

`Selection=notnone` — with `m` Nemo requires more than one selected item
(`selected_count > 1`) and the entry would disappear when clicking a single
file. `Extensions=nodirs;` keeps it from showing on folders.

The “Add extension” row is only shown when the window opens without files
(application menu or terminal); when it comes from the context menu the
extension is deduced from the file and that row is hidden, and the extension is
fixed (no ×): to change it you run the action again. In that mode the “Custom
icons” list is filtered to the selection: if `.stl` also has an icon, it does
not show while handling an `.obj`. The window is not resizable and its
`Adw.HeaderBar` uses `set_decoration_layout(":close")`, so it only shows the
close button (no minimise or maximise).

## Window closing

- Launched from the context menu (with files): applying or restoring closes the
  window; it is a use-and-throw utility.
- Opened by hand (no files): it stays open with a message in the banner, so you
  can carry on with other extensions.
- `App.initial_files` is consumed once in `do_activate` and `set_files` rebuilds
  the extensions when the selection changes; without that, with a single
  instance, the context-menu selection stuck and the window closed even when
  opened from the application menu.

## Icon name and precedence

The icon is installed under the MIME type's name (`model-obj`), not a made-up
one: when resolving the `GIcon`, GTK asks for that name first and only then for
the `<generic-icon>`, so an existing `model-obj.svg` —yours or the theme's—
would hide any alternative name. If an icon with that name already exists, it
is copied to `~/.local/share/filetype-icon/backups/<date>/icons/…` and
“Restore” does not put it back: it removes the installed icons and lets the
system generic icon win (`image-x-generic` and friends), so pressing Restore
always returns to the factory look, not to the previous customisation.

### When the theme already includes that icon

hicolor is the last link of the chain: if an earlier theme
(`Mint-Y-Teal → Mint-Y → …`) already has an icon with that name, its icon wins
and the installed one will not be seen. That conflict is detected before
installing by walking `Inherits=` and the directories each `index.theme`
declares, and when picking the SVG a warning offers two ways out:

- **Overwrite in the theme**: writes the icon (and its `-symbolic`) into the
  user copy of the theme that provides it, `~/.local/share/icons/<theme>/…`,
  honouring its real layout — Mint-Y uses `mimetypes/48` and `@2x`, not
  `48x48/mimetypes` —. The hicolor copy is kept too, so switching theme still
  leaves an icon.
- **Install without changing the theme**: the old behaviour; you are warned that
  it will not be visible while that theme is active (also in the JSON
  `warnings` and in the icon row's subtitle).

“Restore” deletes both: the hicolor one and what was overwritten in the theme.

The `index.theme` is looked up in **all** base directories, not only the
highest-priority one: `~/.local/share/icons/<theme>` may exist with loose icons
and no `index.theme`, and the system one is what declares directories and
inheritance.

## GTK traps the code avoids

- **A PNG beats the SVG**: if `48x48/mimetypes/x.png` exists, the new
  `scalable/x.svg` is never consulted. That is why every size is generated.
- **UTF-16 SVGs**: `lookup_icon` returns the path anyway, but gdk-pixbuf cannot
  decode it and GTK silently falls back to the generic icon. It is normalised
  to UTF-8 when validating, and the actual drawing is checked with librsvg
  (pixel coverage).
- **`lookup_by_gicon` picks wrong** when the name list also carries the type's
  generic icon: with `model-stl, image-x-generic, …` GTK may return
  `image-x-generic`. That is why the user package leaves `<generic-icon>`
  pointing at the icon's own name, so there is no competition.
- **Stale icon cache**: an `icon-theme.cache` older than the new files is still
  used; it must be refreshed or deleted.
- **Thumbnails**: if a thumbnail of the file exists, Nemo paints it instead of
  the icon. The “delete thumbnails” preference clears the `md5(file://path)`
  keys under `~/.cache/thumbnails/{normal,large,fail}`.

## Online search

The “Search online” button opens a search that queries `uxwing.com` with the
selected extension (`.stl` → search “stl”), lists the icons found and downloads
the SVG you pick straight into the window, ready to “Apply”. SVGs are cached in
`~/.cache/filetype-icon/online/`. The icons belong to uxwing.com: check their
licence before redistributing them.

## Preferences

- Restart Nemo automatically after applying **or restoring** (off by default).
  Nemo remembers each file's icon name when it loads a view: if you restore and
  do not restart it, it keeps asking for the deleted icon and shows the
  “unknown” one, which looks like a generic document.
- Generate 16–256 PNGs (recommended: an existing PNG beats the new SVG).
- Delete the cached thumbnail of the selected files.
