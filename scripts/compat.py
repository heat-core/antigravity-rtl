#!/usr/bin/env python3
"""Print selected public IDE identifiers only; never patch or certify a build."""
import argparse
import json
from pathlib import Path
import sys
from rtl import Refused, read, regular

KNOWN_PRODUCTS = {"antigravity", "antigravity ide", "antigravity-ide"}


def field(obj, key):
    value = obj.get(key)
    return value.strip() if isinstance(value, str) and value.strip() else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path, required=True, help="local resources/app directory")
    args = parser.parse_args()
    try:
        if not regular(args.app, directory=True):
            raise Refused("Select an existing resources/app directory.")
        prod = json.loads(read(args.app / "product.json", 2 * 1024 * 1024) or b"null")
        pkg = json.loads(read(args.app / "package.json") or b"null")
        if not isinstance(prod, dict) or not isinstance(pkg, dict):
            raise Refused("Required product/package metadata missing.")
        names = (field(prod, key) for key in ("nameLong", "nameShort", "applicationName"))
        name = next((name for name in names if name and name.casefold() in KNOWN_PRODUCTS), None)
        if name is None:
            raise Refused("Unrecognized product; no changes.")
        print(json.dumps({
            "product_name": name,
            "product_version": field(prod, "ideVersion") or field(prod, "antigravityVersion"),
            "workbench_version": field(prod, "version"),
            "package_version": field(pkg, "version"),
            "workbench_commit": field(prod, "commit"),
            "certified": False,
            "core_patch_allowed": False,
        }))
        return 2  # no launch or live IDE acceptance is implied
    except (OSError, ValueError) as exc:
        print(f"Antigravity RTL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
