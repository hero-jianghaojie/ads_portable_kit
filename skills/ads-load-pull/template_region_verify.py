
import sys, os, json
sys.path.insert(0, r"<WORKSPACE>/autoADS")
from keysight.ads import dataset
from scipy.spatial import ConvexHull
import numpy as np

F=float(sys.argv[1]); TAG=sys.argv[2]
WRK=r"<WORKSPACE>/autoADS/work/Study_wrk"; PIN=1.0
meta=json.load(open(WRK+"/_nregion_%s_meta.json"%TAG,encoding="utf-8"))["meta"]
rows=[]
for i,z in enumerate(meta):
    ds=os.path.join(WRK,"sim","nv2_%s_%03d"%(TAG,i),"HB1Tone_LoadPull.ds")
    if not os.path.exists(ds): continue
    d=dataset.open_dataset_for_reading(ds)
    b1=d.get("Sweep1.HB1.HB1.HB").to_dataframe().reset_index()
    b3=d.get("aele_1.Sweep1.HB1.HB").to_dataframe().reset_index()
    dc=b1[b1["freq"]<1]; fund=b3[np.abs(b3["freq"]-F*1e9)<1e6]
    bp=-1; bw=-1
    for (r_,i_),grp in dc.groupby(["real_indexs11","imag_indexs11"]):
        i1=np.real(grp["SRC1.i"].values).mean(); i2=np.real(grp["SRC2.i"].values).mean()
        pdc=28*abs(i1)+2.7*abs(i2)
        sub=fund[(np.abs(fund["real_indexs11"]-r_)<1e-6)&(np.abs(fund["imag_indexs11"]-i_)<1e-6)]
        if len(sub)==0 or pdc<=0: continue
        pout=float(sub["P_Load.p"].values[0])
        bp=max(bp,100*(pout-PIN)/pdc); bw=max(bw,10*np.log10(pout*1000.0))
    rows.append([round(z[0],3),round(z[1],3),round(bp,2),round(bw,2),int(bp>=60 and bw>=40)])
json.dump(rows,open(WRK+"/lp_new_region_verify_%s.json"%TAG,"w"),indent=1)
arr=np.array([r for r in rows if r[4]==1],dtype=float)
print("[%s] OK %d/%d"%(TAG,len(arr),len(rows)),flush=True)
if len(arr):
    print("  Zs Re %.2f..%.2f Im %.2f..%.2f | PAE %.2f..%.2f Pout %.2f..%.2f"%(
        arr[:,0].min(),arr[:,0].max(),arr[:,1].min(),arr[:,1].max(),
        arr[:,2].min(),arr[:,2].max(),arr[:,3].min(),arr[:,3].max()),flush=True)
    Zs=arr[:,0]+1j*arr[:,1]; gz=(Zs-50)/(Zs+50)
    gp=np.column_stack([gz.real,gz.imag]); hull=ConvexHull(gp); order=hull.vertices
    pg=gp[order]; pz=np.column_stack([Zs.real,Zs.imag])[order]
    json.dump({"gamma_polygon":pg.tolist(),"impedance_polygon_ohm":pz.tolist(),
               "n_vertices":len(order),"all_ok":len(arr)},
              open(WRK+"/lp_new_region_polygon_%s.json"%TAG,"w"),indent=1)
    print("  polygon vertices:",len(order),flush=True)
