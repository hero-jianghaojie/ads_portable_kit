---
name: ads-rf-reference
description: >
  Fast radio-frequency reference for ADS work: efficiency definitions (DE/PAE), DC-current
  extraction for Pdc, Harmonic Balance accuracy settings, load-pull basics, filter prototype
  flow, matching quality factor, and Smith-chart conventions. Use when a question is about
  RF formulas, efficiency accounting, or design theory rather than tool mechanics.
  Triggers: 射频公式, 效率口径, DE, PAE, 负载牵引原理, 滤波器设计, 匹配, Smith 图.
---

# ADS RF Reference

This skill is a short index. Full notes live in `ads_knowledge/rf_theory/` and
`ads_knowledge/ads_reference/`; copy those folders alongside this skill.

## Efficiency (verified on ADS HB datasets)
- Pdc uses the DC operating-point row: `harmindex==0`, currents `SRC1.i`/`SRC4.i`.
  Using the fundamental row gives false 700-1800% efficiency.
- Pout from fundamental row `P_Load.p` in W; dBm needs *1000.
- PAE = (Pout - 1) / Pdc ; DE = Pout / Pdc (DE is typically 2-5 points higher than PAE).
- HB final: Order=5, MaxOrder=6, FundOversample=16; order 3 underestimates DE by 0.5-1.0 points.

## Load-pull / matching
- Grid columns: [re, im, pout_mW, pdc, PAE, DE].
- Self-consistent convergence point is not necessarily the PAE optimum; keep initial/converged
  point when comparing.
- Feasible source-impedance region = griddata cubic spline + vectorized rejection sampling
  (~200k candidates) + ~100 verifications + ConvexHull.
- Keep path prefixes identical between stages or results become false 0/0.

## Filter design chain (documented example)
g-values -> series/shunt LC -> J-inverters -> inductance-only network -> resonator sizing ->
EM-extracted coupling k -> tapped resonator Qext. Verify the topology produces band-pass,
not band-stop, before optimizing.

## Smith chart conventions
- Standard Smith chart: no spines, no tick labels; keep Re()/Im() axis labels off in report plots.
- Source/load trajectories and S11 overlays should use the same chart normalization.

## See also
- ads-em-workflow: how to run EM/HB and read datasets.
- ads-load-pull: how to sweep and iterate.
- design_rules/rules.md: mm, ASCII naming, 1-decimal parameters, dual-format figures.
