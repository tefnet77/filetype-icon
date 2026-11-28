"""Integración con exploradores: escritura, idempotencia y borrado."""

import os
import stat
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

TMP = tempfile.mkdtemp(prefix="fti-integ-")
os.environ["XDG_DATA_HOME"] = os.path.join(TMP, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(TMP, "config")
os.environ["XDG_CACHE_HOME"] = os.path.join(TMP, "cache")

from filetypeicon import integration, paths  # noqa: E402

BIN = "/opt/falso/filetype-icon"


def managers(*ids):
    return [{"id": i, "label": i.title(), "binary": i,
             "binary_path": f"/usr/bin/{i}", "running": False,
             "supported": i != "caja"} for i in ids]


def test_install_writes_each_manager():
    entries = integration.install(BIN, managers=managers(
        "nemo", "nautilus", "dolphin", "thunar", "pcmanfm"))
    written = {e["id"]: e["files"] for e in entries}

    nemo = integration.nemo_action_path()
    assert os.path.exists(nemo), written
    text = open(nemo, encoding="utf-8").read()
    assert f"Exec={BIN} %F" in text
    assert "Selection=notnone" in text and "Extensions=nodirs;" in text

    script = integration.nautilus_script_path()
    assert os.path.exists(script)
    assert os.stat(script).st_mode & stat.S_IXUSR
    assert BIN in open(script, encoding="utf-8").read()

    dolphin = integration.dolphin_menu_path()
    assert os.path.exists(dolphin)
    assert f"Exec={BIN} %F" in open(dolphin, encoding="utf-8").read()

    pcmanfm = integration.pcmanfm_action_path()
    assert os.path.exists(pcmanfm)

    uca = integration.thunar_config_path()
    assert os.path.exists(uca)
    root = ET.parse(uca).getroot()
    actions = [a for a in root if a.findtext("unique-id") == "filetype-icon"]
    assert len(actions) == 1
    assert actions[0].findtext("command") == f"{BIN} %F"

    # Los que no tienen integración se reportan, no rompen.
    assert written["nemo"] and written["nautilus"]


def test_install_is_idempotent_for_thunar():
    integration.install(BIN, managers=managers("thunar"))
    root = ET.parse(integration.thunar_config_path()).getroot()
    actions = [a for a in root if a.findtext("unique-id") == "filetype-icon"]
    assert len(actions) == 1


def test_unsupported_manager_reports_error():
    entries = integration.install(BIN, managers=managers("caja"))
    assert entries[0]["id"] == "caja"
    assert entries[0].get("error")


def test_uninstall_removes_everything():
    integration.install(BIN, managers=managers(
        "nemo", "nautilus", "dolphin", "thunar", "pcmanfm"))
    removed = integration.uninstall()
    assert len(removed) >= 5
    for path in (integration.nemo_action_path(), integration.nautilus_script_path(),
                 integration.dolphin_menu_path(), integration.pcmanfm_action_path()):
        assert not os.path.exists(path), path
    root = ET.parse(integration.thunar_config_path()).getroot()
    assert not [a for a in root if a.findtext("unique-id") == "filetype-icon"]


def test_detect_reports_installed_managers():
    found = [e["id"] for e in integration.detect()]
    assert "nemo" in found  # este equipo tiene Nemo
    assert integration.detect(only=["noexiste"]) == []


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
