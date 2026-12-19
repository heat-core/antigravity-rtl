# Verification and release gate

Candidate: **2.0.0-rc.2**. No GitHub tag, Release, CI job, or vendor certification
is implied by this package.

| Path | Evidence for this candidate | Boundary |
| --- | --- | --- |
| Workspace CLI on Linux x86-64, CPython 3.12.16 | Real CLI subprocesses; 17 fixture tests for clean install, no-write planning, conflicts, original-byte/mode restore, corrupt receipt, interrupted transitions, symlink refusal and legacy guard | Disposable local projects, never a real user config |
| Chat rendering in Chrome for Testing 159.0.8154.112 on Linux | 5 browser tests; offline synthetic FA/AR/EN, code, list, inserted/edited/moved DOM, existing direction, conflict, unrecognized layout and exact toggle-off restoration | Real browser engine, **not** a live IDE or real chat |
| Windows PowerShell wrappers | Prior RC validated on [Windows Server 2025 hosted runner](https://github.com/heat-core/antigravity-rtl/actions/runs/50550896740), Windows PowerShell 5.1, CPython 3.15.3; exact candidate rerun is linked from the draft PR | Disposable fixtures, not an Antigravity Windows installation |
| macOS/other browsers and operating systems | Not tested | Do not list as supported yet |
| Official Antigravity IDE 2.10.0 for Linux x64 | Read-only product metadata: IDE 2.10.0, workbench/package 1.107.0; official version command ran | The cloud execution environment could not open a graphical session; no live rule discovery or chat rendering verified |

## Reproduce from a clean extracted ZIP

```sh
python3 scripts/build.py check
python3 -m unittest discover -s tests -p test_cli.py -v
```

For browser testing only, install the Python Playwright package and its Chromium
in a separate test environment, then run:

```sh
python3 -m unittest discover -s tests -p test_browser.py -v
```

Optionally set `RTL_CHROMIUM` to a local Chrome/Chromium binary. The test itself
only opens bundled local files and uses an offline context. Set `RTL_CAPTURE_DIR`
to an existing output directory to capture the two screenshots. Playwright is not
a runtime dependency. On Windows substitute `py -3` for `python3`.

To create a candidate archive (a **new** destination file is required):

```sh
python3 scripts/build.py zip --out antigravity-rtl-2.0.0-rc.2.zip
```

Fixed entry timestamps, sorted file list, no host paths. Compare the SHA-256 of
two builds from identical source bytes on the same Python/zlib toolchain.
Do not upload a workspace rule receipt or any real project.

## Stable acceptance (outstanding)

1. On a disposable workspace in a supported Antigravity IDE, record exact OS,
   IDE About version, and local Python version. Keep integrity settings unchanged.
2. Run CLI dry-run/install; verify the rule appears in the IDE Customizations
   panel and no global files were changed. Confirm restore leaves the original
   project intact. On Windows also run the PowerShell wrappers. Do not use a
   production workspace or historical 1.x backups to qualify this test.
3. In an ordinary developer-enabled local chat with synthetic Persian, Arabic,
   English, parentheses, list items and code, test the session toggle. Compare
   both directions, add a message, toggle off and reload. Save before/after
   evidence **from that IDE**, with no personal data.
4. If the host does not expose a permitted compatible renderer, document that
   exact limitation. Do not change vendor protection settings. Certify only the
   configuration that actually passed; other builds/OSs remain unverified.

For this project API:
[Google Antigravity workspace rules](https://antigravity.google/docs/rules/?tab=ide).
