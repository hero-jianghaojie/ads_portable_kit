#!/usr/bin/env python
"""Extract real copper geometry from a Momentum proj.gdf file.

Why not layout.oa: on ADS 2025 Polygon.get_outline() and .get_centerline() both
raise "Cannot get outline from shape", and each polygon's bbox collapses a
meander into one solid rectangle. proj.gdf holds the actual segments Momentum
solves on, so parse it directly and union-find the endpoints to recover the
physically continuous copper islands.

Output JSON:
    {"rects":  [[x0, y0, x1, y1], ...],      # per-segment-pair bbox per island
     "islands": [{"n": 1234, "bbox": [...], "segs": 2038}, ...],
     "n_segments": 7723,
     "bbox": [xmin, ymin, xmax, ymax]}
"""
import argparse
import json
import os
import re
import sys

PATTERN = re.compile(
    r"ADD\s+(\S+)\s+:W([\d.]+)\s+(-?[\d.]+),(-?[\d.]+)\s+(-?[\d.]+),(-?[\d.]+);")


def parse_segments(path):
    segs = []
    layer_count = {}
    for ln in open(path, encoding="utf-8", errors="replace"):
        m = PATTERN.match(ln.strip())
        if not m:
            continue
        layer = m.group(1)
        layer_count[layer] = layer_count.get(layer, 0) + 1
        a = (round(float(m.group(3)), 4), round(float(m.group(4)), 4))
        b = (round(float(m.group(5)), 4), round(float(m.group(6)), 4))
        segs.append((a, b))
    return segs, layer_count


def islands(segs):
    parent = {}

    def find(x):
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for a, b in segs:
        if a not in parent:
            parent[a] = a
        if b not in parent:
            parent[b] = b
    for a, b in segs:
        union(a, b)

    groups = {}
    for a, b in segs:
        groups.setdefault(find(a), []).append((a, b))

    out = []
    for key, ss in groups.items():
        xs = [p[0] for s in ss for p in s]
        ys = [p[1] for s in ss for p in s]
        out.append({"segs": len(ss),
                    "bbox": [round(min(xs), 3), round(min(ys), 3),
                             round(max(xs), 3), round(max(ys), 3)]})
    out.sort(key=lambda d: -d["segs"])
    for i, d in enumerate(out, 1):
        d["n"] = i
    return out


def main():
    ap = argparse.ArgumentParser(
        description="Parse a Momentum proj.gdf into rectangles, ports and copper islands.")
    ap.add_argument("--gdf", required=True, help="path to proj.gdf")
    ap.add_argument("--pin", default=None, help="optional proj.pin (XML) to attach port coordinates")
    ap.add_argument("--out", default=None, help="write JSON here (default: stdout summary only)")
    ap.add_argument("--min-segs", type=int, default=1, help="drop islands with fewer segments")
    args = ap.parse_args()

    if not os.path.isfile(args.gdf):
        print("[FAIL] gdf not found: " + args.gdf, flush=True)
        return 1
    segs, layers = parse_segments(args.gdf)
    if not segs:
        print("[FAIL] no ADD lines parsed; is this really a proj.gdf?", flush=True)
        return 1

    isl = islands(segs)
    isl = [d for d in isl if d["segs"] >= args.min_segs]
    xs = [p[0] for s in segs for p in s]
    ys = [p[1] for s in segs for p in s]
    bbox = [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)]

    print("[gdf] %d segments on layers %s" % (len(segs), layers), flush=True)
    print("[bbox] x %.2f..%.2f  y %.2f..%.2f" % (bbox[0], bbox[2], bbox[1], bbox[3]), flush=True)
    print("[islands] %d" % len(isl), flush=True)
    for d in isl[:20]:
        b = d["bbox"]
        print("  #%-3d segs=%-5d x %7.2f..%7.2f w%6.2f | y %7.2f..%7.2f h%6.2f" % (
            d["n"], d["segs"], b[0], b[2], b[2] - b[0], b[1], b[3], b[3] - b[1]), flush=True)

    pins = []
    if args.pin and os.path.isfile(args.pin):
        txt = open(args.pin, encoding="utf-8", errors="replace").read()
        for m in re.finditer(
                r"<name>([^<]+)</name>.*?<x>([-\d.eE+]+)</x>\s*<y>([-\d.eE+]+)</y>",
                txt, re.S):
            pins.append({"n": m.group(1),
                         "x": round(float(m.group(2)) * 1000.0, 3),
                         "y": round(float(m.group(3)) * 1000.0, 3)})
        print("[pins] %d parsed from %s" % (len(pins), os.path.basename(args.pin)), flush=True)

    if args.out:
        json.dump({"rects": [d["bbox"] for d in isl],
                   "islands": isl,
                   "pins": pins,
                   "n_segments": len(segs),
                   "bbox": bbox}, open(args.out, "w"), indent=1)
        print("[saved] " + args.out, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
