"""Full backups must work while the wake-word listener owns the microphone lease."""

import zipfile
from argparse import Namespace

from hermes_cli.backup import cmd_backup
from speech.wake_word.listener import _acquire_machine_lock, _release_machine_lock


def test_backup_skips_only_the_machine_wake_word_lock(tmp_path, monkeypatch):
    home = tmp_path / ".hermes"
    monkeypatch.setenv("HERMES_HOME", str(home))
    kept = ("runtime/user.lock", "skills/voice/runtime/wake-word.lock")
    for name in kept:
        path = home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"keep")

    archive = tmp_path / "backup.zip"
    lease = _acquire_machine_lock(home / "runtime" / "wake-word.lock")
    try:
        cmd_backup(Namespace(output=str(archive)))
    finally:
        _release_machine_lock(lease)

    with zipfile.ZipFile(archive) as zf:
        assert "runtime/wake-word.lock" not in zf.namelist()
        for name in kept:
            assert zf.read(name) == b"keep"
