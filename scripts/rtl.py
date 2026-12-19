#!/usr/bin/env python3
"""Manage exactly one optional, local workspace writing rule. No IDE patch."""
import argparse
import base64
import binascii
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

RULE = Path(__file__).resolve().parents[1] / "agent-rules" / "persian-rtl.md"
VERSION = "2.0.0-rc.2"
LIMIT = 256 * 1024


class Refused(ValueError):
    pass


def regular(path, directory=False):
    """Refuse redirects and special files instead of following or replacing them."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    reparse = getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    wanted = stat.S_ISDIR if directory else stat.S_ISREG
    if reparse or stat.S_ISLNK(info.st_mode) or not wanted(info.st_mode):
        raise Refused(f"Unexpected file type or link: {path}")
    return True


def read(path, limit=LIMIT):
    if not regular(path):
        return None
    with path.open("rb") as source:
        data = source.read(limit + 1)
    if len(data) > limit:
        raise Refused(f"File exceeds supported size: {path}")
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write(path, data, mode=0o600):
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".rtl-tmp-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(name, mode)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


class Paths:
    def __init__(self, workspace):
        self.root = Path(os.path.abspath(Path(workspace).expanduser()))
        if not regular(self.root, directory=True):
            raise Refused("Select an existing local workspace folder.")
        self.root = self.root.resolve(strict=True)
        if self.root == Path(self.root.anchor) or self.root == Path.home().resolve():
            raise Refused("Select a specific project, not your home or filesystem root.")
        self.agents = self.root / ".agents"
        self.rules = self.agents / "rules"
        self.target = self.rules / "antigravity-rtl.md"
        self.state = self.agents / ".antigravity-rtl"
        self.receipt = self.state / "rollback.json"
        self.ignore = self.state / ".gitignore"
        self.lock = self.state / "lock"
        for p in (self.agents, self.rules, self.state):
            regular(p, directory=True)
        for p in (self.target, self.receipt, self.ignore, self.lock):
            regular(p)

    def prepare(self):
        for p in (self.agents, self.rules, self.state):
            p.mkdir(mode=0o700, exist_ok=True)
            regular(p, directory=True)
        current = read(self.ignore, 64)
        if current is None:
            try:
                with self.ignore.open("xb") as f:
                    f.write(b"*\n")
            except FileExistsError:
                pass
        if read(self.ignore, 64) != b"*\n":
            raise Refused("State directory already has a different .gitignore; no rule changed.")


@contextmanager
def locked(path):
    """Locks only other copies of this installer. Don't concurrently edit the rule."""
    regular(path)
    with path.open("a+b") as file:
        if os.name == "nt":
            import msvcrt
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
        # Closing the handle releases the lock on both platforms.


def snapshot(paths):
    payload = read(paths.receipt, LIMIT * 2)
    if payload is None:
        return None
    try:
        obj = json.loads(payload)
        if obj["schema"] != 1 or not isinstance(obj["installed"], str) or len(obj["installed"]) != 64 or any(c not in "0123456789abcdef" for c in obj["installed"]):
            raise ValueError
        prev = None if obj["original"] is None else base64.b64decode(obj["original"], validate=True)
        if (prev is None and obj["original_sha256"] is not None) or (prev is not None and (len(prev) > LIMIT or digest(prev) != obj["original_sha256"])):
            raise ValueError
        mode = obj["mode"]
        if type(mode) is not int or not 0 <= mode <= 0o777:
            raise ValueError
        return (prev, obj["installed"], mode)
    except (ValueError, TypeError, KeyError, UnicodeError, binascii.Error) as exc:
        raise Refused("Unreadable rollback receipt; kept all files intact.") from exc


def decide(command, p, desired, replace, dry):
    old = read(p.target)
    record = snapshot(p)
    if record:
        prior, expected, mode = record
        ours = old is not None and digest(old) == expected
        original = old == prior
        if not (ours or original):
            raise Refused("Rule edited after installation. Back up or reconcile it manually; files kept.")
        if command == "status":
            return "installed" if ours else "rollback receipt exists; original state present"
        if command == "restore":
            if not dry:
                if ours and not original:
                    if prior is None:
                        p.target.unlink()
                    else:
                        write(p.target, prior, mode)
                p.receipt.unlink()
            return "restore original rule" if prior is not None else "remove candidate-owned rule"
        if expected != digest(desired):
            raise Refused("Another candidate is recorded. Restore it before installing this version.")
        if ours:
            return "already installed; unchanged"
        if not dry:
            write(p.target, desired, mode if prior is not None else 0o644)
        return "finish interrupted install"
    if command == "restore":
        return "nothing managed; unchanged"
    if command == "status":
        return "existing unmanaged rule" if old is not None else "not installed"
    if old is not None and not replace:
        raise Refused("Existing rule left unchanged. Inspect it first; --replace backs it up.")
    mode = stat.S_IMODE(p.target.stat().st_mode) & 0o777 if old is not None else 0o644
    if not dry:
        record = {"schema": 1, "installed": digest(desired), "mode": mode,
                  "original_sha256": digest(old) if old is not None else None,
                  "original": base64.b64encode(old).decode("ascii") if old is not None else None}
        write(p.receipt, (json.dumps(record, sort_keys=True) + "\n").encode())
        write(p.target, desired, mode)
    return "back up existing rule, then install" if old is not None else "install new workspace rule"


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", action="version", version=VERSION)
    ap.add_argument("command", choices=("status", "install", "restore"))
    ap.add_argument("--workspace", required=True, help="existing project folder")
    ap.add_argument("--dry-run", action="store_true", help="plan only; makes no files/directories")
    ap.add_argument("--replace", action="store_true", help="back up and replace an existing rule (install only)")
    a = ap.parse_args()
    if a.replace and a.command != "install":
        ap.error("--replace is only for install")
    try:
        paths = Paths(a.workspace)
        rule = RULE.read_bytes() if a.command == "install" else b""
        plan = decide(a.command, paths, rule, a.replace, True)
        if a.command == "status" or a.dry_run or plan.endswith("; unchanged"):
            print(("Dry run: " if a.dry_run else "") + plan + f"\n{paths.target}")
            return 0
        paths.prepare()
        with locked(paths.lock):
            paths = Paths(a.workspace)
            print(decide(a.command, paths, rule, a.replace, False) + f"\n{paths.target}")
        return 0
    except (Refused, OSError) as exc:
        print(f"Antigravity RTL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
