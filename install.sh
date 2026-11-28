#!/bin/sh
# Instalación para el usuario actual (sin sudo).
set -eu

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/filetype-icon/app"
DATA_DIR="$HOME/.local/share"
ACTIONS_DIR="$DATA_DIR/nemo/actions"
APPLICATIONS_DIR="$DATA_DIR/applications"

/usr/bin/python3 - <<'PY'
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Rsvg", "2.0")
from gi.repository import Gtk, Adw, Rsvg  # noqa: F401
print("Dependencias GTK4/libadwaita/librsvg: OK")
PY

mkdir -p "$BIN_DIR" "$APP_DIR" "$ACTIONS_DIR" "$APPLICATIONS_DIR"
rm -rf "$APP_DIR/filetypeicon"
cp -r "$HERE/filetypeicon" "$APP_DIR/filetypeicon"
rm -rf "$APP_DIR/locale"
cp -r "$HERE/locale" "$APP_DIR/locale"
find "$APP_DIR/filetypeicon" -name '__pycache__' -type d -prune -exec rm -rf {} +

LAUNCHER="$BIN_DIR/filetype-icon"
cat > "$LAUNCHER" <<EOF
#!/bin/sh
PYTHONPATH="$APP_DIR\${PYTHONPATH:+:\$PYTHONPATH}" exec /usr/bin/python3 -m filetypeicon "\$@"
EOF
chmod +x "$LAUNCHER"

sed "s|@BIN@|$LAUNCHER|g" "$HERE/data/filetype-icon.nemo_action.in" \
    > "$ACTIONS_DIR/filetype-icon.nemo_action"
sed "s|@BIN@|$LAUNCHER|g" "$HERE/data/filetype-icon.desktop.in" \
    > "$APPLICATIONS_DIR/filetype-icon.desktop"
chmod +x "$APPLICATIONS_DIR/filetype-icon.desktop"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPLICATIONS_DIR" >/dev/null 2>&1 || true
fi

echo "Instalado:"
echo "  lanzador : $LAUNCHER"
echo "  acción   : $ACTIONS_DIR/filetype-icon.nemo_action"
echo "  menú     : $APPLICATIONS_DIR/filetype-icon.desktop"
echo
echo "Si ~/.local/bin no está en el PATH, la acción de Nemo ya usa la ruta absoluta."
echo "Reinicia Nemo para ver la entrada «Cambiar icono»: nemo -q && nemo-desktop &"
