#!/usr/bin/env python
"""Evaluate a Harmonic Balance sweep and report drain efficiency / output power.

Reads an ADS dataset produced by an HB + ParamSweep run and writes a JSON list
of [f_GHz, Pout_dBm, Pdc_W, DE_percent, Idc_A].

The critical detail: DC bias currents live ONLY in the harmindex == 0 row.
Using the fundamental row's SRC1.i gives 700-1800 % "efficiency".

Example:
    python eval_hb.py --ds run.ds --out de.json --vdd 28 --vg 2.8

Requires the ADS-bundled Python (it imports keysight.ads.dataset) and HPEESOF_DIR.
"""
import argparse
import json
import os
import sys


def pick_block(keys):
    for k in keys:
        if k.endswith(".HB"):
            return k
    for k in keys:
        if "HB" in k.upper():
            return k
    return None


def evaluate(ds_path, vdd, vg, pin=None, ctrl_cols=("SRC1.i", "SRC4.i")):
    import numpy as np
    from keysight.ads import dataset

    d = dataset.open_dataset_for_reading(ds_path)
    blk = pick_block(list(d.keys()))
    if blk is None:
        raise RuntimeError("no HB block in %s (keys: %s)" % (ds_path, list(d.keys())))
    df = d.get(blk).to_dataframe().reset_index()
    cols = set(df.columns)
    id_col, ig_col = ctrl_cols
    if id_col not in cols:
        raise RuntimeError("column %r missing; available: %s" % (id_col, sorted(cols)))
    if "Vload" not in cols or "Iload.i" not in cols:
        raise RuntimeError("Vload / Iload.i missing; cannot compute Pout")

    rows = []
    for fr, g in df.groupby("RFfreq"):
        g2 = g.set_index("harmindex")
        if 0 not in g2.index or 1 not in g2.index:
            continue
        dc = g2.loc[0]
        h1 = g2.loc[1]
        Pout = 0.5 * abs((complex(h1["Vload"]) * np.conj(complex(h1["Iload.i"]))).real)
        idc = abs(complex(dc[id_col]).real)
        igc = abs(complex(dc[ig_col]).real) if ig_col in cols else 0.0
        Pdc = vdd * idc + vg * igc
        if Pdc <= 0:
            continue
        rows.append([
            round(float(fr) / 1e9, 4),
            round(10 * np.log10(Pout * 1000), 3) if Pout > 0 else -999.0,
            round(Pdc, 4),
            round(100.0 * Pout / Pdc, 2),
            round(idc, 4),
        ])
    rows.sort()
    return rows, blk


def summarize(rows, target=None):
    if not rows:
        print("[FAIL] no usable frequency points", flush=True)
        return None
    de = [r[3] for r in rows]
    po = [r[1] for r in rows]
    lo = min(range(len(rows)), key=lambda i: rows[i][3])
    print("  f/GHz   Pout/dBm   Pdc/W     DE%    Idc/A", flush=True)
    for r in rows:
        print("  %5.2f   %8.3f   %6.3f  %6.2f  %6.4f" % tuple(r), flush=True)
    print("  DE min %.2f @ %.2f GHz | mean %.2f | max %.2f | Pout min %.2f dBm" % (
        de[lo], rows[lo][0], sum(de) / len(de), max(de), min(po)), flush=True)
    if target is not None:
        nbad = sum(1 for x in de if x < target)
        print("  points below %.1f%%: %d / %d" % (target, nbad, len(de)), flush=True)
    return de


def main():
    ap = argparse.ArgumentParser(
        description="Compute drain efficiency and output power from an ADS HB dataset.")
    ap.add_argument("--ds", required=True, help="ADS dataset (.ds) from an HB sweep")
    ap.add_argument("--out", default=None, help="write JSON rows here (optional)")
    ap.add_argument("--vdd", type=float, default=28.0, help="drain supply voltage, V (default 28)")
    ap.add_argument("--vg", type=float, default=2.8, help="magnitude of gate supply, V (default 2.8)")
    ap.add_argument("--target", type=float, default=None, help="flag points below this DE percent")
    ap.add_argument("--id-col", default="SRC1.i", help="drain current column (default SRC1.i)")
    ap.add_argument("--ig-col", default="SRC4.i", help="gate current column (default SRC4.i)")
    args = ap.parse_args()

    if not os.path.isfile(args.ds):
        print("[FAIL] dataset not found: " + args.ds, flush=True)
        return 1
    if not os.environ.get("HPEESOF_DIR"):
        print("[WARN] HPEESOF_DIR not set; the keysight package import may fail", flush=True)

    try:
        rows, blk = evaluate(args.ds, args.vdd, args.vg, None, (args.id_col, args.ig_col))
    except Exception as e:
        print("[FAIL] " + type(e).__name__ + ": " + str(e), flush=True)
        return 2

    print("[block] " + str(blk), flush=True)
    summarize(rows, args.target)
    if args.out:
        json.dump(rows, open(args.out, "w"), indent=1)
        print("[saved] " + args.out, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
