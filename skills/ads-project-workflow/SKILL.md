---
name: ads-project-workflow
description: >
  Central workflow for organizing Keysight ADS projects into isolated folders with a one-page
  CARD.md handoff, a _REGISTRY.md index, and reusable knowledge promoted into skills or a
  knowledge base. Use when starting a new ADS project, resuming one in a fresh AI session,
  wrapping up a project, or deciding where ADS/RF knowledge should live.
  Triggers: 新 ADS 项目, 开项目, 项目交接, 项目收尾, 整理 ADS 项目, 续做, CARD.md.
---

# ADS Project Workflow

## When to use
- Starting a new PA / filter / matching project in ADS.
- Resuming a project in a new AI conversation without reading the old chat.
- Wrapping up a project so another AI (or the same AI later) can continue from a single card.

## Three-layer knowledge split
| Kind | Carrier | Loaded how | Promotion rule |
|---|---|---|---|
| Operating flow (load-pull, EM, HB, plotting) | skill | only on trigger | verified flow -> skill directly |
| Theory / reference / literature / long tables | ads_knowledge/ | referenced on demand | archive by topic with source |
| One project's facts, numbers, decisions | CARD.md + project-level memoir | read the card | never into global knowledge |

## Directory skeleton (new project)
```
ads_projects/<project_id>/
  CARD.md          # one-page handoff (required)
  workspace/       # ADS .wrk; library/cell/view/net names ASCII
  scripts/         # generation, simulation, plotting (ASCII filenames)
  data/            # JSON / CSV / .ds / s2p
  figures/         # PNG + SVG
  docs/            # reports, notes
  deliverable/     # final package
```
project_id: lowercase ASCII + digits + underscores, e.g. f1116_pa, bt_classf_bpf.
Folder display name may be Chinese; library/cell/view/net/port/variable/dataset names and workspace PATH must be ASCII.

## CARD.md required fields
Project ID, type, target metrics, workspace path, key files, completed conclusions (with units),
open problems, next actions, reusable-experience candidates, last updated.

## Open / resume
1. Read the single `_REGISTRY.md` row and that project's `CARD.md`.
2. Set the conversation working directory to the project folder so project-level memoir is isolated.
3. Load only the skills the task actually needs (ads-em-workflow, ads-load-pull, ads-rf-reference).
4. Do not read the previous full conversation; the card plus skills are the handoff.

## Wrap up
1. Update `CARD.md` with conclusions, numbers, and next actions.
2. Update `_REGISTRY.md` one-line status.
3. Propose reusable experience: into a skill if flow-like and reused >=2 times, else into
   `ads_knowledge/lessons/` with source and applicability.
4. End the conversation. Only one conversation writes a card at a time.

## Hard conventions (from established ADS practice)
- Units: mm. New layout tech: `lib.create_layout_tech_std_ads("mm", 1000)`; existing libs change units only in GUI.
- Optimized parameters written back with `%.1f` (e.g. 2.771->2.8), keep `tune{}/notune{}` annotations, re-check hard constraints after rounding.
- Efficiency: Pdc from DC row `harmindex==0` (`SRC1.i`/`SRC4.i`); PAE=(Pout-1)/Pdc, DE=Pout/Pdc.
- HB final settings: Order=5, MaxOrder=6, FundOversample=16.
- Plots: English labels, PNG+SVG, from saved JSON, no shared axis for different units, log axis over >=3 decades, no invented upper bounds; every data table has a figure.
- Never move existing ADS workspaces containing absolute paths without a reference check first.

## Related skills
- ads-em-workflow: offline Momentum EM, HB efficiency, proj.gdf geometry.
- ads-load-pull: load/source pull, feasible regions, Smith charts.
- ads-rf-reference: theory and definitions; details live in ads_knowledge/.
