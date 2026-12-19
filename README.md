# Antigravity RTL

Read Persian and Arabic chat paragraphs in their natural direction without flipping the
English paragraph or command below them. **2.0.0-rc.2** is an independent, offline
release candidate, not a Google product or an IDE extension. No login, remote font,
global configuration edit, or application-file patch.

[راهنمای فارسی](docs/guide-fa.md) · [Verification & compatibility](docs/verification.md) · [Changes](CHANGELOG.md)

## Try it in a minute

Extract the entire candidate ZIP and open **`docs/demo.html`** in a Chromium browser.
Click **Enable preview**, compare the Persian and Arabic paragraphs to the English one,
then click **Disable preview**. This demo works offline and does not need Python.

| Before: host default | After: per-paragraph direction |
| --- | --- |
| ![Synthetic chat before](docs/demo-before.png) | ![Synthetic chat after](docs/demo-after.png) |

Both images are from the same offline browser fixture, **not a live Antigravity IDE**.

## Choose the feature you need

| Feature | What changes | How to undo |
| --- | --- | --- |
| Session preview | Rendered prose in a recognized, open chat document | Run the same snippet again or reload |
| Optional workspace rule | One Markdown preference in the project you name | `restore` using the same project |
| IDE-wide core patch | Not offered in 2.x | No core files are opened for writing |

**Session preview.** In an IDE build that already exposes a local developer console
for its chat renderer, open a rendered message. Review
[`scripts/devtools-snippet.js`](scripts/devtools-snippet.js) before running it
once in that document. It only uses the local DOM. Unsupported layout, empty chat,
blocked styling or conflicting preview? Stop there; do not disable browser or IDE
protections. Try the standalone demo instead. The snippet neither sets global
options nor survives reloads.

Known chat containers: `.rendered-markdown`, `.chat-message-content`,
`.message-body`, `.markdown-body`; the standalone demo uses the same selectors.
Paragraphs use the browser's first-strong direction: Latin-first prose may remain
LTR. Explicit directions take priority. Inline code, fenced code and supported
diagram/editor nodes stay LTR. The preview doesn't translate, reorder characters,
or add hidden direction marks. It does not traverse arbitrary frames or shadow DOM.

**Workspace writing rule (optional).** This is a writing preference for generated
Markdown, **not a permanent UI fix**. Antigravity documents
[`.agents/rules/*.md` for workspace rules](https://antigravity.google/docs/rules/?tab=ide).
Use a trusted local project directory that already exists. Replace `PROJECT`
with its path on each line. Python 3.9+ is the target; the exact verified runtime
is in the [matrix](docs/verification.md). On Windows use `py -3` instead of `python3`.

```sh
python3 scripts/rtl.py status  --workspace "PROJECT"
python3 scripts/rtl.py install --workspace "PROJECT" --dry-run
python3 scripts/rtl.py install --workspace "PROJECT"
python3 scripts/rtl.py restore --workspace "PROJECT" --dry-run
python3 scripts/rtl.py restore --workspace "PROJECT"
```

The destination is `.agents/rules/antigravity-rtl.md`. For an existing **unmanaged**
file, installation stops. If you want to replace it, review the file and repeat
`install` with `--replace --dry-run`, then `--replace`. A private rollback receipt
keeps its original bytes and mode under `.agents/.antigravity-rtl/` in that workspace.
A local `.gitignore` excludes that directory's contents. Never commit/share rollback
receipts: they can contain your previous rule. Existing `GEMINI.md` files and
user-global settings are untouched.

Re-running install is idempotent; restore never removes an identical **unmanaged**
file. If you edited an installed rule, restore refuses to overwrite your work. Copy
your edits somewhere safe and reconcile them before retrying. If you want to keep the
modified file permanently, leave it in place; do not share its rollback receipt.
Successful restore removes the owned file or restores the previous bytes and clears
the receipt; empty support folders and an ignored lock file may remain. Use a local,
trusted workspace, not a network share; don't edit the rule while a command runs.
Exit 0 = completed or no change, 2 = refused/invalid, with a reason on stderr.

PowerShell convenience wrappers accept `-Workspace "PROJECT"`, `-DryRun` and, for
install only, `-Replace`. They delegate to the same Python CLI. Native Windows
fixture acceptance is [recorded](docs/verification.md); real IDE acceptance is **pending**.

## Upgrading from 1.1.x

**Do not run the old permanent installer or blanket-copy an old `.bak` over a current
IDE file.** An IDE update may have changed that file. If you patched a previous
installation, restore the current build through the vendor's normal repair/reinstall
workflow. Review any old user rules against **your own** backups before deciding what
to keep. 2.x does not automatically restore or migrate your previous global settings.
Old entry point `scripts/install-permanent.py` returns a clear refusal without writes.

To gather version evidence, optionally run `python3 scripts/compat.py --app
"/path/to/resources/app"` on the metadata from **your own** install. This read-only
probe reports the IDE version separately from workbench and package versions.
An unset IDE version is shown as null, never inferred from the workbench. No build
is certified yet, so the probe returns exit 2 even for a recognized
product. It does not enable a core patch. Confirm the actual IDE version in About.

## Development

- Edit `css/antigravity-rtl.css` and `src/session.js.in`. Run
  `python3 scripts/build.py generate` then `python3 scripts/build.py check`.
- Release checklist, browser test command, and reproducible ZIP build:
  [docs/verification.md](docs/verification.md).
- [MIT license](LICENSE). No fonts, proprietary IDE files, or personal data are bundled.
