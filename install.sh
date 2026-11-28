#!/bin/sh
# Instalación para el usuario actual (sin sudo salvo --install-deps).
set -eu

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/filetype-icon/app"
DATA_DIR="$HOME/.local/share"
ACTIONS_DIR="$DATA_DIR/nemo/actions"
APPLICATIONS_DIR="$DATA_DIR/applications"
PYTHON=/usr/bin/python3

INSTALL_DEPS=0
DEPS_YES=0
for arg in "$@"; do
    case "$arg" in
        --install-deps) INSTALL_DEPS=1 ;;
        --yes|-y) DEPS_YES=1 ;;
        -h|--help)
            cat <<'USO'
Uso: ./install.sh [--install-deps [--yes]]

  --install-deps   instala con sudo los paquetes del sistema que falten
  --yes            no pide confirmación (junto con --install-deps)
USO
            exit 0
            ;;
        *)
            echo "Opción no válida: $arg" >&2
            exit 2
            ;;
    esac
done

deps() {
    PYTHONPATH="$HERE" "$PYTHON" -m filetypeicon.deps "$@"
}

if ! deps --check; then
    if [ "$INSTALL_DEPS" -eq 1 ]; then
        if [ "$DEPS_YES" -eq 1 ]; then
            deps --install --yes || exit 1
        else
            deps --install || exit 1
        fi
    else
        echo
        echo "Instálalas con:"
        echo "    ./install.sh --install-deps"
        COMANDO=$(deps --command || true)
        if [ -n "$COMANDO" ]; then
            echo
            echo "o a mano:"
            echo "    $COMANDO"
        fi
        exit 1
    fi
fi
deps --check >/dev/null || exit 1

for tool in gtk-update-icon-cache pgrep; do
    command -v "$tool" >/dev/null 2>&1 || \
        echo "Aviso: no está '$tool'; algunas funciones (caché de iconos, reiniciar el explorador) no estarán disponibles." >&2
done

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

sed "s|@BIN@|$LAUNCHER|g" "$HERE/data/filetype-icon.desktop.in" \
    > "$APPLICATIONS_DIR/filetype-icon.desktop"
chmod +x "$APPLICATIONS_DIR/filetype-icon.desktop"

# Entrada de menú contextual en cada explorador instalado (Nemo, Nautilus,
# Dolphin, Thunar, PCManFM…).
PYTHONPATH="$APP_DIR" "$PYTHON" -m filetypeicon \
    --install-integrations --bin "$LAUNCHER"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPLICATIONS_DIR" >/dev/null 2>&1 || true
fi

echo "Instalado:"
echo "  lanzador : $LAUNCHER"
echo "  menú     : $APPLICATIONS_DIR/filetype-icon.desktop"
echo
echo "Si ~/.local/bin no está en el PATH, las integraciones usan la ruta absoluta."
echo "Reinicia el explorador para ver «Cambiar icono» (p. ej. nemo -q)."
