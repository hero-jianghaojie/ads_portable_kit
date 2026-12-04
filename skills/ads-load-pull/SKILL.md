# ADS Load-Pull Workflow
---
name: ads-load-pull
description: >
  Run load-pull and source-load co-iteration on a Keysight ADS HarmonicBalance load-pull template
  from outside the GUI: export netlist via the live bridge, sweep Gamma points, compute Pout/DE/PAE
  from the .ds dataset, iterate source impedance to self-consistency, extract feasible source-impedance
  polygons, and overlay S11 trajectories on standard Smith charts. Use for ADS load-pull / source-pull /
  large-signal matching / PA design. Triggers: 负载牵引, load pull, 源负载牵引, 可行域, 源阻抗, DE, PAE.
---

Everything below was verified on ADS 2025 Update 2, two workspaces: Study_wrk (Study_lib:HB1Tone_LoadPull)
and F1116_wrk (F1116_lib:HB1Tone_LoadPull_Pad).

## 0. Prerequisites
- Python with keysight is ONLY <HPEESOF_DIR>/tools/python/python.exe. Export HPEESOF_DIR first.
- Live bridge: XML-RPC 127.0.0.1:8765, method run_python(code) runs code in the ADS main thread.
  Bridge auto-follows whichever workspace is open (de.get_open_writable_library_names()).
- Library import: "from keysight.ads.de._core.library import Library" -- NOT db_uu.Library.
- Sim helper: sys.path.insert(0, "<WORKSPACE>/autoADS"); from ads_sim_helper import run_hpeesofsim.
  Each call spawns one hpeesofsim process (~2-3 s startup + ~1 s compute).
- Plot env: set MPLCONFIGDIR to writable dir; matplotlib.use("Agg").

## 1. Pipeline
  1) export netlist -> 2) single-freq load-pull -> 3) source-load iteration
  -> 4) feasible-region polygons -> 5) plots (Smith + impedance plane)
Each stage reads/writes JSON on disk. Never recompute from simulation when only the plot/判据 changed.

## 2. Export netlist via bridge
  import xmlrpc.client as xc
  sv = xc.ServerProxy("http://127.0.0.1:8765", allow_none=True)
  code = """
  import keysight.ads.de as de
  from keysight.ads.de import db_uu
  from keysight.ads.de.db_uu import DesignMode
  d = db_uu.Design("<LIB>", "<CELL>", "schematic", DesignMode.READ_ONLY)
  nl = d.create_netlist()
  open(r"<OUT.net>", "w", encoding="utf-8").write(nl)
  """
  print(sv.run_python(code))
Cell names on disk are encoded (%I%V = IV), but db_uu.Design uses the plain name.

## 3. Template anatomy (verified, both workspaces identical mechanism)
  LoadTuner = LoadArray[iload]
  LoadArray = list(0, indexs11, fg(Z_l_2), fg(Z_l_3), fg(Z_l_4), fg(Z_l_5))
  fg(x) = (x-conj(Z0))/(x+Z0)     # impedance -> reflection coefficient
  Z_s = SrcArray[isrc]; SrcArray = list(Z0, Z_s_fund, ...)
- Inner sweep HB1: real_indexs11; outer Sweep1: imag_indexs11; default 10x10 = 100 Gamma points.
- Source fundamental impedance = Z_s_fund (the ONLY variable for source iteration).
  Z_s_2..Z_s_5 are harmonic terminations -- do NOT touch.
- CRITICAL: RFfreq UNITS DIFFER -- Study_wrk: "RFfreq=1 GHz"; F1116_wrk: "RFfreq=1000 MHz".
  ALWAYS grep ^RFfreq= before rewriting.
- Write-back format: "Z_s_fund =20.5 -j*28.3" (neg imag -j*, pos +j*), real only "Z_s_fund =10 + j*0".
- Dataset blocks: Sweep1.HB1.HB1.HB (per Gamma 6 harmonics; DC freq=0 carries SRC currents),
  aele_1.Sweep1.HB1.HB (P_Load.p at fundamental).
- Dataset filename = TopDesignName: HB1Tone_LoadPull.ds or HB1Tone_LoadPull_Pad.ds -- ls sim/<tag>/, never assume.
- freq has 6 unique values [0,f,2f,...]; DC row freq<1 -> SRC1.i/SRC2.i;
  fundamental abs(freq-f)<1e6 -> P_Load.p (W).

## 4. Metric extraction (per Gamma point)
  i1=mean(real(SRC1.i[DC])), i2=mean(real(SRC2.i[DC]))
  Pdc = Vhigh*abs(i1) + abs(Vlow)*abs(i2)     # Vhigh=28, Vlow=-2.7
  Pout_mW = P_Load.p[fund]*1000
  Pout_dBm = 10*log10(P_Load.p[fund]*1000)     # MUST *1000: p is in W
  PAE = 100*(Pout_W - Pin_W)/Pdc               # Pin_W = 1 W (30 dBm)
  DE  = 100*Pout_W/Pdc                         # DE ~2-5 pts HIGHER than PAE
Grid record layout: [gamma_re, gamma_im, pout_mW, pdc_W, PAE, DE]  (PAE col 4, DE col 5)
Beware W->mW trap: forgetting *1000 gives ~14 dBm instead of ~44 dBm and false FAILs.

## 5. Single-frequency load-pull
Parameterize base netlist, replace RFfreq + pts=100, one run_hpeesofsim per frequency.
Typical 7 freqs (0.5..3.5 step 0.5 GHz), ~3-5 s each, ~25 s total.
Output JSON per freq: {pts, Pmax_dBm, gamma_Pmax, PAEmax, gamma_PAEmax, DEmax}.
Gamma -> Z: Z = Z0*(1+Gamma)/(1-Gamma), Z0=50.

## 6. Source-load co-iteration
  z = initial Z_s_fund (18 / 20.5-j28.3 / 10 ohm)
  repeat:
    run load-pull at z
    k = argmax(PAE or DE) over Gamma grid
    Zload = 50*(1+Gamma[k])/(1-Gamma[k])
    if abs(Zload-z) < 1 ohm: converged; break
    z = Zload
Usually 2-3 iterations. IMPORTANT: self-consistent point (load=source) is NOT necessarily the
PAE-global optimum -- if initial source is already near-optimal, iterating can LOWER PAE
(seen at 2.0/2.5/3.0 GHz). Keep BOTH initial and converged results; use the higher one.

## 7. Feasible-region polygons (DE or PAE threshold & Pout threshold)
Given converged grid per freq and thresholds (e.g. DE>=60% and Pout>=40 dBm):
1. griddata((gre,gim), value, (GX,GY), method="cubic") on dense grid. Col 5=DE, col 4=PAE.
2. VECTORIZED rejection sampling (NOT per-point griddata -- O(1e5 calls) hangs):
   draw N=200000 uniform Gamma candidates in unit circle, evaluate both fields at once,
   keep passing, randomly pick 100.
3. For each candidate Z (Gamma->Z), set as Z_s_fund, run one load-pull, check its BEST
   DE/PAE and BEST Pout still pass. ~6 min per frequency.
4. Collect passing Zs, ConvexHull -> polygon (Gamma plane + impedance plane).
5. Save verify_<tag>.json and polygon_<tag>.json.
Notes:
- Only run frequencies whose converged grid has a real intersection (check dense cell count first).
- Multi-stage scripts must use IDENTICAL dataset path prefixes -- stage A wrote nv2_<tag>_%03d
  but stage B looked for nv<tag>_%03d and gave false 0/0.
- Long runs exceed 10-min tool timeout: launch ops_bash(run_in_background=true), then poll by
  counting sim/<prefix>_* dirs or polygon JSON; NEVER restart (would duplicate sims).

## 8. Plots
- Overlay all freq polygons on ONE Smith chart, distinct colors, semi-transparent fill.
- Standard Smith chart (pattern in _clcl_combo2.py):
  unit circle; constant-r circles center r/(1+r) radius 1/(1+r) labeled on neg real axis;
  constant-x circles center (1,1/x) radius abs(1/x) CLIPPED outside unit circle to nan,
  labeled at ix=(x^2-1)/(x^2+1), iy=2x/(x^2+1); points (0,0) match (1,0) open (-1,0) short;
  hide cartesian ticks; aspect equal.
- S11 overlay: data/<name>_MomUW_a.ds block data, S[1,1] complex, freq in Hz; plot trajectory
  + markers at target freqs; matplotlib.path.Path(pg).contains_points to report membership.
- All figures: English labels, PNG+SVG dual, from saved JSON only.

## 9. Project map
  Study workspace: <WORKSPACE>/autoADS/work/Study_wrk (Study_lib:HB1Tone_LoadPull)
  F1116 workspace: <WORKSPACE>/autoADS/work/F1116_wrk (F1116_lib:HB1Tone_LoadPull_Pad)
  Base netlists: <WORKSPACE>/_lp_new.net (Study), <WORKSPACE>/_f_lp.net (F1116)
  Reference scripts: <WORKSPACE>/_lp_new_iter.py, _lp_new_region_A/B.py, _fde_A/B.py, _clcl_combo2.py
  Sim helper: <WORKSPACE>/autoADS/ads_sim_helper.py

## 10. Pitfall table
  Symptom                          | Cause                          | Fix
  OK 0/0 in verify                 | dataset filename/prefix wrong  | ls sim dir, use TopDesignName, identical prefixes
  Pout ~14 dBm                     | W->mW missing                  | 10*log10(p*1000)
  sampling hangs minutes           | per-point griddata in loop     | vectorize over 200k candidates
  RFfreq off by 1000x              | GHz vs MHz template            | grep ^RFfreq= before rewrite
  AttributeError ndarray no sub    | coord named re shadowed module | name coords gre,gim
  tool timeout kills run           | 10-min cap                     | background job + poll; never restart
  Identifier already declared      | REPL state persists            | use fresh variable name each call
