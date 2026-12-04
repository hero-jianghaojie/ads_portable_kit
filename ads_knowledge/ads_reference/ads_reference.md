# ADS Reference (operational)

## Python environment
- keysight Python exists only in ADS-bundled Python: `<HPEESOF_DIR>/tools/python/python.exe`.
- Export `HPEESOF_DIR` first or `RuntimeError: HPEESOF_DIR must be set`.
- Library import: `from keysight.ads.de._core.library import Library` (NOT db_uu.Library).
- Live bridge: XML-RPC 127.0.0.1:8765, `run_python(code)` runs in ADS main thread.

## Offline Momentum EM
- `adsMomWrapper.bat -O -3D` then `-CD`; no GUI, no AEL.
- `proj.opt` must keep CRLF; LF silently skips DS_DIR -> `Could not create dataset`.
- Copy `emSetup_MoM` with `substrates/`, `.variables`, `momentum.cfg` or `ios_base::failbit`.

## Dataset reading
- Dotted columns: `Iload.i`, `SRC1.i`, `P_Load.p`.
- DC row: `harmindex==0`; fundamental row: `harmindex==1`.
- `P_Load.p` in W; dBm = 10*log10(1000*W).

## Geometry
- Real copper shape from `proj.gdf`; `layout.oa` Polygon has no outline and bbox reads meanders as solid blocks.
- Use union-find to connect segment endpoints into islands.

## Variant dedup
- `md5sum */em%Model/data.000.sio` before screening OMN variants.
- Empty shell copies often share the original's EM data.
