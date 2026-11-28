#!/bin/sh
# Construye un AppImage x86_64 de filetype-icon.
#
# El AppImage no empaqueta Python, GTK ni libadwaita: usa los del sistema y
# comprueba al arrancar que están. Ver docs/INSTALL.md.
set -eu

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
APP=filetype-icon
VERSION=$(sed -n 's/^__version__[[:space:]]*=[[:space:]]*"\(.*\)"/\1/p' \
    "$HERE/filetypeicon/__init__.py" | head -1)
[ -n "$VERSION" ] || { echo "No se pudo leer la versión" >&2; exit 1; }

ARCH=$(uname -m)
BUILD="$HERE/build"
APPDIR="$BUILD/$APP.AppDir"
DIST="$HERE/dist"
PYTHON=/usr/bin/python3

echo "== filetype-icon $VERSION ($ARCH) =="

for mod in gi cairo; do
    "$PYTHON" -c "import $mod" 2>/dev/null || {
        echo "Falta '$mod' en $PYTHON (instala python3-gi y python3-cairo)" >&2
        exit 1
    }
done
"$PYTHON" - <<'PY' || { echo "Faltan GTK4 / libadwaita / librsvg / python3-gi-cairo" >&2; exit 1; }
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Rsvg", "2.0")
gi.require_foreign("cairo")
from gi.repository import Adw, Gtk, Rsvg  # noqa: F401
PY

rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/$APP" \
         "$APPDIR/usr/share/applications" \
         "$APPDIR/usr/share/icons/hicolor/scalable/apps" \
         "$APPDIR/usr/share/metainfo" "$DIST"

# --- contenido -------------------------------------------------------------
cp -r "$HERE/filetypeicon" "$APPDIR/usr/share/$APP/"
cp -r "$HERE/locale" "$APPDIR/usr/share/$APP/locale"
find "$APPDIR" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true

cp "$HERE/assets/$APP.svg" "$APPDIR/usr/share/icons/hicolor/scalable/apps/$APP.svg"
cp "$HERE/assets/$APP.svg" "$APPDIR/$APP.svg"
mkdir -p "$APPDIR/usr/share/icons/hicolor/256x256/apps"
PYTHONPATH="$HERE" "$PYTHON" - "$HERE/assets/$APP.svg" \
    "$APPDIR/.DirIcon" "$APPDIR/usr/share/icons/hicolor/256x256/apps/$APP.png" <<'PY'
import sys
from filetypeicon import svgicon
data = open(sys.argv[1], "rb").read()
png = svgicon.png_bytes(data, 256)
for destino in sys.argv[2:]:
    with open(destino, "wb") as fh:
        fh.write(png)
PY
cp "$HERE/data/org.filetypeicon.FiletypeIcon.metainfo.xml" "$APPDIR/usr/share/metainfo/"

cat > "$APPDIR/usr/bin/$APP" <<'LAUNCH'
#!/bin/sh
HERE=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
PYTHONPATH="$HERE/usr/share/filetype-icon${PYTHONPATH:+:$PYTHONPATH}" \
    exec /usr/bin/python3 -m filetypeicon "$@"
LAUNCH
chmod +x "$APPDIR/usr/bin/$APP"

# Entrada de escritorio: una dentro del AppDir y otra en usr/share/applications
sed "s|@BIN@|$APP|g" "$HERE/data/filetype-icon.desktop.in" > "$APPDIR/$APP.desktop"
cp "$APPDIR/$APP.desktop" "$APPDIR/usr/share/applications/$APP.desktop"

cat > "$APPDIR/AppRun" <<'APPRUN'
#!/bin/sh
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
export APPDIR="$HERE"

if ! /usr/bin/python3 - <<'PY' 2>/dev/null
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Rsvg", "2.0")
gi.require_foreign("cairo")
from gi.repository import Adw, Gtk, Rsvg  # noqa: F401
import cairo  # noqa: F401
PY
then
    MENSAJE="Cambiar icono necesita Python 3 con PyGObject, GTK4, libadwaita, librsvg y soporte cairo para PyGObject.

En Debian/Ubuntu/Mint:
  sudo apt install python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-rsvg-2.0

En Fedora:
  sudo dnf install python3-gobject python3-cairo gtk4 libadwaita librsvg2

En Arch:
  sudo pacman -S python-gobject python-cairo gtk4 libadwaita librsvg"
    echo "$MENSAJE" >&2
    if command -v zenity >/dev/null 2>&1; then
        zenity --error --no-wrap --text="$MENSAJE" 2>/dev/null || true
    fi
    exit 1
fi

exec "$HERE/usr/bin/filetype-icon" "$@"
APPRUN
chmod +x "$APPDIR/AppRun"

# --- appimagetool ----------------------------------------------------------
TOOL="${APPIMAGETOOL:-$BUILD/appimagetool-$ARCH.AppImage}"
if [ ! -x "$TOOL" ]; then
    echo "-- descargando appimagetool"
    curl -fsSL -o "$TOOL" \
        "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-$ARCH.AppImage" \
        || { echo "No se pudo descargar appimagetool" >&2; exit 1; }
    chmod +x "$TOOL"
fi

SALIDA="$DIST/$APP-$VERSION-$ARCH.AppImage"
echo "-- empaquetando $SALIDA"
rm -f "$SALIDA"
ARCH="$ARCH" "$TOOL" --appimage-extract-and-run "$APPDIR" "$SALIDA"

chmod +x "$SALIDA"
echo "-- comprobando"
"$SALIDA" --version

echo "OK: $SALIDA"
