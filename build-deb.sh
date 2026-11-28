#!/bin/sh
# Construye un paquete .deb (Architecture: all) de filetype-icon.
#
# Instala en el sistema (/usr), con las entradas de menú contextual que Debian
# admite a nivel global. Lo que es por usuario (scripts de Nautilus, acciones
# de Thunar) se resuelve con `filetype-icon --install-integrations`.
set -eu

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
APP=filetype-icon
PKG_NAME=filetype-icon
MAINTAINER="Ruben Iglesias <tefnet77@users.noreply.github.com>"
HOMEPAGE="https://github.com/tefnet77/filetype-icon"
BUILD="${BUILD_DIR:-$HERE/build/deb}"
DIST="${DIST_DIR:-$HERE/dist}"
VERSION=$("$HERE"/bin/filetype-icon --version 2>/dev/null || /usr/bin/python3 -c \
    "import sys; sys.path.insert(0, '$HERE'); from filetypeicon import __version__; print(__version__)")
ROOT="$BUILD/${PKG_NAME}_${VERSION}_all"

echo "== $APP $VERSION (all) =="

rm -rf "$ROOT"
mkdir -p "$ROOT/DEBIAN" \
         "$ROOT/usr/bin" \
         "$ROOT/usr/share/$APP" \
         "$ROOT/usr/share/applications" \
         "$ROOT/usr/share/icons/hicolor/scalable/apps" \
         "$ROOT/usr/share/metainfo" \
         "$ROOT/usr/share/nemo/actions" \
         "$ROOT/usr/share/kio/servicemenus" \
         "$ROOT/usr/share/file-manager/actions" \
         "$ROOT/usr/share/nautilus-python/extensions" \
         "$DIST"

# --- contenido -------------------------------------------------------------
cp -r "$HERE/filetypeicon" "$ROOT/usr/share/$APP/"
cp -r "$HERE/locale" "$ROOT/usr/share/$APP/locale"
find "$ROOT" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true

cat > "$ROOT/usr/bin/$APP" <<'LAUNCH'
#!/bin/sh
PYTHONPATH="/usr/share/filetype-icon${PYTHONPATH:+:$PYTHONPATH}" \
    exec /usr/bin/python3 -m filetypeicon "$@"
LAUNCH
chmod +x "$ROOT/usr/bin/$APP"

sed 's|@BIN@|/usr/bin/filetype-icon|g' "$HERE/data/filetype-icon.desktop.in" \
    > "$ROOT/usr/share/applications/$APP.desktop"
sed 's|@BIN@|/usr/bin/filetype-icon|g' "$HERE/data/filetype-icon.nemo_action.in" \
    > "$ROOT/usr/share/nemo/actions/$APP.nemo_action"
cp "$HERE/assets/$APP.svg" "$ROOT/usr/share/icons/hicolor/scalable/apps/$APP.svg"
cp "$HERE/data/org.filetypeicon.FiletypeIcon.metainfo.xml" "$ROOT/usr/share/metainfo/"
cp "$HERE/data/nautilus-extension.py" \
   "$ROOT/usr/share/nautilus-python/extensions/$APP.py"

# Dolphin (KDE) y PCManFM (libfm) aceptan entradas de sistema.
cat > "$ROOT/usr/share/kio/servicemenus/$APP.desktop" <<EOF
[Desktop Entry]
Type=Service
MimeType=all/allfiles;
Actions=CambiarIcono;

[Desktop Action CambiarIcono]
Name=Cambiar icono
Icon=preferences-desktop-icons
Exec=/usr/bin/filetype-icon %F
EOF

cat > "$ROOT/usr/share/file-manager/actions/$APP.desktop" <<EOF
[Desktop Entry]
Type=Action
Name=Cambiar icono
Icon=preferences-desktop-icons
Profiles=files;

[Profile files]
Exec=/usr/bin/filetype-icon %F
EOF

# --- control ---------------------------------------------------------------
SIZE=$(du -sk "$ROOT" | cut -f1)
cat > "$ROOT/DEBIAN/control" <<EOF
Package: $PKG_NAME
Version: $VERSION
Section: utils
Priority: optional
Architecture: all
Maintainer: $MAINTAINER
Installed-Size: $SIZE
Depends: python3 (>= 3.10), python3-gi, gir1.2-glib-2.0, gir1.2-gdkpixbuf-2.0, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.5), librsvg2-common, shared-mime-info
Recommends: nemo | nautilus | dolphin | thunar | pcmanfm, python3-nautilus
Homepage: $HOMEPAGE
Description: Cambia el icono de todos los archivos de una extensión
 Utilidad GTK4/libadwaita que crea el paquete MIME de usuario y coloca el
 icono donde GTK lo encuentra, con entrada en el menú contextual del
 explorador. Incluye búsqueda de iconos en uxwing.com, restauración al icono
 del sistema y validación real del SVG.
 .
 La integración por usuario que no puede hacerse desde el paquete (scripts de
 Nautilus, acciones de Thunar) se instala con:
 filetype-icon --install-integrations
EOF

cat > "$ROOT/DEBIAN/triggers" <<'EOF'
activate-noawait update-desktop-database
activate-noawait gtk-update-icon-cache
EOF

# Permisos de paquete: 644 ficheros, 755 directorios y lanzador.
find "$ROOT" -type d -exec chmod 755 {} +
find "$ROOT" -type f -exec chmod 644 {} +
chmod 755 "$ROOT/usr/bin/$APP"
chmod 644 "$ROOT/usr/share/applications/$APP.desktop"
chmod 755 "$ROOT/DEBIAN"

# --- empaquetar ------------------------------------------------------------
DEB="$DIST/${PKG_NAME}_${VERSION}_all.deb"
rm -f "$DEB"
dpkg-deb --root-owner-group --build "$ROOT" "$DEB" >/dev/null

echo "Paquete: $DEB ($(du -h "$DEB" | cut -f1))"
echo
dpkg-deb -I "$DEB" | sed 's/^/  /'
echo
echo "Instalar:   sudo apt install \"$DEB\""
echo "Desinstalar: sudo apt remove $PKG_NAME"
echo "Antes de desinstalar, cada usuario debería restaurar sus iconos:"
echo "  filetype-icon --list   # y --restore EXT para cada uno"
