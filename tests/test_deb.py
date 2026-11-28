"""El paquete .deb se construye y declara lo que debe.

Se salta si no hay dpkg-deb (fuera de Debian/Ubuntu/Mint).
"""

import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from filetypeicon import __version__  # noqa: E402


def test_deb_package():
    if shutil.which("dpkg-deb") is None:
        print("SKIP: sin dpkg-deb")
        return
    tmp = tempfile.mkdtemp(prefix="fti-deb-")
    env = dict(os.environ, DIST_DIR=tmp, BUILD_DIR=os.path.join(tmp, "build"))
    result = subprocess.run(["sh", os.path.join(ROOT, "build-deb.sh")],
                            cwd=ROOT, env=env, capture_output=True, text=True,
                            timeout=300)
    assert result.returncode == 0, result.stderr
    deb = os.path.join(tmp, f"filetype-icon_{__version__}_all.deb")
    assert os.path.exists(deb), result.stdout

    def field(name):
        return subprocess.run(["dpkg-deb", "-f", deb, name],
                              capture_output=True, text=True).stdout.strip()

    assert field("Package") == "filetype-icon"
    assert field("Version") == __version__
    assert field("Architecture") == "all"
    depends = field("Depends")
    for required in ("python3-gi", "gir1.2-gtk-4.0", "gir1.2-adw-1",
                     "librsvg2-common", "shared-mime-info"):
        assert required in depends, (required, depends)

    listing = subprocess.run(["dpkg-deb", "-c", deb],
                             capture_output=True, text=True).stdout
    for path in ("/usr/bin/filetype-icon",
                 "/usr/share/filetype-icon/filetypeicon/ui.py",
                 "/usr/share/applications/filetype-icon.desktop",
                 "/usr/share/icons/hicolor/scalable/apps/filetype-icon.svg",
                 "/usr/share/nemo/actions/filetype-icon.nemo_action",
                 "/usr/share/kio/servicemenus/filetype-icon.desktop",
                 "/usr/share/file-manager/actions/filetype-icon.desktop",
                 "/usr/share/nautilus-python/extensions/filetype-icon.py"):
        assert path in listing, path
    shutil.rmtree(tmp, ignore_errors=True)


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
