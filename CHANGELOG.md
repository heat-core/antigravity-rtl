# Changes

## 2.0.0-rc.2 · not published

- Report the marketed IDE version separately from workbench/package identifiers.
  Verified against the official 2.10.0 Linux distribution; no compatibility or
  UI acceptance is implied by package metadata.
- Record native Windows PowerShell fixture evidence separately from the still
  open real-IDE chat and rule-discovery gate.

## 2.0.0-rc.1 · not published

**Breaking:** Installation no longer modifies shipped IDE assets, user-global rules
or GEMINI.md. The old Python installer exits without side effects. Existing 1.x
patches are not automatically migrated or overwritten. Read the upgrade notes.

- Offline, user-toggled, narrowly scoped mixed-direction chat preview from a single
  CSS/template source. Keeps code LTR, respects explicit direction, and handles
  newly rendered paragraphs. No external font fetch.
- New optional project-local rule with plan, status, explicit conflict handling,
  rollback and a zero-write dry run. PowerShell wrappers forward exit status.
- Offline bilingual fixture, real Chromium before/after evidence, CLI and browser
  tests, reported-only build metadata and deterministic candidate packaging.
- Real IDE acceptance on a named build is pending; this is **not** a stable-release claim.

The original 1.1.0 source baseline is [16432cf](https://github.com/heat-core/antigravity-rtl/tree/16432cf589ced8ff3eeb8401d162b94757a16db3).
