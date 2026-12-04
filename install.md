# Install & Use (for another AI environment)

## 1. Skills
Copy each subdirectory of `skills/` into your AI's skill directory. Each has a SKILL.md
with frontmatter (name + description + triggers). Do not rename directories. Suggested set:
- ads-em-workflow — offline Momentum EM, HB drain efficiency, proj.gdf geometry.
- ads-load-pull — load/source pull, feasible regions, Smith charts.
- ads-project-workflow — project folder skeleton, CARD.md handoff, wrap-up routine.
- ads-rf-reference — DE/PAE definitions, HB settings, filter/ matching theory index.

If a newly copied skill is reported "unknown" in-session, open a new conversation — the
skill catalog is refreshed at session boundaries.

## 2. Knowledge base
Copy `ads_knowledge/` to a stable path in your workspace. It is documentation, not
auto-loaded context. Reference the specific file you need from a skill or task prompt.
`design_rules/rules.md` is the mandatory convention sheet (mm, ASCII names, 1-decimal
parameters, dual-format figures).

## 3. Project cards
Copy `project_cards/` and add a row per real project to `_REGISTRY.md`. Fill the CARD.md
from `ads_knowledge/templates/card.md`. The five bundled cards are shadows (path + type
only) from the source machine; replace or ignore them.

## 4. Memory subset
`memoir_export/ads_topics.json` contains ADS-themed memory entries with source session
IDs and timestamps removed. Import selected entries into your AI's own memory if supported,
then verify numbers and paths against your actual workspace.

## 5. Verify the bundle
Run the checks in `manifest.json` notes: four skill SKILL.md files with valid frontmatter,
no .wrk/.ds/.sio/.gdf files, absolute paths only as placeholders.
