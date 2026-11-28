"""Búsqueda de iconos en uxwing.com (descarga directa de sus SVG)."""

import hashlib
import os
import re
import urllib.parse
import urllib.request
from html.parser import HTMLParser

from . import paths
from .i18n import _

BASE = "https://uxwing.com"
USER_AGENT = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126 Safari/537.36")
MAX_SVG_BYTES = 2 * 1024 * 1024
TIMEOUT = 15


class OnlineError(Exception):
    pass


class _SearchParser(HTMLParser):
    """Extrae los `a.post-thumbnail` con su SVG de la página de resultados."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if (tag == "a" and values.get("class") == "post-thumbnail"
                and values.get("href")):
            self.current = {"page": values["href"],
                            "title": (values.get("title") or "").strip()}
        elif tag == "img" and self.current is not None:
            self.current["svg"] = values.get("src", "")

    def handle_endtag(self, tag):
        if tag != "a" or self.current is None:
            return
        svg = self.current.get("svg", "")
        if svg.startswith(BASE + "/") and svg.endswith(".svg"):
            self.items.append(self.current)
        self.current = None


def parse_search(html, term="", limit=24):
    """Resultados de una página de búsqueda, ordenados por relevancia."""
    parser = _SearchParser()
    parser.feed(html)
    seen = set()
    items = []
    for item in parser.items:
        if item["svg"] in seen:
            continue
        seen.add(item["svg"])
        items.append({"title": item["title"] or _("Icono"),
                      "page": item["page"],
                      "svg": item["svg"]})
    needle = term.strip().lower()
    if needle:
        items.sort(key=lambda i: (0 if needle in i["title"].lower() else 1)
                   + (0 if i["title"].lower().startswith(needle) else 0))
    return items[:limit]


def _get(url, timeout=TIMEOUT, limit=MAX_SVG_BYTES):
    request = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "image/svg+xml,text/html;q=0.9,*/*;q=0.8",
    })
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise OnlineError(_("Respuesta demasiado grande ({url}).").format(
            url=url))
    return data


def search(term, limit=24):
    """Consulta la búsqueda de uxwing.com para un término."""
    url = f"{BASE}/?s={urllib.parse.quote_plus(term)}"
    try:
        html = _get(url, limit=4 * 1024 * 1024).decode("utf-8", "replace")
    except Exception as exc:
        raise OnlineError(_("No se pudo buscar en uxwing.com: {error}").format(
            error=exc)) from exc
    return parse_search(html, term, limit)


def cache_dir():
    return os.path.join(paths.cache_home(), paths.SLUG, "online")


def fetch_svg(url):
    """Descarga un SVG de uxwing (con caché en disco por URL)."""
    directory = cache_dir()
    os.makedirs(directory, exist_ok=True)
    digest = hashlib.md5(url.encode("utf-8")).hexdigest()
    path = os.path.join(directory, digest + ".svg")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, "rb") as fh:
            return fh.read()
    try:
        data = _get(url)
    except Exception as exc:
        raise OnlineError(_("No se pudo descargar «{url}»: {error}").format(
            url=url, error=exc)) from exc
    with open(path, "wb") as fh:
        fh.write(data)
    return data


def gather(term, limit=24, fetcher=fetch_svg, progress=None):
    """Resultados con sus bytes descargados; omite los que fallan."""
    items = search(term, limit=limit)
    out = []
    for index, item in enumerate(items, 1):
        try:
            item = dict(item)
            item["data"] = fetcher(item["svg"])
        except OnlineError:
            continue
        out.append(item)
        if progress:
            progress(index, len(items))
    return out


def default_term(exts):
    """Término de búsqueda a partir de las extensiones seleccionadas."""
    exts = [e for e in exts if e]
    return exts[0] if exts else ""
