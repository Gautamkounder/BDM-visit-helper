"""Cleans the company CSVs. Originals are never edited. `python clean.py` writes cleaned/ and a report."""
import csv, os, re, collections
from datetime import datetime
ALIAS={"mdu":"madurai","madras":"chennai","cbe":"coimbatore","tiruchirappalli":"trichy","nellai":"tirunelveli","tanjore":"thanjavur","tiruppur":"tirupur"}
def word(s): return " ".join(re.sub(r"[_-]+"," ",s or "").split()).title()
def load(n):
    out=[]
    for r in csv.DictReader(open(f"data/{n}.csv",encoding="utf-8-sig")):
        r={k:(v or "").strip() for k,v in r.items()}
        if "Town" in r: r["Town"]=ALIAS.get(r["Town"].lower(),r["Town"].lower()).title()
        for k in ("Type","Status"):
            if k in r: r[k]=word(r[k]) or "Unknown"
        if n=="outlets": n2=r["Outlet Name"]; r["Outlet Name"]=(n2.title() if n2.isupper() or n2.islower() else n2) or r["Outlet Code"]
        if r.get("Visit Date"):
            d=r["Visit Date"]; r["Visit Date"]=datetime.strptime(d,"%d/%m/%Y" if "/" in d else "%Y-%m-%d").date().isoformat()
        out.append(r)
    return out
if __name__=="__main__":
    os.makedirs("cleaned",exist_ok=True)
    for n in ("bdms","outlets","billing-monthly","visit-log"):
        rows=load(n); w=csv.DictWriter(open(f"cleaned/{n}.csv","w",newline="",encoding="utf-8"),rows[0].keys()); w.writeheader(); w.writerows(rows)
        print(n,len(rows),"rows")
        if n=="outlets":
            for k in ("Town","Type","Status"): print(k,dict(collections.Counter(r[k] for r in rows)))
            print("missing location",sum(not r["Latitude"] for r in rows))
