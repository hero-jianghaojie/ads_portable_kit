# ADS Portable Kit

A self-contained knowledge bundle for Keysight ADS / RF work. Copy this whole folder into
another AI environment to get ADS workflows, design rules, RF theory, project handoff cards,
and a theme-filtered memory subset — without any ADS工程数据.

## What is inside
- `skills/` — four ADS skills: ads-em-workflow, ads-load-pull (verified flows) and
  ads-project-workflow, ads-rf-reference (this kit's hub + quick reference).
- `ads_knowledge/` — rules, RF theory, ADS operational reference, literature/lessons/templates.
- `project_cards/` — a registry and five shadow project cards (path + type only).
- `memoir_export/` — ADS-themed memory subset with session IDs/timestamps removed.
- `manifest.json` — file list, sources, and absolute-path flags.

## Quick start
1. Copy `skills/*` into your AI's skill directory (e.g. `<SKILLS_DIR>`).
2. If your AI caches skill catalogs, open a new conversation or restart to discover them.
3. Copy `ads_knowledge/` and `project_cards/` into your workspace.
4. Start a new project from `ads_knowledge/templates/card.md`.
5. Optionally import `memoir_export/ads_topics.json` as hints; re-verify every number.

## Disclaimer
- This is **knowledge and templates**, not an ADS project backup. No .wrk/.ds/.sio/.gdf files included.
- Paths in the bundle use placeholders `<WORKSPACE>`, `<ADS_INSTALL>` — replace them locally.
- Memory entries were true on the source machine; verify before acting.

See `install.md` for detailed steps.


---

## Publication notes

- This repository is the **knowledge and template bundle** only (31 files, ~2.2 MB).
- It contains no ADS project data, datasets, EM models, or large binaries.
- Machine-specific paths, user names, and email addresses in the exported topic data have been replaced with placeholders (`<WORKSPACE>`, `<HOME>`, `<EMAIL>`, `<USER_ID>`, `<GITHUB_USER>`).
- The full ADS project workspace is intentionally excluded; keep it local.
