
import json, re, os
src = os.path.expanduser("~/.dsh/dsh-memoir.json")
dst = r"<WORKSPACE>\ads_portable_kit\memoir_export\ads_topics.json"
with open(src, "r", encoding="utf-8") as f:
    data = json.load(f)
KW = ["ads","loadpull","load pull","load-pull","momentum","harmonic balance",
      "smth chart","smith","s11","power amplifier","功放","滤波器","负载牵引",
      "源负载","漏极效率","momentum","em 仿真","em仿真","pae","harmindex",
      "keysight","hpeesofsim","momentum","rfpa","bpf1","fasolr","匹配网络"]
def hit(s):
    s = (s or "").lower()
    return any(k in s for k in KW)
out = []
for scope, proj in data.get("projects", {}).items():
    for e in proj.get("entries", []):
        blob = " ".join([e.get("title",""), e.get("content",""), " ".join(e.get("tags",[]))])
        if not hit(blob): continue
        out.append({
            "scope": scope,
            "section": e.get("section",""),
            "title": e.get("title",""),
            "content": e.get("content",""),
            "tags": e.get("tags",[]),
            "importance": e.get("importance",3)
        })
with open(dst, "w", encoding="utf-8") as f:
    json.dump({"source":"dsh-memoir ADS-themed subset","count":len(out),"entries":out}, f, ensure_ascii=False, indent=2)
print("total entries:", sum(len(p.get("entries",[])) for p in data.get("projects",{}).values()))
print("ads-themed entries:", len(out))
print("bytes:", os.path.getsize(dst))
