#!/usr/bin/env python3
"""Compatibility guard: 2.x intentionally never patches application resources."""
import sys
print("Core patching retired. No changes made. See README.md. "
      "Use: python scripts/rtl.py install --workspace <project> --dry-run", file=sys.stderr)
raise SystemExit(2)
