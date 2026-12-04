
import os, json, sys
os.environ.setdefault("MPLCONFIGDIR", r"<WORKSPACE>/autoADS/work/.mpl")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
sys.path.insert(0, r"<WORKSPACE>/autoADS")
from keysight.ads import dataset

OUT = r"<WORKSPACE>/autoADS/work/F1116_wrk"
cases = [("0.5 GHz","d05","#1a73e8"),("1.0 GHz","d1G","#e37400"),
         ("1.5 GHz","d1p5G","#188038"),("2.0 GHz","d2G","#9334e6"),
         ("2.5 GHz","d2p5G","#d93025"),("3.0 GHz","d3G","#00897b")]
freqs = [0.5,1.0,1.5,2.0,2.5,3.0]

def smith_standard(ax):
    th = np.linspace(0, 2*np.pi, 720)
    # unit circle (|Gamma|=1)
    ax.plot(np.cos(th), np.sin(th), "k-", lw=1.4, zorder=1)
    # constant-resistance circles, clipped to unit disk
    for r in (0.2, 0.5, 1.0, 2.0, 5.0):
        c = r/(1+r); rad = 1/(1+r)
        xx = c + rad*np.cos(th); yy = rad*np.sin(th)
        ax.plot(xx, yy, color="0.65", lw=0.7, zorder=1)
        # label on negative real axis
        xlab = (r-1)/(r+1)
        if xlab > -0.97:
            ax.plot(xlab, 0, marker="|", ms=6, color="0.5", zorder=1)
            ax.text(xlab, -0.045, "%g" % r, ha="center", va="top", fontsize=6.5, color="0.4")
    # constant-reactance circles, clipped inside unit circle
    for xr in (-5,-2,-1,-0.5,-0.2,0.2,0.5,1,2,5):
        c = 1.0/xr; rad = abs(c)
        xx = 1 + rad*np.cos(th); yy = c + rad*np.sin(th)
        out = xx*xx + yy*yy > 1.0001
        xx = np.where(out, np.nan, xx); yy = np.where(out, np.nan, yy)
        ax.plot(xx, yy, color="0.7", lw=0.7, zorder=1)
        # label at intersection with unit circle
        ix = (xr*xr-1)/(xr*xr+1); iy = 2*xr/(xr*xr+1)
        ax.plot(ix, iy, ".", ms=2.5, color="0.5", zorder=1)
        ax.text(ix*1.06, iy*1.06, ("%g" % xr), ha="center", va="center", fontsize=6.5, color="0.4")
    # key points
    ax.plot(0, 0, "ko", ms=4, zorder=2)          # match point
    ax.plot(1, 0, "ko", ms=4, zorder=2)          # open circuit
    ax.plot(-1, 0, "ko", ms=4, zorder=2)         # short circuit
    ax.text(0.02, 0.04, "Gamma=0", fontsize=6.5, color="0.35")
    ax.set_aspect("equal")
    ax.set_xlim(-1.06, 1.06); ax.set_ylim(-1.06, 1.06)
    ax.set_xticks([]); ax.set_yticks([])

df = dataset.open_dataset_for_reading(OUT+"/data/CLCL3_MN_v1_MomUW_a.ds").get("data").to_dataframe().reset_index()
f = df["freq"].values.astype(float)/1e9
s11 = df["S[1,1]"].values
band = (f >= 0.4) & (f <= 3.2)

fig, ax = plt.subplots(figsize=(10.2, 9.8), dpi=150)
smith_standard(ax)
for label, tag, color in cases:
    pg = np.array(json.load(open(OUT+"/fde_polygon_%s.json" % tag, encoding="utf-8"))["gamma_polygon"])
    closed = np.vstack([pg, pg[0]])
    ax.fill(closed[:,0], closed[:,1], color=color, alpha=0.08, zorder=2)
    ax.plot(closed[:,0], closed[:,1], "-", color=color, lw=1.8, label="feasible Zs " + label, zorder=3)
ax.plot(s11[band].real, s11[band].imag, "k-", lw=2.6, label="CLCLCL S11 (0.4-3.2 GHz)", zorder=10)
for fg in freqs:
    i = int(np.argmin(np.abs(f-fg)))
    ax.plot(s11[i].real, s11[i].imag, "kD", ms=7, zorder=11)
    ax.annotate("%.1fG" % fg, (s11[i].real, s11[i].imag), fontsize=8,
                textcoords="offset points", xytext=(5,5), zorder=12)
ax.set_xlabel("Re($\\Gamma$)", fontsize=11)
ax.set_ylabel("Im($\\Gamma$)", fontsize=11)
ax.set_title("CLCLCL S11 trajectory vs feasible source-impedance regions\n(DE$\\geq$60% and Pout$\\geq$40 dBm)", fontsize=12)
ax.legend(fontsize=7.5, loc="upper left", framealpha=0.9)
plt.tight_layout()
for e in ("svg","png"):
    plt.savefig(OUT+"/clcl_s11_vs_feasible."+e, bbox_inches="tight")
plt.close()
print("saved clcl_s11_vs_feasible.svg/png (standard Smith)")
