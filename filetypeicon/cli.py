"""Punto de entrada: GUI por omisión, CLI para pruebas y scripts."""

import argparse
import json
import shutil
import sys

from . import __version__, core, i18n, integration, mimedb, paths, svgicon
from .i18n import _


def main(argv=None):
    i18n.setup()
    parser = argparse.ArgumentParser(
        prog="filetype-icon",
        description=_("Cambia el icono de todos los archivos de una extensión."))
    parser.add_argument("files", nargs="*",
                        help=_("archivos seleccionados en Nemo"))
    parser.add_argument("--apply-ext", metavar="EXT",
                        help=_("aplica el SVG sin abrir la interfaz"))
    parser.add_argument("--svg", metavar="PATH", help=_("icono SVG a instalar"))
    parser.add_argument("--restore", metavar="EXT",
                        help=_("restaura el icono original"))
    parser.add_argument("--list", action="store_true",
                        help=_("lista las extensiones con icono personalizado"))
    parser.add_argument("--plan", metavar="EXT",
                        help=_("muestra el tipo MIME y el destino sin tocar nada"))
    parser.add_argument("--no-png", action="store_true",
                        help=_("no generar PNG (solo SVG)"))
    parser.add_argument("--no-thumbs", action="store_true",
                        help=_("no borrar miniaturas"))
    parser.add_argument("--theme", choices=("keep", "overwrite"), default="keep",
                        help=_("qué hacer si el tema activo ya tiene ese icono: "
                               "keep = instalar en hicolor (puede no verse), "
                               "overwrite = sobrescribirlo también en el tema"))
    parser.add_argument("--prefs", action="store_true",
                        help=_("abrir las preferencias"))
    parser.add_argument("--install-integrations", action="store_true",
                        help=_("escribe la entrada de menú en los exploradores instalados"))
    parser.add_argument("--uninstall-integrations", action="store_true",
                        help=_("borra las entradas de menú instaladas"))
    parser.add_argument("--file-managers", action="store_true",
                        help=_("lista los exploradores detectados (JSON)"))
    parser.add_argument("--bin", metavar="PATH",
                        help=_("lanzador que usarán las integraciones"))
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)

    if args.plan:
        plan = mimedb.plan_for_ext(args.plan)
        conflict = svgicon.theme_conflict(plan.icon_name)
        print(json.dumps({
            "ext": plan.ext,
            "mime": plan.mime,
            "target_mime": plan.target_mime,
            "icon_name": plan.icon_name,
            "dedicated": plan.dedicated,
            "shared_with": plan.shared_with,
            "user_package": plan.user_package,
            "warnings": plan.warnings,
            "theme_conflict": None if conflict is None else {
                "active": conflict["active"],
                "providers": conflict["providers"],
                "symbolic": conflict["symbolic"],
                "files": [hit[2] for hits in conflict["hits"].values()
                          for hit in hits],
            },
        }, indent=2, ensure_ascii=False))
        return 0

    if args.file_managers:
        print(integration.as_json(integration.detect()))
        return 0

    if args.install_integrations:
        bin_path = args.bin or shutil.which("filetype-icon") or sys.argv[0]
        entries = integration.install(bin_path)
        print(integration.report(entries))
        return 0

    if args.uninstall_integrations:
        for path in integration.uninstall():
            print(path)
        return 0

    if args.list:
        print(json.dumps(core.installed(), indent=2, ensure_ascii=False))
        return 0

    if args.restore:
        try:
            print(json.dumps(core.restore_ext(args.restore), indent=2,
                             ensure_ascii=False))
        except core.ApplyError as exc:
            print(_("Error: {error}").format(error=exc), file=sys.stderr)
            return 1
        return 0

    if args.apply_ext:
        if not args.svg:
            print(_("Falta --svg PATH"), file=sys.stderr)
            return 2
        try:
            result = core.apply_to_ext(
                args.apply_ext, args.svg, files=args.files,
                generate_pngs=not args.no_png,
                clear_thumbs=not args.no_thumbs,
                theme_mode=args.theme)
        except core.ApplyError as exc:
            print(_("Error: {error}").format(error=exc), file=sys.stderr)
            return 1
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    from .ui import App
    app = App(files=args.files, open_prefs=args.prefs, svg=args.svg)
    return app.run([sys.argv[0]])


if __name__ == "__main__":
    sys.exit(main())
