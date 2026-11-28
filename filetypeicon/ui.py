"""Interfaz gráfica (GTK4 + libadwaita)."""

import os
import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GdkPixbuf", "2.0")
gi.require_version("Graphene", "1.0")
gi.require_version("Pango", "1.0")

from gi.repository import (Adw, Gdk, GdkPixbuf, Gio, GLib, Graphene, Gtk,  # noqa: E402
                           Pango)

from . import __version__, config, core, mimedb, online, paths, svgicon  # noqa: E402
from .i18n import _, ngettext  # noqa: E402

UXWING_URL = online.BASE

CSS = """
.dim { opacity: 0.7; font-size: 0.85em; }
"""


def ext_of_path(path):
    name = os.path.basename(path.rstrip("/"))
    if "." not in name:
        return None
    if name.startswith(".") and name.count(".") == 1:
        return None
    ext = name.rsplit(".", 1)[1].strip().lower()
    return ext or None


def texture_from_svg(svg_bytes, size):
    try:
        png = svgicon.png_bytes(svg_bytes, size)
        loader = GdkPixbuf.PixbufLoader()
        loader.write(png)
        loader.close()
        pixbuf = loader.get_pixbuf()
        if pixbuf is None:
            return None
        return Gdk.Texture.new_for_pixbuf(pixbuf)
    except Exception:
        return None


class Preview(Gtk.DrawingArea):
    """Icono sobre un damero, para que se vea la transparencia."""

    def __init__(self, size=96):
        super().__init__()
        self.set_content_width(size)
        self.set_content_height(size)
        self.texture = None

    def set_texture(self, texture):
        self.texture = texture
        self.queue_draw()

    def do_snapshot(self, snapshot):
        width = self.get_width()
        height = self.get_height()
        step = 8
        for y in range(0, int(height), step):
            for x in range(0, int(width), step):
                shade = 0.10 if ((x // step) + (y // step)) % 2 else 0.18
                rect = Graphene.Rect().init(
                    x, y, min(step, width - x), min(step, height - y))
                color = Gdk.RGBA()
                color.red = color.green = color.blue = 0.75
                color.alpha = shade
                snapshot.append_color(color, rect)
        if self.texture is not None:
            snapshot.append_texture(
                self.texture, Graphene.Rect().init(0, 0, width, height))


class OnlineDialog(Adw.Dialog):
    """Búsqueda de iconos en uxwing.com y descarga del SVG elegido."""

    def __init__(self, term, on_pick):
        super().__init__()
        self.set_title(_("Buscar iconos en uxwing.com"))
        self.set_content_width(760)
        self.set_content_height(600)
        self.on_pick = on_pick
        self._alive = True
        self._term = term or ""

        toolbar = Adw.ToolbarView()
        toolbar.add_top_bar(Adw.HeaderBar())

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        search_box.set_margin_top(6)
        search_box.set_margin_start(12)
        search_box.set_margin_end(12)
        self.entry = Gtk.SearchEntry(
            placeholder_text=_("Buscar en uxwing.com (p. ej. stl)"))
        self.entry.set_hexpand(True)
        self.entry.set_text(self._term)
        self.entry.connect("activate", lambda *_: self.start_search())
        button = Gtk.Button(label=_("Buscar"))
        button.add_css_class("suggested-action")
        button.connect("clicked", lambda *_: self.start_search())
        search_box.append(self.entry)
        search_box.append(button)
        content.append(search_box)

        # Crédito visible de la fuente: de dónde salen los iconos.
        credit = Gtk.LinkButton.new_with_label(UXWING_URL,
                                               _("Buscando en uxwing.com"))
        credit.add_css_class("dim")
        credit.set_halign(Gtk.Align.START)
        credit.set_margin_start(8)
        credit.set_tooltip_text(_("Abrir uxwing.com en el navegador"))
        content.append(credit)

        self.status = Gtk.Label(label=_("Escribe un término y pulsa Buscar."),
                                xalign=0)
        self.status.add_css_class("dim")
        self.status.set_margin_start(12)
        self.status.set_margin_end(12)
        content.append(self.status)

        self.grid = Gtk.Grid(column_spacing=8, row_spacing=8,
                             column_homogeneous=True, row_homogeneous=True)
        self.grid.set_margin_top(6)
        self.grid.set_margin_bottom(6)
        self.grid.set_margin_start(12)
        self.grid.set_margin_end(12)
        self.grid.set_valign(Gtk.Align.START)
        scroller = Gtk.ScrolledWindow()
        scroller.set_child(self.grid)
        scroller.set_vexpand(True)
        content.append(scroller)

        footer = Gtk.LinkButton.new_with_label(
            UXWING_URL, _("Iconos de uxwing.com · revisa su licencia"))
        footer.add_css_class("dim")
        footer.set_halign(Gtk.Align.START)
        footer.set_margin_start(8)
        footer.set_margin_bottom(6)
        content.append(footer)

        toolbar.set_content(content)
        self.set_child(toolbar)

        self._spinner = Gtk.Spinner()
        self._spinner.set_halign(Gtk.Align.CENTER)
        self._spinner.set_margin_top(12)
        self._spinner.set_visible(False)
        content.append(self._spinner)

        if self._term:
            GLib.timeout_add(150, lambda: self.start_search() or False)

    # ------------------------------------------------------------- búsqueda --
    def start_search(self):
        term = self.entry.get_text().strip()
        if not term:
            self.status.set_text(_("Escribe qué buscar."))
            return
        self._clear_results()
        self.status.set_text(_("Buscando «{term}» en uxwing.com…").format(term=term))
        self._spinner.start()
        self._spinner.set_visible(True)
        threading.Thread(target=self._search_worker, args=(term,),
                         daemon=True).start()
        return False

    def _search_worker(self, term):
        def progress(done, total):
            GLib.idle_add(self._set_progress, done, total)
        try:
            items = online.gather(term, limit=24, progress=progress)
        except online.OnlineError as exc:
            GLib.idle_add(self._show_error, str(exc))
            return
        except Exception as exc:  # red rota, DNS, TLS…
            GLib.idle_add(self._show_error,
                          _("Error de red: {error}").format(error=exc))
            return
        GLib.idle_add(self._show_results, items)

    def _set_progress(self, done, total):
        if self._alive:
            self.status.set_text(_("Descargando iconos de uxwing.com… "
                                   "{done}/{total}").format(done=done,
                                                            total=total))
        return False

    def _show_error(self, message):
        self._spinner.stop()
        self._spinner.set_visible(False)
        self.status.set_text(message)
        self.status.set_tooltip_text(message)
        return False

    def _show_results(self, items):
        self._spinner.stop()
        self._spinner.set_visible(False)
        if not items:
            self.status.set_text(_("Sin resultados con icono descargable."))
            return False
        self.status.set_text(ngettext(
            "{count} icono encontrado. Elige uno.",
            "{count} iconos encontrados. Elige uno.", len(items)
        ).format(count=len(items)))
        for index, item in enumerate(items):
            self.grid.attach(self._make_tile(item), index % 6, index // 6, 1, 1)
        return False

    def _make_tile(self, item):
        texture = texture_from_svg(item["data"], 64)
        button = Gtk.Button()
        button.add_css_class("flat")
        button.set_has_tooltip(True)
        button.set_tooltip_text(item["title"])
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        if texture is not None:
            image = Gtk.Image(paintable=texture)
            image.set_pixel_size(64)
        else:
            image = Gtk.Image(icon_name="image-missing-symbolic",
                              pixel_size=32)
        box.append(image)
        label = Gtk.Label(label=self._short_title(item["title"]),
                          wrap=True, max_width_chars=12, justify=Gtk.Justification.CENTER)
        label.add_css_class("dim")
        label.set_lines(2)
        label.set_ellipsize(Pango.EllipsizeMode.END)
        box.append(label)
        button.set_child(box)
        button.connect("clicked", lambda _b, it=item: self._pick(it))
        return button

    @staticmethod
    def _short_title(title):
        text = title.strip()
        for suffix in (" Icon", " icon", " Icono"):
            if text.endswith(suffix):
                text = text[:-len(suffix)]
        return text

    def _pick(self, item):
        try:
            data = svgicon.validate(item["data"])
        except svgicon.SvgError as exc:
            self.status.set_text(_("Ese SVG no vale: {error}").format(error=exc))
            return
        self._alive = False
        self.on_pick(data, item["title"], item["page"])
        self.close()

    def _clear_results(self):
        child = self.grid.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self.grid.remove(child)
            child = nxt


class Window(Adw.ApplicationWindow):
    def __init__(self, app, files=(), svg=None):
        super().__init__(application=app, title=_("Cambiar icono"))
        self.set_default_size(600, -1)
        # Sin botón de maximizar: es una utilidad compacta.
        self.set_resizable(False)
        self.files = []
        self.exts = []            # orden de aparición
        self.svg_path = None
        self.svg_bytes = None
        self.svg_subtitle = _("SVG local, 16–256 px")
        self.theme_choices = {}   # ext -> "keep" | "overwrite"
        self.theme_conflicts = {} # ext -> datos del conflicto con el tema
        self._answered = set()    # extensiones ya preguntadas en esta ventana
        self.rows = {}
        self.installed_rows = []
        self.selection_locked = False
        self.cfg = config.load()

        toolbar = Adw.ToolbarView()
        header = Adw.HeaderBar()
        self.header = header
        # Solo cerrar: sin maximizar (la ventana no es redimensionable) ni
        # minimizar, que en una utilidad de un solo uso no aportan nada.
        header.set_decoration_layout(":close")
        title = Adw.WindowTitle(title=_("Cambiar icono"),
                                subtitle=_("Icono por extensión de archivo"))
        header.set_title_widget(title)

        open_button = Gtk.Button(label=_("Abrir SVG"))
        open_button.add_css_class("flat")
        open_button.connect("clicked", lambda *_: self.choose_svg())
        header.pack_start(open_button)

        menu = Gio.Menu()
        menu.append(_("Preferencias"), "app.preferences")
        menu.append(_("Acerca de"), "app.about")
        menu_button = Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu)
        header.pack_end(menu_button)
        toolbar.add_top_bar(header)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.banner = Adw.Banner()
        self.banner.set_revealed(False)
        self._flash_token = 0
        content.append(self.banner)

        self.page = Adw.PreferencesPage()
        scroller = Gtk.ScrolledWindow()
        self.scroller = scroller
        scroller.set_child(self.page)
        scroller.set_vexpand(True)
        # La ventana toma la altura del contenido (sin barra) y solo aparece el
        # desplazamiento si la pantalla no da para más.
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_propagate_natural_height(True)
        scroller.set_propagate_natural_width(True)
        content.append(scroller)
        toolbar.set_content(content)
        self.set_content(toolbar)

        self._build_selection_group()
        self._build_icon_group()
        self._build_installed_group()

        css = Gtk.CssProvider()
        css.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.set_files(files)
        if svg:
            self.load_svg(svg)

    # ------------------------------------------------------------------ UI --
    def _build_selection_group(self):
        self.selection_group = Adw.PreferencesGroup(
            title=_("Ficheros seleccionados"),
            description=_("Se cambiará el icono de todos los archivos con la misma extensión."))
        self.page.add(self.selection_group)

        self.ext_entry = Gtk.Entry(placeholder_text=_("extensión (sin punto)"))
        self.ext_entry.set_width_chars(12)
        add_button = Gtk.Button(icon_name="list-add-symbolic")
        add_button.add_css_class("flat")
        add_button.set_tooltip_text(_("Añadir extensión"))
        add_button.connect("clicked", lambda *_: self._add_from_entry())
        self.ext_entry.connect("activate", lambda *_: self._add_from_entry())
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.append(self.ext_entry)
        box.append(add_button)
        row = Adw.ActionRow(title=_("Añadir extensión"))
        row.add_suffix(box)
        row.set_activatable(False)
        self.add_row = row
        self.selection_group.add(row)

    def _build_icon_group(self):
        group = Adw.PreferencesGroup(title=_("Icono"))
        self.page.add(group)

        self.svg_row = Adw.ActionRow(title=_("Sin icono elegido"),
                                     subtitle=_("SVG local, 16–256 px"))
        online_button = Gtk.Button(label=_("Buscar en línea"))
        online_button.set_valign(Gtk.Align.CENTER)
        online_button.set_tooltip_text(_("Buscar iconos en uxwing.com"))
        online_button.connect("clicked", lambda *_: self.open_online())
        choose = Gtk.Button(label=_("Elegir SVG…"))
        choose.set_valign(Gtk.Align.CENTER)
        choose.connect("clicked", lambda *_: self.choose_svg())
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        buttons.append(online_button)
        buttons.append(choose)
        self.svg_row.add_suffix(buttons)
        self.svg_row.set_activatable(False)
        group.add(self.svg_row)

        self.preview = Preview(128)
        self.preview_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        self.preview_box.set_margin_top(8)
        self.preview_box.set_margin_bottom(8)
        self.preview_box.set_margin_start(6)
        self.preview_box.set_margin_end(6)
        self.preview_box.append(self.preview)
        self.preview_box.set_visible(False)  # oculta hasta elegir un SVG
        group.add(self.preview_box)

        apply_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        apply_box.set_margin_top(6)
        apply_box.set_margin_bottom(6)
        apply_box.set_margin_start(6)
        apply_box.set_margin_end(6)
        self.apply_button = Gtk.Button(label=_("Aplicar"))
        self.apply_button.add_css_class("suggested-action")
        self.apply_button.set_hexpand(True)
        self.apply_button.set_sensitive(False)
        self.apply_button.connect("clicked", lambda *_: self.apply())
        apply_box.append(self.apply_button)
        group.add(apply_box)

    def _build_installed_group(self):
        self.installed_group = Adw.PreferencesGroup(
            title=_("Iconos personalizados"),
            description=_("Extensiones con icono aplicado por esta aplicación."))
        self.page.add(self.installed_group)
        self.installed_empty = Gtk.Label(label=_("Ninguno todavía."))
        self.installed_empty.add_css_class("dim")
        self.installed_empty.set_margin_top(6)
        self.installed_empty.set_margin_bottom(6)
        self.installed_group.add(self.installed_empty)

    # ------------------------------------------------------------ selección --
    def set_files(self, files):
        files = [f for f in files if f and os.path.exists(f)]
        if files != self.files:
            # Selección distinta (o ninguna): las extensiones se rehacen a
            # partir de los ficheros. Así, al reabrir la app desde el menú, la
            # selección anterior del menú contextual no se queda pegada.
            self.exts = []
        self.files = files
        self.selection_locked = bool(files)
        for path in files:
            ext = ext_of_path(path)
            if ext and ext not in self.exts:
                self.exts.append(ext)
        self._refresh_selection()

    def _add_from_entry(self):
        ext = self.ext_entry.get_text().strip().lstrip(".").lower()
        if not ext:
            return
        if not all(ch.isalnum() or ch in "+_-" for ch in ext):
            self.notify_banner(_("Extensión no válida."), error=True)
            return
        if ext not in self.exts:
            self.exts.append(ext)
        self.ext_entry.set_text("")
        self._refresh_selection()

    def remove_ext(self, ext):
        if ext in self.exts:
            self.exts.remove(ext)
            self._refresh_selection()

    def _refresh_selection(self):
        for row in self.rows.values():
            self.selection_group.remove(row)
        self.rows = {}
        for ext in self.exts:
            plan = mimedb.plan_for_ext(ext)
            subtitle = plan.mime
            if plan.dedicated:
                subtitle += f"  →  {plan.target_mime}"
            row = Adw.ActionRow(title=f".{ext}", subtitle=subtitle)
            # Viniendo del menú contextual manda la selección del usuario: la
            # extensión no se puede quitar; se cambia volviendo a abrir la acción.
            if not self.selection_locked:
                remove = Gtk.Button(icon_name="window-close-symbolic")
                remove.add_css_class("flat")
                remove.set_valign(Gtk.Align.CENTER)
                remove.set_tooltip_text(_("Quitar de la selección"))
                remove.connect("clicked", lambda _b, e=ext: self.remove_ext(e))
                row.add_suffix(remove)
            self.selection_group.add(row)
            self.rows[ext] = row

        # Lanzada desde el menú contextual, la extensión viene del fichero:
        # no hace falta el campo manual. Sin selección previa sí.
        self.add_row.set_visible(not (self.files and self.exts))
        self._refresh_installed()
        self.apply_button.set_sensitive(bool(self.exts) and self.svg_bytes is not None)
        self._maybe_ask_theme()

    # ---------------------------------------------------------------- icono --
    def choose_svg(self):
        dialog = Gtk.FileDialog(title="Elegir icono SVG")
        filters = Gio.ListStore.new(Gtk.FileFilter)
        svg_filter = Gtk.FileFilter()
        svg_filter.set_name("Iconos SVG")
        svg_filter.add_suffix("svg")
        svg_filter.add_mime_type("image/svg+xml")
        filters.append(svg_filter)
        dialog.set_filters(filters)
        dialog.set_default_filter(svg_filter)

        def done(dlg, result):
            try:
                gfile = dlg.open_finish(result)
            except GLib.Error:
                return
            if gfile and gfile.get_path():
                self.load_svg(gfile.get_path())

        dialog.open(self, None, done)

    def load_svg(self, path):
        try:
            with open(path, "rb") as fh:
                raw = fh.read()
        except OSError as exc:
            self.notify_banner(f"No se puede leer {path}: {exc}", error=True)
            return False
        return self._set_svg(raw, os.path.basename(path), path)

    def load_svg_bytes(self, data, label, subtitle=""):
        return self._set_svg(data, label, subtitle)

    def _set_svg(self, raw, label, subtitle):
        try:
            svg_bytes = svgicon.validate(raw)
        except svgicon.SvgError as exc:
            self.notify_banner(f"No se puede usar ese SVG: {exc}", error=True)
            return False
        self.svg_path = None
        self.svg_bytes = svg_bytes
        self.svg_subtitle = subtitle or _("SVG en línea")
        self.svg_row.set_title(label)
        self.preview.set_texture(texture_from_svg(svg_bytes, 128))
        self.preview_box.set_visible(True)
        self.banner.set_revealed(False)
        self.apply_button.set_sensitive(bool(self.exts))
        self._update_icon_subtitle()
        self._maybe_ask_theme()
        return True

    # ------------------------------------------------- tema: precedencia --
    def _theme_conflicts_for(self, exts):
        found = {}
        for ext in exts:
            plan = mimedb.plan_for_ext(ext)
            conflict = svgicon.theme_conflict(plan.icon_name)
            if conflict:
                found[ext] = conflict
        return found

    def _maybe_ask_theme(self, ask=True):
        """Recalcula el conflicto con el tema y pregunta una vez por extensión."""
        self.theme_conflicts = self._theme_conflicts_for(self.exts)
        for ext in self.exts:
            self.theme_choices.setdefault(ext, "keep")
        self._update_icon_subtitle()
        pendientes = [e for e in self.exts
                      if e in self.theme_conflicts and e not in self._answered]
        if ask and pendientes and self.svg_bytes is not None:
            self._ask_theme_overwrite(pendientes)

    def _ask_theme_overwrite(self, exts):
        datos = [self.theme_conflicts[e] for e in exts]
        activo = datos[0].get("active") or _("el tema activo")
        proveedores = sorted({p for d in datos for p in d["providers"]})
        simbolico = any(d["symbolic"] for d in datos)
        nombres = ", ".join("." + e for e in exts)
        cuerpo = _(
            "El tema «{theme}» ya pinta ese icono (vía {providers}), así que lo "
            "que instales en hicolor no se verá."
        ).format(theme=activo, providers=", ".join(proveedores) or "—")
        cuerpo += "\n\n"
        if simbolico:
            cuerpo += _("Puedes sobrescribirlo en tu copia del tema, junto con su "
                        "variante simbólica, o instalarlo igualmente aunque no se "
                        "vea con este tema.")
        else:
            cuerpo += _("Puedes sobrescribirlo en tu copia del tema o instalarlo "
                        "igualmente aunque no se vea con este tema.")
        dialog = Adw.AlertDialog(
            heading=_("El tema ya tiene icono para {names}").format(names=nombres),
            body=cuerpo)
        dialog.add_response("keep", _("Instalar sin cambiar el tema"))
        dialog.add_response("overwrite", _("Sobrescribir en el tema"))
        dialog.set_response_appearance("overwrite",
                                       Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("overwrite")
        dialog.set_close_response("keep")
        self.theme_dialog = dialog

        def done(_d, response):
            modo = "overwrite" if response == "overwrite" else "keep"
            for ext in exts:
                self.theme_choices[ext] = modo
                self._answered.add(ext)
            self._update_icon_subtitle()

        dialog.connect("response", done)
        dialog.present(self)

    def _update_icon_subtitle(self):
        if self.svg_bytes is None:
            return
        conflictos = {e: c for e, c in self.theme_conflicts.items()
                      if e in self.exts}
        if not conflictos:
            self.svg_row.set_subtitle(self.svg_subtitle)
            return
        activo = next(iter(conflictos.values())).get("active") or "el tema"
        modos = {self.theme_choices.get(e, "keep") for e in conflictos}
        if "overwrite" in modos:
            extra = f"sobrescribe el icono del tema «{activo}»"
        else:
            extra = f"no visible con el tema «{activo}»"
        self.svg_row.set_subtitle(f"{self.svg_subtitle} · {extra}")

    # ------------------------------------------------------------ búsqueda web --
    def open_online(self):
        dialog = OnlineDialog(online.default_term(self.exts),
                              self._online_picked)
        self.online_dialog = dialog
        dialog.present(self)

    def _online_picked(self, data, title, page):
        self.load_svg_bytes(data, title, page)

    # ---------------------------------------------------------------- aplicar --
    def apply(self):
        if not self.exts or not self.svg_bytes:
            self.notify_banner("Elige un SVG y al menos una extensión.", error=True)
            return
        # Guardamos una copia temporal del SVG validado para que core lo instale.
        tmp_dir = GLib.get_user_cache_dir()
        os.makedirs(tmp_dir, exist_ok=True)
        tmp_svg = os.path.join(tmp_dir, "filetype-icon-current.svg")
        with open(tmp_svg, "wb") as fh:
            fh.write(self.svg_bytes)

        self.cfg = config.load()
        out = core.apply_many(self.exts, tmp_svg, files=self.files,
                              generate_pngs=self.cfg["generate_pngs"],
                              clear_thumbs=self.cfg["clear_thumbnails"],
                              theme_modes=dict(self.theme_choices))

        errors = [f".{e['ext']}: {e['error']}" for e in out["errors"]]
        if errors:
            # Si algo falla se queda abierta para poder leerlo y corregirlo.
            self.notify_banner("  ·  ".join(errors), error=True)
            return

        if self.cfg["restart_nemo"] and out["results"]:
            directories = list({os.path.dirname(p) for p in self.files if p})
            core.restart_nemo(directories)

        # Aplicado: si venía del menú contextual, la utilidad ya hizo su trabajo
        # y se cierra. Abierta a mano se queda abierta, para poder seguir
        # cambiando el icono de otras extensiones sin relanzarla.
        self._refresh_selection()
        if self.selection_locked:
            self.close()
            return
        aplicadas = ", ".join(f".{r.get('ext', '?')}" for r in out["results"])
        ocultas = [r for r in out["results"] if r.get("visible") is False]
        if ocultas:
            tema = (ocultas[0].get("theme") or {}).get("active") or _("el tema")
            self._flash(_("Icono aplicado a {exts}, pero no se verá con "
                          "«{theme}».").format(exts=aplicadas, theme=tema))
        else:
            self._flash(_("Icono aplicado a {exts}.").format(exts=aplicadas))

    def notify_banner(self, text, error=False):
        self._flash_token += 1          # anula el auto-ocultado de _flash()
        self.banner.set_title(text)
        self.banner.set_revealed(True)

    def _flash(self, text, timeout=4):
        """Aviso de éxito en el banner, se oculta solo."""
        self._flash_token += 1
        token = self._flash_token
        self.banner.set_title(text)
        self.banner.set_revealed(True)

        def hide():
            if token == self._flash_token:
                self.banner.set_revealed(False)
            return False

        GLib.timeout_add(timeout * 1000, hide)

    # -------------------------------------------------------------- listados --
    def _refresh_installed(self):
        for row in self.installed_rows:
            self.installed_group.remove(row)
        self.installed_rows = []
        entries = core.installed()
        # Lanzada desde el menú contextual, solo interesa la extensión de la
        # selección; la lista completa se ve abriendo la app sin ficheros.
        if self.files:
            entries = [e for e in entries if e["ext"] in self.exts]
        self.installed_empty.set_visible(not entries)
        for entry in entries:
            subtitle = entry.get("target_mime", "")
            row = Adw.ActionRow(title=f".{entry['ext']}", subtitle=subtitle)
            svg = svgicon.pristine_copy(entry["icon_name"])
            if os.path.exists(svg):
                try:
                    with open(svg, "rb") as fh:
                        texture = texture_from_svg(fh.read(), 32)
                except OSError:
                    texture = None
                if texture is not None:
                    image = Gtk.Image(paintable=texture)
                    image.set_pixel_size(24)
                    row.add_prefix(image)
            restore = Gtk.Button(label=_("Restaurar"))
            restore.set_valign(Gtk.Align.CENTER)
            restore.connect("clicked", lambda _b, e=entry["ext"]: self.confirm_restore(e))
            row.add_suffix(restore)
            self.installed_group.add(row)
            self.installed_rows.append(row)

    def confirm_restore(self, ext):
        dialog = Adw.MessageDialog(
            transient_for=self,
            heading=_("¿Restaurar el icono de .{ext}?").format(ext=ext),
            body=_("Se eliminarán los iconos instalados y el tipo volverá al "
                   "icono genérico del sistema."))
        dialog.add_response("cancel", _("Cancelar"))
        dialog.add_response("restore", _("Restaurar"))
        dialog.set_response_appearance("restore", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        self.restore_dialog = dialog

        def done(_d, response):
            if response != "restore":
                return
            try:
                core.restore_ext(ext)
            except core.ApplyError as exc:
                self.notify_banner(str(exc), error=True)
                return
            # Nemo cachea los nombres de icono de cada fichero: sin reiniciarlo
            # sigue pidiendo el icono borrado y pinta el de "desconocido".
            self.cfg = config.load()
            if self.cfg["restart_nemo"]:
                directories = list({os.path.dirname(p) for p in self.files if p})
                core.restart_nemo(directories)
            self._refresh_selection()
            # Como al aplicar: desde el menú contextual se cierra; abierta a
            # mano sigue abierta para restaurar otras extensiones.
            if self.selection_locked:
                self.close()
            else:
                self._flash(_("Icono de .{ext} restaurado.").format(ext=ext))

        dialog.connect("response", done)
        dialog.present()


class App(Adw.Application):
    def __init__(self, files=(), open_prefs=False, svg=None):
        super().__init__(application_id=paths.APP_ID,
                         flags=Gio.ApplicationFlags.HANDLES_OPEN)
        self.initial_files = list(files)
        self.initial_svg = svg
        self.open_prefs = open_prefs

    def do_startup(self):
        Adw.Application.do_startup(self)
        prefs = Gio.SimpleAction.new("preferences", None)
        prefs.connect("activate", lambda *_: self.show_prefs())
        self.add_action(prefs)
        about = Gio.SimpleAction.new("about", None)
        about.connect("activate", lambda *_: self.show_about())
        self.add_action(about)
        quit_action = Gio.SimpleAction.new("quit", None)
        quit_action.connect("activate", lambda *_: self.quit())
        self.add_action(quit_action)
        self.set_accels_for_action("app.quit", ["<Control>q"])
        self.set_accels_for_action("app.preferences", ["<Control>comma"])

    def do_activate(self):
        # initial_files se consume una vez: si luego se vuelve a abrir la app
        # desde el menú, no debe reaparecer la selección del menú contextual.
        files, self.initial_files = self.initial_files, []
        self._present(files)
        if self.open_prefs:
            self.open_prefs = False
            self.show_prefs()

    def do_open(self, files, n_files, hint):
        self._present([f.get_path() for f in files if f.get_path()])

    def _present(self, files):
        window = self.get_active_window()
        if window is None:
            window = Window(self, files, svg=self.initial_svg)
            self.initial_svg = None
        else:
            window.set_files(files)
        window.present()

    def show_prefs(self):
        window = self.get_active_window()
        dialog = Adw.PreferencesDialog()
        page = Adw.PreferencesPage()
        group = Adw.PreferencesGroup(title=_("Después de aplicar"))
        dialog.add(page)

        restart = Adw.SwitchRow(
            title=_("Reiniciar Nemo automáticamente"),
            subtitle=_("Cierra las ventanas de Nemo y relanza el escritorio al "
                       "aplicar o restaurar, para que el cambio se vea al "
                       "instante."))
        generate = Adw.SwitchRow(
            title=_("Generar imágenes PNG"),
            subtitle=_("Crea los tamaños 16–256 px; sin ellas el SVG se ve peor "
                       "y puede quedar tapado por un PNG antiguo."))
        thumbs = Adw.SwitchRow(
            title=_("Borrar miniaturas de los ficheros seleccionados"),
            subtitle=_("Si no, se sigue viendo la miniatura y no el icono nuevo."))

        for row, key in ((restart, "restart_nemo"), (generate, "generate_pngs"),
                         (thumbs, "clear_thumbnails")):
            row.set_active(config.load()[key])
            row.connect("notify::active",
                        lambda r, p, k=key: config.set_value(k, r.get_active()))
            group.add(row)
        page.add(group)

        dialog.present(window)

    def show_about(self):
        dialog = Adw.AboutDialog(
            application_name=_("Cambiar icono"),
            application_icon="preferences-desktop-icons",
            version=__version__,
            developer_name=_("the author"),
            comments=_("Aplica un icono SVG a todos los archivos de una "
                       "extensión creando el paquete MIME de usuario "
                       "correspondiente."),
            developers=[_("the author")],
            license_type=Gtk.License.MIT_X11,
        )
        dialog.present(self.get_active_window())
