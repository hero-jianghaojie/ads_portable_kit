---
name: ads-em-workflow
description: >
  Operate Keysight ADS 2025 from outside the GUI: run Momentum EM offline from a geometry
  file, evaluate Harmonic Balance for drain efficiency and output power, extract real copper
  geometry from proj.gdf, and start the live XML-RPC bridge only when GUI APIs are truly
  needed. Use for ADS layout / Momentum / EM / HB / PA / filter work.
  Triggers: ADS layout, Momentum, EM 仿真, HB, DE, 漏极效率, 版图, 功率放大器, 滤波器.
---

# ADS EM Workflow

Everything below was verified on ADS 2025 Update 2 on this machine. Commands are copy-paste ready.

## 0. Environment preconditions

| Item | Value |
|---|---|
| `HPEESOF_DIR` | `<ADS_INSTALL>` (adjust to your install) |
| Python with `keysight` | **only** `<HPEESOF_DIR>/tools/python/python.exe` — the system Python310 has no `keysight` package |
| Layout units | millimetre (mm); new libraries use `lib.create_layout_tech_std_ads("mm", 1000)` |
| Naming | library / cell / view / net / port / variable names must be ASCII; the **workdir path** must also be ASCII |

Two hard rules:

1. `import keysight.ads.de` fails with `RuntimeError: HPEESOF_DIR must be set.` unless `HPEESOF_DIR` is exported first.
2. ADS GUI and the API cannot both write the same cell; if the GUI has the design open, `DesignMode.APPEND` silently becomes read-only.

## 1. Two routes, pick the cheap one

| Route | Needs GUI | Needs AEL | Use when |
|---|---|---|---|
| **A: live bridge** (XML-RPC on 8765) | yes | yes | you must edit schematics / read live GUI state |
| **B: offline Momentum CLI** | **no** | **no** | 95% of EM work — layout sweeps, S-parameters, EM models |

Route A lives in the sibling skill `starting-ads-live-bridge` (bridge server `ads_live_server.py`, client `pb.py`). Read that one only if route B cannot do the job.

Route B is what follows.

## 2. Offline Momentum recipe (route B)

### 2.1 Prepare a project directory

Copy a **complete** `emSetup_MoM` directory from a working cell. `proj.*` alone is not enough — geometry processing fails with `ios_base::failbit set: iostream stream error` if these are missing:

```
substrates/        .variables        momentum.cfg
```

Then delete the stale mesh and result files so Momentum re-meshes:

```
rm -f proj.msh proj.msb proj.mmd proj.ovm proj.sab proj.sio proj.sam proj.sta proj.qas proj.log
```

### 2.2 Write `proj.gdf` (the geometry)

One segment per line. First line `UNITS MM,1000;`, last line `SAVE;`, layers are `L1`:

```
UNITS MM,1000;
$$
ADD L1 :W0.000 0.000,-5.000 20.000,-5.000;
ADD L1 :W0.000 20.000,-5.000 20.000,-3.400;
SAVE;
```

A rotated rectangle needs its four edges as four separate segments. A 79-rectangle board becomes ~316 segments; ADS's own file for the same layout is 7738 segments (it keeps heal/simplification detail) — both are electrically equivalent, see validation below.

### 2.3 Keep `proj.opt` CRLF

**This is the single most expensive trap.** Rewriting `proj.opt` with LF line endings makes Momentum print `Unable to parse line NN in options file`, **silently skip `DS_DIR`**, and later fail with `Could not create dataset`. Patch it line by line and re-emit with `chr(13)+chr(10)`:

```python
raw = open(opt, 'rb').read().decode('utf-8', 'replace')
lines = raw.split(chr(13) + chr(10))
# ... replace DS_DIR / DS_NAME lines ...
open(opt, 'wb').write((chr(13) + chr(10)).join(lines).encode('utf-8'))
```

### 2.4 Set the frequency sweep in `proj.sti` (not `proj.plan`)

```
START 1.5 STOP 7.0 STEP 0.1,
```

Do **not** append `LIN;` — Momentum exits with status 1 in about 2 s.

### 2.5 Run

```bash
export HPEESOF_DIR='<ADS_INSTALL>'
export PROCESSOR_ARCHITECTURE=amd64
export SIMARCH=win32_64
export PATH="$HPEESOF_DIR/bin:$HPEESOF_DIR/bin/win32_64:$HPEESOF_DIR/Momentum/2025.20/win32_64/bin:$PATH"
"$HPEESOF_DIR/bin/adsMomWrapper.bat" -O -3D --dsName=<tag> --dsDir=<dir>/out proj proj
# -3D writes only proj.sio; generate the dataset next:
"$HPEESOF_DIR/bin/adsMomWrapper.bat" -CD --dsName=<tag> --dsDir=<dir>/out proj proj
```

Timings measured on this machine: matrix 3673, 56 frequencies 1.5–7 GHz → **1 min 22 s** for `-O -3D`, plus ~2 s for `-CD`.

### 2.6 Validation that this channel is trustworthy

Rebuilt gdf (316 segments) vs ADS native gdf (7738 segments) on the same layout, same substrate:

| Quantity | in band 1.6–2.6 GHz | worst over 1.5–7 GHz |
|---|---|---|
| \|ΔS11\| | **0.010 dB** | 1.59 dB (at 1.5 GHz, high-impedance state) |
| \|ΔS21\| | **0.010 dB** | 2.33 dB (same edge) |

⇒ a self-built gdf is electrically equivalent for in-band work. Out-of-band the structure is near-singular and very mesh sensitive; do not read absolute out-of-band levels.

## 3. Geometry extraction

**Do not** try to read real copper from `layout.oa`. `Polygon.get_outline()` and `.get_centerline()` both raise `Cannot get outline from shape` on ADS 2025, and each polygon's `bbox` is just its bounding box — a tall meander reads as one solid rectangle.

Parse `proj.gdf` instead, then union-find the segment endpoints to recover connected copper islands:

```python
import re
segs = []
for ln in open(gdf):
    m = re.match(r'ADD\s+(\S+)\s+:W([\d.]+)\s+(-?[\d.]+),(-?[\d.]+)\s+(-?[\d.]+),(-?[\d.]+);', ln.strip())
    if m:
        segs.append(((float(m.group(3)), float(m.group(4))),
                     (float(m.group(5)), float(m.group(6)))))
# union-find on rounded points -> connected components -> one bbox per island
```

A rectangle built from 4 edge segments shares its corner points exactly, so union-find groups the whole island correctly. Each component is one physically continuous piece of copper.

## 4. Harmonic Balance and drain efficiency

### 4.1 Controller settings

| Parameter | Value | Why |
|---|---|---|
| `Order[1]` | **5** | order 3 biases DE low by 0.5–1.0 points on a compressed PA |
| `MaxOrder` | 6 | one harmonic of headroom |
| `FundOversample` | 16 | waveform accuracy at compression |

### 4.2 Computing DE — the pitfall that produces nonsense

The dataset from a HB sweep is indexed by `RFfreq`, `Pin`, `harmindex`. The **DC bias currents live in the `harmindex == 0` row only**; the fundamental row's `SRC1.i` is an AC small-signal current.

```python
Pout = 0.5 * abs((Vload * conj(Iload)).real)          # harmindex == 1 row
Idc  = abs(complex(dc['SRC1.i']).real)                # harmindex == 0 row
Pdc  = Vd * Idc + abs(Vg) * abs(complex(dc['SRC4.i']).real)
DE   = 100 * Pout / Pdc
```

Using the fundamental row gives 700–1800 % efficiency. This is the single most common mistake.

Column names carry the dot: `Iload.i`, `SRC1.i`, `Iin.i` — there is no plain `Iload` column. And on the `harmindex == 0` row the `freq` column is 0; take the frequency from the index `RFfreq`.

## 5. Trap table

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'keysight'` | using system Python | use `<HPEESOF_DIR>/tools/python/python.exe` |
| `RuntimeError: HPEESOF_DIR must be set.` | env not exported into the subprocess | pass `env=` explicitly to `subprocess.run` |
| `Unable to parse line NN ... DS_DIR skipped` | `proj.opt` written with LF | keep CRLF |
| `Could not create dataset` after `-3D` | `-3D` never writes `.ds` | run `-CD` after it |
| `ios_base::failbit set: iostream stream error` | `substrates/` or `.variables` missing | copy the whole `emSetup_MoM` |
| `Did not find AEL word ...` | the AEL vocabulary needs a design window open in the GUI | route B instead, or open the design |
| `Attempt to save a read-only design` | GUI holds the cell | `close_workspace()` then `open_workspace()` |
| Cell shows `[Missing]` in the tree | no `symbol` view | cosmetic; the data on disk is fine |
| `Library.is_writable()` raises | it is a **property** | use `.is_writable` |
| New cell vanishes after creation via API | `create_cell` + `create_view` but no `save_design()` | always call `d.save_design()`; then delete the orphan `*.cdslck` |
| `json.load` fails with `UnicodeDecodeError: 'gbk'` | data file contains non-ASCII, system Python defaults to GBK | keep machine-readable data ASCII, or pass `encoding='utf-8'` |

## 6. Project map

| What | Where |
|---|---|
| main PA workdir | `<WORKSPACE>/autoADS/work/ADS_Auto1_wrk` |
| main library | `ADS_Auto_lib` |
| EM setup template (complete, working) | `simulation/ADS_Auto_lib/b1_u1/layout/emSetup_MoM` |
| geometry JSON of an OMN | `<WORKSPACE>/autoADS/_lbq2/u1_geo.json` (polys + pins) |
| offline EM runner reference | `<WORKSPACE>/autoADS/_lbq2/run_em_cli_btbpf1.py` |
| bridge server / client | `<WORKSPACE>/autoADS/ads_tools/ads_live_server.py`, `<WORKSPACE>/autoADS/pb.py` |
| filter line of work | `Desktop/ADS/ADS-AI/work`, library `MyLibrary1_lib:lbq1` |

Cell families in `ADS_Auto_lib`: `b1` (baseline OMN), `b1_u1` / `b1_u1_v1` / `b1_z6` / `b1_z6_v1` (variants), `y11` / `y11_opt` / `y11_opt_v1` (three test benches that differ only in which OMN they instantiate). **Before screening variants, dedupe by `md5sum */em%Model/data.000.sio`**: several copied cells carry identical EM data and produce byte-identical results.

## 7. Scripts in this skill

| Script | Purpose |
|---|---|
| `run_em.py` | geometry JSON + template `emSetup_MoM` → Momentum → `.ds` |
| `eval_hb.py` | netlist + HB sweep → DE / Pout JSON |
| `extract_geometry.py` | `proj.gdf` → rectangles, ports, connected components |

Run any of them with `--help` for the full parameter list. None of them imports matplotlib except the optional `--plot` flag.
