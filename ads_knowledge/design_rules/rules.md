# ADS Design Rules (verified conventions)

## Units
- Layout unit: **mm** (millimeter). Do not use mil or micron.
- New layout tech: `lib.create_layout_tech_std_ads("mm", 1000)` (0.001 mm resolution).
- Existing library units: change only via GUI Technology Setup -> Layout Units. Programmatic change causes tech graph conflicts.

## Naming (hard gate)
- Folder (workspace directory) may be Chinese.
- Library / cell / view / net / port / variable / dataset names: **ASCII only**, lowercase + digits + underscore.
- Workspace PATH must be all ASCII. Chinese names/paths break netlist generation in hpeesofsim and Momentum.

## Optimized parameters
- Write back with `%.1f` (2.771 -> 2.8, 0.6588 -> 0.7, 65.6 -> 65.6, R3 300 -> 300.0).
- Report/table values use the same 1 decimal.
- Exception: metric numbers (DE%, Pout dBm, distance Ohm) keep natural precision (usually 1-2 decimals).
- After rounding, re-check hard constraints (e.g. TL length > 3mm: 3.05 rounds to 3.0 and violates; use 3.1).
- Keep `tune{}` / `notune{}` annotations when writing back.

## Figures
- Report figures: English labels only (matplotlib default font has no CJK).
- PNG + SVG dual output; SVG for paper, PNG for slides.
- Plot from saved JSON/CSV, never re-run simulation just to change a plot.
- Different units never share an axis (use twinx() or split).
- >= 3 decades -> log axis.
- Comparison figures: never invent upper bounds; mark unknown as >= or ~ with source.
- Decomposition data -> stacked/grouped bars.
- Every data table must have a corresponding figure.

## Efficiency accounting
- DC row `harmindex==0` for Pdc (`SRC1.i`, `SRC4.i`); fundamental row for Pout (`P_Load.p` W).
- PAE = (Pout - 1)/Pdc ; DE = Pout/Pdc. HB final: Order=5, MaxOrder=6, FundOversample=16.
