
import sys, re, time, json
sys.path.insert(0, r"<WORKSPACE>/autoADS")
from ads_sim_helper import run_hpeesofsim
from keysight.ads import dataset
import numpy as np

WRK=r"<WORKSPACE>/autoADS/work/Study_wrk"
BASE=open(r"<WORKSPACE>/_lp_new.net",encoding="utf-8").read()
Z0=50.0; PIN=1.0
FREQS=[0.5,1.0,1.5,2.0,2.5,3.0,3.5]
TOL=1.0; MAXIT=10; PTS=100

def fmt_z(z):
    re_,im_=z.real,z.imag
    if abs(im_)<1e-9: return "%g"%re_
    sign="+" if im_>0 else "-"
    return "(%g %sj*%g)"%(re_,sign,abs(im_))

def build(f,z):
    t=re.sub(r"^RFfreq=.*$","RFfreq=%g GHz"%f,BASE,flags=re.M)
    t=re.sub(r"^pts=\d+$","pts=%d"%PTS,t,flags=re.M)
    t=re.sub(r"^Z_s_fund\s*=.*$","Z_s_fund =%s"%fmt_z(z),t,flags=re.M)
    return t

def g2z(g): return Z0*(1+g)/(1-g)

def loadpull(tag,f,z):
    r=run_hpeesofsim(build(f,z),WRK,tag,timeout=900)
    if not r.get("ok"): return None
    d=dataset.open_dataset_for_reading(r["ds_path"])
    b1=d.get("Sweep1.HB1.HB1.HB").to_dataframe().reset_index()
    b3=d.get("aele_1.Sweep1.HB1.HB").to_dataframe().reset_index()
    dc=b1[b1["freq"]<1]; fund=b3[np.abs(b3["freq"]-f*1e9)<1e6]
    rec=[]
    for (re_,im_),grp in dc.groupby(["real_indexs11","imag_indexs11"]):
        i1=np.real(grp["SRC1.i"].values).mean(); i2=np.real(grp["SRC2.i"].values).mean()
        pdc=28*abs(i1)+2.7*abs(i2)
        sub=fund[(np.abs(fund["real_indexs11"]-re_)<1e-6)&(np.abs(fund["imag_indexs11"]-im_)<1e-6)]
        if len(sub)==0 or pdc<=0: continue
        pout=float(sub["P_Load.p"].values[0])
        rec.append([float(re_),float(im_),pout*1000,pdc,100*(pout-PIN)/pdc,100*pout/pdc])
    return np.array(rec)

def iterate(f):
    z=20.5-1j*28.3; hist=[]; t0=time.time(); a=None
    for it in range(1,MAXIT+1):
        a=loadpull("n_it_%gG_%d"%(f,it),f,z)
        if a is None:
            print("  FAIL iter",it,flush=True); break
        k=int(np.argmax(a[:,4]))
        re_,im_,pmw,pdc,pae,de=a[k]
        zl=g2z(re_+1j*im_); diff=abs(zl-z)
        hist.append({"iter":it,"Zs":[round(z.real,3),round(z.imag,3)],
            "gamma_PAEmax":[round(re_,4),round(im_,4)],"Zload":[round(zl.real,3),round(zl.imag,3)],
            "diff_ohm":round(diff,3),"PAEmax":round(pae,2),"DE":round(de,2),
            "Pout_dBm":round(10*np.log10(pmw),2),"Pdc_W":round(pdc,3)})
        print("  %.1fGHz it%d Zs=%.2f%+.2fj -> ZL=%.2f%+.2fj diff=%.2f PAE=%.2f%% Pout=%.2fdBm (%.0fs)"%
              (f,it,z.real,z.imag,zl.real,zl.imag,diff,pae,10*np.log10(pmw),time.time()-t0),flush=True)
        if diff<TOL: break
        z=zl
    return hist,a

OUT={}; t0=time.time()
for f in FREQS:
    print("[freq %.1f]"%f,flush=True)
    hist,a=iterate(f)
    if a is None: continue
    OUT[str(f)]={"hist":hist,"final_grid":[[round(x,5) for x in r] for r in a.tolist()],
        "converged_Zs":hist[-1]["Zload"],"PAEmax_final":hist[-1]["PAEmax"],
        "PAEmax_init":hist[0]["PAEmax"],"iters":len(hist)}
    print("  => %d iters, PAE %.2f%% -> %.2f%%"%(len(hist),hist[0]["PAEmax"],hist[-1]["PAEmax"]),flush=True)
json.dump(OUT,open(WRK+"/loadpull_new_iter.json","w"),indent=1)
print("[saved] loadpull_new_iter.json total %.1fs"%(time.time()-t0))
