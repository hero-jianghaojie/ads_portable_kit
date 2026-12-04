#!/usr/bin/env python
"""Run an ADS Momentum EM simulation offline from a geometry JSON.

No ADS GUI and no AEL are required. The script copies a complete emSetup_MoM
template, regenerates proj.gdf from the geometry, keeps proj.opt CRLF, sets the
sweep in proj.sti, then calls adsMomWrapper twice (-O -3D then -CD).

Geometry JSON schema (mm):
    {"rects": [[x0, y0, x1, y1], ...],
     "pins":  [{"n": "P1", "x": 0.0, "y": 0.0}, ...]}

Example:
    python run_em.py --geo u1.json --template <wrk>/simulation/LIB/CELL/layout/emSetup_MoM --work ./run1 --freq 1.5:7.0:0.1

Exit codes: 0 ok, 1 bad input, 2 momentum failed, 3 dataset missing.
"""
import argparse
import os
import shutil
import subprocess
import sys

SKIP_COPY = {
    "proj.gdf", "proj.log", "proj.sio", "proj.sam", "proj.sta", "proj.qas",
    "proj.msh", "proj.msb", "proj.mmd", "proj.ovm", "proj.sab",
}
CRLF = chr(13) + chr(10)


def parse_freq(spec):
    parts = spec.split(":")
    if len(parts) != 3:
        raise ValueError("--freq must be START:STOP:STEP, got %r" % spec)
    return [float(x) for x in parts]


def load_geo(path):
    import json
    data = json.load(open(path, encoding="utf-8"))
    if "rects" in data:
        rects = data["rects"]
    elif "polys" in data:
        rects = []
        for p in data["polys"]:
            xs = [q[0] for q in p]
            ys = [q[1] for q in p]
            rects.append([min(xs), min(ys), max(xs), max(ys)])
    else:
        raise ValueError("geometry JSON needs 'rects' or 'polys'")
    return rects, data.get("pins", [])


def write_gdf(path, rects):
    lines = ["UNITS MM,1000;", "$$"]
    for r in rects:
        x0, y0, x1, y1 = r[0], r[1], r[2], r[3]
        if abs(x1 - x0) < 1e-9 or abs(y1 - y0) < 1e-9:
            continue
        c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        for i in range(4):
            a, b = c[i], c[i + 1]
            lines.append("ADD L1 :W0.000 %.3f,%.3f %.3f,%.3f;" % (a[0], a[1], b[0], b[1]))
    lines.append("SAVE;")
    with open(path, "w", newline=chr(10)) as f:
        f.write(chr(10).join(lines) + chr(10))
    return len(lines) - 3


def patch_opt(path, ds_dir, ds_name):
    raw = open(path, "rb").read().decode("utf-8", "replace")
    out = []
    for ln in raw.split(CRLF):
        s = ln.strip()
        if s.startswith("DS_DIR"):
            ln = 'DS_DIR "' + ds_dir + '";'
        elif s.startswith("DS_NAME"):
            ln = 'DS_NAME "' + ds_name + '";'
        out.append(ln)
    with open(path, "wb") as f:
        f.write(CRLF.join(out).encode("utf-8"))


def write_sti(path, f0, f1, step):
    line = "START %g STOP %g STEP %g," % (f0, f1, step)
    with open(path, "wb") as f:
        f.write(line.encode("utf-8") + CRLF.encode("utf-8"))


def build_env(ads):
    e = dict(os.environ)
    e["HPEESOF_DIR"] = ads
    e["PROCESSOR_ARCHITECTURE"] = "amd64"
    e["SIMARCH"] = "win32_64"
    parts = [os.path.join(ads, "bin"), os.path.join(ads, "bin", "win32_64")]
    mom = os.path.join(ads, "Momentum")
    if os.path.isdir(mom):
        for ver in sorted(os.listdir(mom), reverse=True):
            p = os.path.join(mom, ver, "win32_64", "bin")
            if os.path.isdir(p):
                parts.append(p)
                break
    e["PATH"] = ";".join(parts) + ";" + e.get("PATH", "")
    return e


def run_wrapper(ads, proj_dir, extra, tag, out_dir):
    wrapper = os.path.join(ads, "bin", "adsMomWrapper.bat")
    if not os.path.isfile(wrapper):
        print("[FAIL] adsMomWrapper.bat not found at " + wrapper, flush=True)
        return 99, ""
    cmd = [wrapper] + extra + ["--dsName=" + tag, "--dsDir=" + out_dir, "proj", "proj"]
    r = subprocess.run(cmd, cwd=proj_dir, env=build_env(ads), capture_output=True, text=True)
    tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-8:]
    return r.returncode, chr(10).join(tail)


def main():
    ap = argparse.ArgumentParser(
        description="Run ADS Momentum offline from a geometry JSON (no GUI, no AEL).")
    ap.add_argument("--geo", required=True, help="geometry JSON with rects/polys in mm")
    ap.add_argument("--template", required=True, help="a COMPLETE emSetup_MoM directory to copy")
    ap.add_argument("--work", required=True, help="working directory for this run")
    ap.add_argument("--tag", default=None, help="dataset name (default: basename of --work)")
    ap.add_argument("--freq", default="1.5:7.0:0.1", help="START:STOP:STEP in GHz")
    ap.add_argument("--ads", default=os.environ.get("HPEESOF_DIR", ""), help="ADS install root")
    ap.add_argument("--keep", action="store_true", help="do not wipe --work before starting")
    args = ap.parse_args()

    if not args.ads or not os.path.isdir(args.ads):
        print("[FAIL] ADS root not found; pass --ads or set HPEESOF_DIR", flush=True)
        return 1
    if not os.path.isdir(args.template):
        print("[FAIL] template directory not found: " + args.template, flush=True)
        return 1
    missing = [n for n in ("substrates", ".variables", "momentum.cfg")
               if not os.path.exists(os.path.join(args.template, n))]
    if missing:
        print("[FAIL] template incomplete, missing: " + ", ".join(missing), flush=True)
        print("       Momentum will fail with ios_base::failbit; copy the whole emSetup_MoM.", flush=True)
        return 1

    tag = args.tag or os.path.basename(os.path.abspath(args.work))
    try:
        f0, f1, step = parse_freq(args.freq)
    except ValueError as e:
        print("[FAIL] " + str(e), flush=True)
        return 1

    work = os.path.abspath(args.work)
    if os.path.isdir(work) and not args.keep:
        shutil.rmtree(work)
    os.makedirs(work, exist_ok=True)
    out_dir = os.path.join(work, "out")

    copied = 0
    for fn in os.listdir(args.template):
        src = os.path.join(args.template, fn)
        dst = os.path.join(work, fn)
        if os.path.isdir(src):
            if not os.path.isdir(dst):
                shutil.copytree(src, dst)
            copied += 1
        elif fn not in SKIP_COPY:
            shutil.copy2(src, dst)
            copied += 1
    print("[copy] %d entries from template" % copied, flush=True)

    try:
        rects, _pins = load_geo(args.geo)
    except Exception as e:
        print("[FAIL] geometry: " + str(e), flush=True)
        return 1
    nseg = write_gdf(os.path.join(work, "proj.gdf"), rects)
    print("[gdf] %d rectangles -> %d segments" % (len(rects), nseg), flush=True)

    out_bs = out_dir.replace("/", chr(92))
    patch_opt(os.path.join(work, "proj.opt"), out_bs, tag)
    write_sti(os.path.join(work, "proj.sti"), f0, f1, step)
    print("[opt] sweep %g..%g step %g GHz" % (f0, f1, step), flush=True)

    print("[run] -O -3D", flush=True)
    rc, tail = run_wrapper(args.ads, work, ["-O", "-3D"], tag, out_bs)
    if rc != 0:
        print("[FAIL] momentum rc=%d" % rc, flush=True)
        print(tail, flush=True)
        return 2

    os.makedirs(out_dir, exist_ok=True)
    print("[run] -CD", flush=True)
    rc, tail = run_wrapper(args.ads, work, ["-CD"], tag, out_bs)
    if rc != 0:
        print("[FAIL] dataset rc=%d" % rc, flush=True)
        print(tail, flush=True)
        return 2

    ds = os.path.join(out_dir, tag + ".ds")
    if not os.path.isfile(ds):
        print("[FAIL] dataset missing: " + ds, flush=True)
        return 3
    print("[ok] " + ds, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
