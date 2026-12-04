
import sys, re, time, json
sys.path.insert(0, r"<WORKSPACE>/autoADS")
from ads_sim_helper import run_hpeesofsim
import numpy as np
from scipy.interpolate import griddata

F=float(sys.argv[1]); TAG=sys.argv[2]
WRK=r"<WORKSPACE>/autoADS/work/Study_wrk"
BASE=open(r"<WORKSPACE>/_lp_new.net",encoding="utf-8").read()
Z0=50.0
IT=json.load(open(WRK+"/loadpull_new_iter.json",encoding="utf-8"))
a=np.array(IT[str(F)]["final_grid"])
gre,gim,pae=a[:,0],a[:,1],a[:,4]
dbm=10*np.log10(a[:,2])

# vectorized rejection sampling
rng=np.random.default_rng(42+int(F*10))
N=200000
xs=rng.uniform(-0.85,0.85,N); ys=rng.uniform(-0.85,0.85,N)
mask=xs*xs+ys*ys<=0.84**2
xs,ys=xs[mask],ys[mask]
pv=griddata((gre,gim),pae,(xs,ys),method='cubic')
pw=griddata((gre,gim),dbm,(xs,ys),method='cubic')
ok=~np.isnan(pv)&~np.isnan(pw)&(pv>=60)&(pw>=40)
cand=np.column_stack([xs[ok],ys[ok]])
print("[%s] %d candidate points from %d samples"%(TAG,len(cand),N),flush=True)
idx=rng.choice(len(cand),min(100,len(cand)),replace=False)
pts=cand[idx]

def fmt_z(z):
    r_,i_=z.real,z.imag
    if abs(i_)<1e-9: return "%g"%r_
    return "(%g %sj*%g)"%(r_,"+" if i_>0 else "-",abs(i_))
def build(z):
    t=re.sub(r"^RFfreq=.*$","RFfreq=%g GHz"%F,BASE,flags=re.M)
    t=re.sub(r"^pts=\d+$","pts=100",t,flags=re.M)
    t=re.sub(r"^Z_s_fund\s*=.*$","Z_s_fund =%s"%fmt_z(z),t,flags=re.M)
    return t

t0=time.time(); meta=[]
for i,(x,y) in enumerate(pts):
    z=Z0*(1+(x+1j*y))/(1-(x+1j*y))
    r=run_hpeesofsim(build(z),WRK,"nv2_%s_%03d"%(TAG,i),timeout=900)
    if not r.get("ok"):
        print("[%s %3d] FAIL"%(TAG,i+1),flush=True); continue
    meta.append([round(float(z.real),3),round(float(z.imag),3)])
    if (i+1)%25==0:
        print("[%s %3d/%d] Zs=%.2f%+.2fj (%.0fs)"%(TAG,i+1,len(pts),z.real,z.imag,time.time()-t0),flush=True)
json.dump({"freq":F,"meta":meta},open(WRK+"/_nregion_%s_meta.json"%TAG,"w"))
print("[%s] DONE %d sims %.1fs"%(TAG,len(meta),time.time()-t0),flush=True)
