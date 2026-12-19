#!/usr/bin/env python3
"""Print selected public IDE identifiers only; never patch or certify a build."""
import argparse
import json
from pathlib import Path
import sys
from rtl import Refused, read, regular


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--app", type=Path, required=True, help="local resources/app directory")
    args = p.parse_args()
    try:
        if not regular(args.app, directory=True):
            raise Refused("Select an existing resources/app directory.")
        prod = json.loads(read(args.app / "product.json", 2 * 1024 * 1024) or b"null")
        pkg = json.loads(read(args.app / "package.json") or b"null")
        if not isinstance(prod, dict) or not isinstance(pkg, dict):
            raise Refused("Required product/package metadata missing.")
        names = [prod.get(k) for k in ("nameLong", "nameShort", "applicationName")]
        if not any(isinstance(s,str) and "antigravity" in s.casefold() for s in names):
            raise Refused("Unrecognized product; no changes.")
        print(json.dumps({"product_name":next(s for s in names if isinstance(s,str) and "antigravity" in s.casefold()),
                          "product_version":prod.get("antigravityVersion") or prod.get("version"),
                          "package_version":pkg.get("version"), "certified":False,
                          "core_patch_allowed":False}, ensure_ascii=True))
        return 2  # release candidate has no certified IDE build yet
    except (OSError, ValueError) as exc:
        print(f"Antigravity RTL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
