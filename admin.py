"""Admin: login, upload task assignments, download the Excel report."""
import io, os, csv, hmac, secrets
from datetime import datetime
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import RedirectResponse, Response
from openpyxl import Workbook, load_workbook
from core import BDMS, OUT, db

router = APIRouter()
PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")  # change on any public host
TOKEN = secrets.token_hex(16)

def is_admin(r): return hmac.compare_digest(r.cookies.get("admin", ""), TOKEN)
def need(r):
    if not is_admin(r): raise HTTPException(303, headers={"Location": "/login"})

@router.post("/login")
async def login(r: Request):
    pw = (await r.form()).get("password", "")
    if not hmac.compare_digest(pw.encode(), PASSWORD.encode()): raise HTTPException(401, "Wrong password. Go back and retry.")
    res = RedirectResponse("/boss", 303)
    res.set_cookie("admin", TOKEN, httponly=True, samesite="strict")
    return res

def sheet_file(wb, name):
    b = io.BytesIO(); wb.save(b)
    return Response(b.getvalue(), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment; filename={name}"})

@router.get("/admin/template")
def template(r: Request):
    need(r); wb = Workbook(); wb.active.append(["BDM Code", "Outlet Code"])
    code = next(iter(BDMS)); wb.active.append([code, next(iter(OUT))])
    return sheet_file(wb, "assignment-template.xlsx")

@router.post("/admin/upload")
async def upload(r: Request):
    need(r); f = (await r.form())["file"]; raw = await f.read()
    try:
        if f.filename.lower().endswith(".xlsx"):
            data = list(load_workbook(io.BytesIO(raw), read_only=True).active.values)
        else:
            data = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
        head = [str(x).strip() for x in data[0]]
        a, b = head.index("BDM Code"), head.index("Outlet Code")
        pairs = [(str(x[a]).strip(), str(x[b]).strip()) for x in data[1:] if x and x[a] and x[b]]
    except Exception:
        raise HTTPException(400, "Use an .xlsx or .csv with columns: BDM Code, Outlet Code")
    bad = [p for p in pairs if p[0] not in BDMS or p[1] not in OUT]
    if bad or not pairs: raise HTTPException(400, f"Nothing saved. Unknown or empty rows: {bad[:5]}")
    c = db()
    for code in {p[0] for p in pairs}: c.execute("DELETE FROM task WHERE bdm=?", (code,))
    now = datetime.now().isoformat(" ", "seconds")
    c.executemany("INSERT OR IGNORE INTO task VALUES(?,?,?)", [(*p, now) for p in pairs]); c.commit()
    return RedirectResponse("/boss", 303)

def safe(x): return "'" + x if isinstance(x, str) and x[:1] in "=+-@" else x

@router.get("/admin/report")
def report(r: Request):
    need(r); wb = Workbook(); s = wb.active; s.title = "Visits"
    s.append(["BDM", "Outlet code", "Outlet", "Start", "End", "GPS", "Status", "Blocker and answers", "Promise", "By", "Order units", "Due", "Paid", "Balance", "Mode", "UPI ref", "Promise kept", "Far reason", "Latitude", "Longitude"])
    c = db()
    for v in c.execute("SELECT * FROM visit ORDER BY id"):
        bal = None if v["due"] is None else v["due"] - v["paid"]
        s.append([safe(x) for x in (BDMS[v["bdm"]]["Name"], v["outlet"], OUT[v["outlet"]]["Outlet Name"], v["started"], v["ended"], v["gps"], v["status"], v["reason"], v["promise"], v["promise_by"], v["order_units"], v["due"], v["paid"], bal, v["mode"], v["ref"], v["kept"], v["far_reason"], v["lat"], v["lon"])])
    t = wb.create_sheet("Tasks"); t.append(["BDM", "Outlet code", "Outlet", "Assigned", "Visited"])
    for x in c.execute("SELECT t.*, EXISTS(SELECT 1 FROM visit v WHERE v.outlet=t.outlet AND v.bdm=t.bdm AND v.ended IS NOT NULL AND v.started>=t.at) done FROM task t"):
        t.append([BDMS[x["bdm"]]["Name"], x["outlet"], safe(OUT[x["outlet"]]["Outlet Name"]), x["at"], "Yes" if x["done"] else "No"])
    return sheet_file(wb, "visit-report.xlsx")
