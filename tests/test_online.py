"""Parser de la búsqueda de uxwing y descarga con funciones inyectadas."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from filetypeicon import online  # noqa: E402

HTML = """
<article class="post-1">
  <a href="https://uxwing.com/stl-file-format-icon/" title="STL File Format Icon"
     class="post-thumbnail"> <img
     src="https://uxwing.com/wp-content/themes/uxwing/download/file-and-folder-type/stl-file-format-icon.svg"
     alt="STL File Format Icon" title="STL File Format Icon"></a>
</article>
<article class="post-2">
  <a href="https://uxwing.com/driving-instructor-icon/" title="Driving Instructor Icon"
     class="post-thumbnail"> <img
     src="https://uxwing.com/wp-content/themes/uxwing/download/education/driving-instructor-icon.svg"
     alt="Driving Instructor Icon"></a>
</article>
<article class="post-3">
  <a href="https://uxwing.com/stl-file-icon/" title="STL File Icon"
     class="post-thumbnail"> <img
     src="https://uxwing.com/wp-content/themes/uxwing/download/file-and-folder-type/stl-file-icon.svg"
     alt="STL File Icon"></a>
</article>
<a href="https://uxwing.com/otro/" class="thumbnail"> <img src="https://uxwing.com/x.png"></a>
"""


def test_parse_search_orders_by_relevance():
    items = online.parse_search(HTML, "stl")
    titles = [i["title"] for i in items]
    # Los dos "STL ..." van primero; el resto queda detrás.
    assert titles[:2] == ["STL File Format Icon", "STL File Icon"], titles
    assert "Driving Instructor Icon" in titles
    assert all(i["svg"].endswith(".svg") for i in items)
    assert len(items) == 3  # la <a> sin class="post-thumbnail" se ignora


def test_parse_search_dedup_and_limit():
    items = online.parse_search(HTML + HTML, "stl", limit=2)
    assert len(items) == 2


def test_gather_with_injected_search(monkeypatch=None):
    original = online.search
    online.search = lambda term, limit=24: [
        {"title": "A", "page": "p1", "svg": "u1"},
        {"title": "B", "page": "p2", "svg": "u2"}]
    try:
        def fake_fetch(url):
            if url == "u2":
                raise online.OnlineError("boom")
            return b"<svg xmlns='http://www.w3.org/2000/svg'/>"

        items = online.gather("x", fetcher=fake_fetch)
        assert [i["title"] for i in items] == ["A"]
        assert items[0]["data"].startswith(b"<svg")
    finally:
        online.search = original


def test_default_term():
    assert online.default_term(["stl", "obj"]) == "stl"
    assert online.default_term([]) == ""


if __name__ == "__main__":
    failed = []
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception as exc:
                failed.append(name)
                print(f"FAIL {name}: {exc!r}")
    print(f"\n{len(failed)} fallos" if failed else "\nTodo OK")
    sys.exit(1 if failed else 0)
