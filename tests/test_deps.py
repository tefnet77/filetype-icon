"""Comprobación de dependencias y construcción del comando de instalación."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from filetypeicon import deps  # noqa: E402

OS_UBUNTU = 'ID=ubuntu\nID_LIKE=debian\n'
OS_MINT = 'ID=linuxmint\nID_LIKE="ubuntu debian"\n'
OS_FEDORA = 'ID=fedora\n'
OS_ARCH = 'ID=arch\n'
OS_SUSE = 'ID="opensuse-tumbleweed"\nID_LIKE="opensuse suse"\n'
OS_UNKNOWN = 'ID=plan9\n'


def test_parse_os_release():
    assert deps.parse_os_release(OS_MINT) == ("linuxmint", "ubuntu debian")
    assert deps.parse_os_release(OS_UBUNTU) == ("ubuntu", "debian")


def test_distro_family():
    assert deps.distro_family(OS_UBUNTU) == "debian"
    assert deps.distro_family(OS_MINT) == "debian"
    assert deps.distro_family(OS_FEDORA) == "fedora"
    assert deps.distro_family(OS_ARCH) == "arch"
    assert deps.distro_family(OS_SUSE) == "suse"
    assert deps.distro_family(OS_UNKNOWN) is None


def test_packages_and_command():
    missing = ["gi", "gtk", "adw", "svg", "mime"]
    for family, first in (("debian", "python3-gi"),
                          ("fedora", "python3-gobject"),
                          ("arch", "python-gobject"),
                          ("suse", "python3-gobject")):
        packages = deps.packages_for(family, missing)
        assert packages[0] == first, packages
        command = deps.command_for(family, packages)
        assert command[-1] == packages[-1]
        assert set(packages).issuperset({"shared-mime-info"})
    assert deps.packages_for(None, missing) == []
    assert deps.command_for(None, []) == []


def test_describe_mentions_packages():
    lines = deps.describe("debian", ["gtk", "svg"])
    text = "\n".join(lines)
    assert "gir1.2-gtk-4.0" in text
    assert "librsvg2-common" in text


def test_check_on_this_machine_is_clean():
    missing = deps.check()
    assert missing == [], missing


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
