# RF Theory Notes

## Efficiency definitions
Drain efficiency DE = Pout / Pdc. Power-added efficiency PAE = (Pout - Pin) / Pdc = (Pout - 1 mW) / Pdc
when Pin = 1 mW. DE is typically 2-5 percentage points higher than PAE at the same bias.
Correct Pdc requires the DC harmonic index (harmindex == 0) current; using the fundamental
current produces false efficiencies of 700-1800%.

## Matching quality factor
The Q of a matching network trades bandwidth against loss: higher loaded Q gives narrower band
and higher sensitivity to component tolerance. Broadband matching uses multi-section
transformers or resistively terminated networks, verified with S-parameter sweeps.

## Filter design chain (documented FASOLR example, secondary source)
g-values -> series/shunt LC ladder -> J-inverters -> inductance-only network ->
single resonator physical sizing -> EM extraction of coupling k -> tapped resonator Qext.
Band-pass topology must be confirmed before optimization: a directly fed ring can produce
band-stop (double notch) instead of band-pass.

## Smith chart conventions
- Standard Smith chart: no frame spines, no tick labels, no Re()/Im() axis labels in report plots.
- Load/source trajectories and S11 overlays share the same normalization (Z0 = 50 Ohm typical).
- Load-pull / source-pull grids are sampled in Gamma plane; convert to impedance only for reporting.

## Provenance
All numbers here come from verified project memory. Unverified values are not recorded.
