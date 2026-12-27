"""Cleans the CSVs in memory and ranks outlets. Visits made in the app go to SQLite."""
import os, csv, math, sqlite3, itertools
from datetime import datetime, date
TODAY = date(2026, 8, 1)  # assumption: the supplied data ends in July 2026
ALIAS = {"mdu":"madurai","madras":"chennai","cbe":"coimbatore","tiruchirappalli":"trichy","nellai":"tirunelveli","tanjore":"thanjavur","tiruppur":"tirupur"}
def town(s): s=(s or "").strip().lower(); return ALIAS.get(s,s).title()
from clean import load as rows
def num(s):
    try: return float(s)
    except (TypeError, ValueError): return None
def day(s): return datetime.strptime(s.strip(), "%d/%m/%Y" if "/" in s else "%Y-%m-%d").date()

BDMS = {r["BDM Code"]: r for r in rows("bdms")}
OUT = {r["Outlet Code"]: r for r in rows("outlets")}
for r in OUT.values():
    r.update(town=town(r["Town"]), lat=num(r["Latitude"]), lon=num(r["Longitude"]), units={}, last=None, remark="")
for r in rows("billing-monthly"):
    if r["Outlet Code"] in OUT: OUT[r["Outlet Code"]]["units"][r["Month"]] = num(r["Units"]) or 0
for r in rows("visit-log"):
    o = OUT.get(r["Outlet Code"])
    if o:
        d = day(r["Visit Date"])
        if not o["last"] or d > o["last"]: o["last"], o["remark"] = d, r["Remarks"]

# No dues data was supplied. Assumption: a shop on credit still owes its July invoice.
JULY = {r["Outlet Code"]: num(r["Value"]) or 0 for r in rows("billing-monthly") if r["Month"] == "2026-07"}
def opening_due(o): return JULY.get(o["Outlet Code"], 0) if (num(o.get("Credit Days")) or 0) > 0 else 0

def db():
    c = sqlite3.connect(os.getenv("DB_PATH","visits.db")); c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS visit(id INTEGER PRIMARY KEY, bdm, outlet, started, ended, gps,
      reason, promise, promise_by, order_units, due REAL, paid REAL, mode, ref, token, expires REAL, status)""")
    c.execute("CREATE TABLE IF NOT EXISTS task(bdm, outlet, at, PRIMARY KEY(bdm,outlet))")
    for col in ("lat REAL","lon REAL","far_reason","kept"):  # upgrades an older visits.db
        try: c.execute(f"ALTER TABLE visit ADD COLUMN {col}")
        except sqlite3.OperationalError: pass
    return c

def signal(o):
    u = o["units"]; now = u.get("2026-07",0)
    before = [u.get(f"2026-0{m}",0) for m in range(2,7)]
    usual = sum(before)/5
    if not any(before) and not now: return "Never billed", 0, "No billing in 6 months"
    if not now and not u.get("2026-06",0): return "Gone quiet", usual+5, f"Usually {usual:.0f} units, none in June or July"
    if now < usual*0.7: return "Slipping", usual-now+3, f"July {now:.0f} units, usually {usual:.0f}"
    if now > usual*1.3: return "Growing", 3, f"July {now:.0f} units, up from {usual:.0f}"
    return "Steady", 1, f"July {now:.0f} units"

def km(a,b): return 111*math.hypot(a["lat"]-b["lat"], (a["lon"]-b["lon"])*math.cos(math.radians(a["lat"])))

def beat(code, n=6):
    area = town(BDMS[code]["Territory"])
    done = {r["outlet"] for r in db().execute("SELECT outlet FROM visit WHERE ended IS NOT NULL AND date(started)=date('now','localtime')")}
    def score(o):
        gap = (TODAY-o["last"]).days if o["last"] else 60
        return signal(o)[1] + min(gap,60)/10
    tasks = [OUT[r["outlet"]] for r in db().execute("""SELECT outlet FROM task t WHERE bdm=? AND NOT EXISTS(SELECT 1 FROM visit v
        WHERE v.bdm=t.bdm AND v.outlet=t.outlet AND v.ended IS NOT NULL AND v.started>=t.at)""", (code,))]
    rest = sorted((o for o in OUT.values() if o["town"]==area and o["Outlet Code"] not in done and o not in tasks), key=score, reverse=True)
    pool = tasks[:]  # admin tasks come first, then best score with a bonus for being nearby
    while rest and len(pool) < n:
        def value(o):
            near = any(o["lat"] and o["lon"] and p["lat"] and p["lon"] and km(o,p)<1 for p in pool)
            return score(o) + (2 if near else 0)
        best = max(rest[:30], key=value); pool.append(best); rest.remove(best)
    geo = [o for o in pool if o["lat"] and o["lon"]]
    if 2 < len(geo) <= 7:  # shortest straight-line order
        geo = list(min(itertools.permutations(geo), key=lambda p: sum(km(a,b) for a,b in zip(p,p[1:]))))
    return geo + [o for o in pool if o not in geo]
