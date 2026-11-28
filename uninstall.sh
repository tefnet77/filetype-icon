#!/bin/sh
# Desinstala la aplicación y restaura todos los iconos aplicados por ella.
set -eu

BIN_DIR="$HOME/.local/bin"
APP_DIR="$HOME/.local/share/filetype-icon/app"
DATA_DIR="$HOME/.local/share"

if [ -x "$BIN_DIR/filetype-icon" ]; then
    PYTHONPATH="$APP_DIR" /usr/bin/python3 - <<'PY' || true
from filetypeicon import core
for entry in core.installed():
    try:
        core.restore_ext(entry["ext"])
        print(f"restaurado .{entry['ext']}")
    except Exception as exc:
        print(f"no se pudo restaurar .{entry['ext']}: {exc}")
PY
fi

rm -f "$BIN_DIR/filetype-icon"
rm -f "$DATA_DIR/nemo/actions/filetype-icon.nemo_action"
rm -f "$DATA_DIR/applications/filetype-icon.desktop"
rm -rf "$HOME/.local/share/filetype-icon"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$DATA_DIR/applications" >/dev/null 2>&1 || true
fi

echo "Desinstalado. Reinicia Nemo si estaba abierto."
