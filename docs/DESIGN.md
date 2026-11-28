# Notas de diseño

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

### Cuando el tema ya pinta ese icono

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
- **Miniaturas**: si existe una miniatura del fichero, Nemo la pinta en vez del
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
  borrado y pinta el de «desconocido», que parece un documento genérico.
- Generar PNG 16–256 (recomendado: un PNG existente gana al SVG nuevo).
- Borrar la miniatura en caché de los archivos seleccionados.
