#!/usr/bin/env python3
"""Generate and verify the one-file offline snippet; package a source ZIP."""
import argparse
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
VERSION = "2.0.0-rc.1"
PAYLOAD = [
    "LICENSE", "README.md", "CHANGELOG.md", "package.json", "docs/guide-fa.md",
    "docs/verification.md", "docs/demo.html", "docs/demo-before.png", "docs/demo-after.png",
    "agent-rules/persian-rtl.md", "css/antigravity-rtl.css", "scripts/rtl.py",
    "scripts/compat.py", "scripts/install.ps1", "scripts/uninstall.ps1", "scripts/install-permanent.py",
    "scripts/devtools-snippet.js", "src/session.js.in", "scripts/build.py",
    "tests/test_cli.py", "tests/test_browser.py",
]


def snippet():
    template = (ROOT / "src/session.js.in").read_text(encoding="utf-8")
    if template.count("__CSS_LITERAL__") != 1:
        raise ValueError("unexpected template")
    return template.replace("__CSS_LITERAL__", json.dumps(
        (ROOT / "css/antigravity-rtl.css").read_text(encoding="utf-8"), ensure_ascii=True))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=["generate", "check", "zip"])
    ap.add_argument("--out", type=Path, help="ZIP output file (must not exist)")
    args = ap.parse_args()
    generated = ROOT / "scripts/devtools-snippet.js"
    content = snippet().encode("utf-8")
    if args.mode == "generate":
        generated.write_bytes(content)
        return 0
    if generated.read_text(encoding="utf-8").encode("utf-8") != content:
        print("Generated snippet differs: run python scripts/build.py generate.", file=sys.stderr)
        return 1
    if json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"] != VERSION:
        print("Version mismatch.", file=sys.stderr)
        return 1
    if args.mode == "zip":
        if not args.out:
            ap.error("zip requires --out")
        entries = [(name, (ROOT / name).read_bytes()) for name in sorted(PAYLOAD)]
        with ZipFile(args.out, "x") as zf:
            for name, contents in entries:
                info = ZipInfo("antigravity-rtl-" + VERSION + "/" + name, (2026, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                info.compress_type = ZIP_DEFLATED
                zf.writestr(info, contents)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
