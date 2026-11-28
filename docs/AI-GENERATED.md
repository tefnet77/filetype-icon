# Aviso de contenido generado por IA

Este repositorio se desarrolló con **asistencia de inteligencia artificial**.

## Quién hizo qué

| Parte | Origen |
|---|---|
| Código (`filetypeicon/`) | Generado por IA (asistencia de IA) a partir de las peticiones de the author, con correcciones sucesivas sobre fallos reales encontrados al probarlo |
| Documentación (`README.md`, `docs/`, `CHANGELOG.md`) | Redactada por IA a partir del código y de las pruebas ejecutadas |
| Empaquetado (`install.sh`, `uninstall.sh`, `build-appimage.sh`, AppImage) | Generado por IA |
| Requisitos, decisiones de diseño y criterios de aceptación | the author |
| Pruebas de aceptación en su equipo | the author, con el agente ejecutando las comprobaciones |

El agente no es una persona: no hay autoría humana línea a línea del código.
Se ha revisado su comportamiento mediante pruebas automatizadas y manuales, no
mediante una auditoría de seguridad independiente.

## Qué se ha verificado

- Las diez suites de `tests/` se ejecutan en el equipo de desarrollo.
- El AppImage se construyó y se ejecutó en ese mismo equipo.
- El comportamiento descrito en el README (iconos, paquete MIME, precedencia de
  temas, restaurar) se comprobó sobre un escritorio real, no solo en pruebas.

## Qué NO se ha verificado

- Otras distribuciones, escritorios y versiones de GTK/libadwaita distintas de
  las indicadas en el README.
- Sesiones X11 (solo se probó Wayland), HiDPI fraccionario y lectores de
  pantalla.
- El servicio `uxwing.com` que usa la búsqueda en línea: puede cambiar o
  desaparecer.
- Auditoría de seguridad del código ni de los paquetes MIME que escribe.

## Consecuencias prácticas

- Usa el programa bajo tu responsabilidad. Modifica archivos de tu carpeta
  personal (`~/.local/share/mime`, `~/.local/share/icons`, `~/.config`).
- Todo cambio es reversible con «Restaurar» o `./uninstall.sh`, y lo pisado se
  guarda en `~/.local/share/filetype-icon/backups/`.
- Si encuentras un fallo, abre un *issue* con la salida de
  `filetype-icon --plan <ext>` y la versión de GTK/libadwaita.

## Sobre las licencias

El código es MIT (ver `LICENSE`). Los iconos que descarga la búsqueda en línea
pertenecen a uxwing.com y conservan su licencia; no se distribuyen con el
programa. El icono de la aplicación (`assets/filetype-icon.svg`) se generó para
este proyecto y va con la misma licencia MIT.
