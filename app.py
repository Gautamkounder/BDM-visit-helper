import io, os, time, secrets
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import FileResponse
import qrcode, qrcode.image.svg
from core import *
from admin import router, is_admin
import ai

app=FastAPI(); app.include_router(router)
Q={"Gone quiet":["Why did you stop buying from us?","Which company do you buy phones from now?","What can we do to get your order again?"],
 "Slipping":["Why did you buy fewer phones last month?","Are any phones not selling?","How can we help you sell more?"],
 "Growing":["Which phones are selling the most?","How many more phones do you need?"],
 "Steady":["How many phones do you need now?","Is there any problem with our service?"],
 "Never billed":["Do you sell iPhones now?","What do you need to start buying from us?"]}
def now(): return datetime.now().isoformat(" ","seconds")
def card(o): return {"code":o["Outlet Code"],"name":o["Outlet Name"],"tag":signal(o)[0],"why":signal(o)[2],"located":bool(o["lat"])}
def last(code): return db().execute("SELECT * FROM visit WHERE outlet=? AND ended IS NOT NULL ORDER BY id DESC",(code,)).fetchone()
def get(i): return dict(db().execute("SELECT * FROM visit WHERE id=?",(i,)).fetchone() or {})

@app.get("/api/bdms")
def bdms(): return [{"code":c,"name":b["Name"],"town":b["Territory"]} for c,b in BDMS.items()]
def visited_today(bdm):
    return db().execute("SELECT outlet,status FROM visit WHERE bdm=? AND ended IS NOT NULL AND date(started)=date('now','localtime') GROUP BY outlet",(bdm,)).fetchall()
@app.get("/api/beat/{bdm}")
def today(bdm:str,n:int=6):
    done=[card(OUT[v["outlet"]])|{"done":True,"state":v["status"]} for v in visited_today(bdm)]
    seen={d["code"] for d in done}
    return done+[card(o) for o in beat(bdm,max(n-len(done),0)) if o["Outlet Code"] not in seen]
@app.get("/api/status/{i}")
def status(i:int): return {"status":get(i).get("status","")}
@app.get("/api/ai-test")
def ai_test(r:Request):
    if not is_admin(r): raise HTTPException(401,"Log in as admin first")
    out=ai.ask('Return the JSON array ["ok"]')
    return {"working":out is not None,"keyLength":len(ai.KEY),"model":ai.MODEL,"error":ai.LAST_ERROR}

@app.get("/api/shop/{code}")
def shop(code:str):
    o=OUT[code]; v=last(code)
    owner=next((o[k] for k in o if "owner" in k.lower()),"")
    return {**card(o),"type":o["Type"],"status":o["Status"],"owner":owner,"creditDays":o.get("Credit Days",""),
      "units":[{"m":m,"u":u} for m,u in sorted(o["units"].items())],"remark":o["remark"],"lastVisit":str(o["last"] or "never"),
      "promise":f"{v['promise']} {v['promise_by']}" if v and v["promise"] else "","balance":v["due"]-v["paid"] if v else opening_due(o),"assumed":not v}

@app.get("/api/questions/{code}")
def questions(code:str):
    o=OUT[code]; v=last(code)
    r=ai.ask(f"""A phone distributor's salesperson is visiting a retail shop in Tamil Nadu.
Shop type: {o['Type']}. Situation: {signal(o)[0]}, {signal(o)[2]}. Last log remark: {o['remark']}. Last promise: {v['promise'] if v else 'none'}.
Shop status: {o['Status']}. Credit days: {o.get('Credit Days') or 'unknown'}. Units billed by month: {dict(sorted(o['units'].items()))}.
Base each question on one of these facts.
Return a JSON array of at most 5 questions for the shop owner. Purpose: compare with last month, find what is holding the shop back, agree what help to give, collect dues, get the next order.
Use very simple everyday English, at most 12 words each, one idea per question, no business jargon. Do not invent facts.""")
    if isinstance(r,list) and r: return {"ai":True,"questions":[str(q) for q in r[:5]]}
    return {"ai":False,"questions":["Did you sell more or fewer phones last month?"]+Q[signal(o)[0]]}

@app.post("/api/start/{bdm}/{code}")
async def start(bdm:str,code:str,r:Request):
    f=await r.json(); o=OUT[code]; gps="not verified"
    if code in {v["outlet"] for v in visited_today(bdm)}: raise HTTPException(409,"This shop is already completed today.")
    if f.get("lat") is not None:
        gps="location captured; shop has no coordinates"
        if o["lat"]:
            m=km(o,f)*1000; gps=f"{'near shop' if m<200 else 'far from shop'} ({m:.0f} m)"
    c=db(); t=now(); i=c.execute("INSERT INTO visit(bdm,outlet,started,gps,status) VALUES(?,?,?,?,'Open')",(bdm,code,t,gps)).lastrowid; c.execute("UPDATE visit SET lat=?,lon=? WHERE id=?",(f.get("lat"),f.get("lon"),i)); c.commit()
    return {"id":i,"started":t,"gps":gps}

@app.post("/api/visit/{i}")
async def end(i:int,r:Request):
    f=await r.json(); due,paid=float(f.get("due") or 0),float(f.get("paid") or 0)
    if due<0 or paid<0 or (paid and f["mode"]=="None") or (paid and f["mode"]=="UPI" and not f.get("ref","").strip()):
        raise HTTPException(400,"Check payment: choose Cash or UPI, and add the UPI reference.")
    visit=db().execute("SELECT * FROM visit WHERE id=?",(i,)).fetchone(); o=OUT[visit["outlet"]]
    order=int(f.get("order_units") or 0); promise=f.get("promise",""); by=f.get("promise_by","")
    notes=[f"{a['q']} {a['a']}" for a in f["answers"] if a["a"]]
    points=[f"Balance to collect: Rs {due-paid:.0f}" if due>paid else "No balance pending",
            f"Promise: {promise} by {by or 'no date set'}" if promise else "No promise recorded",
            f"Next order: {order} units" if order else "No next order taken",
            f"Shop status: {signal(o)[0]} ({signal(o)[2]})"]
    v=get(i); prev=last(v.get("outlet"))
    far,kept=f.get("far_reason",""),f.get("kept","")
    if v.get("gps","").startswith("far") and not far: raise HTTPException(400,"You are far from the shop. Choose a reason.")
    if prev and prev["promise"] and kept not in ("Yes","No"): raise HTTPException(400,"Was the last promise kept? Choose Yes or No.")
    c=db(); c.execute("UPDATE visit SET far_reason=?,kept=? WHERE id=? AND ended IS NULL",(far,kept,i)); c.commit()
    if f.get("reason")=="Other":
        if not f.get("other","").strip(): raise HTTPException(400,"Describe the other problem.")
        f["reason"]="Other: "+f["other"].strip()
    note=f.get("overall","").strip()
    facts=f"Shop: {o['Outlet Name']}. Main blocker: {f['reason']}. Answers: {'; '.join(notes) or 'none'}. "+". ".join(points)
    if note: facts+=f" Salesperson's overall note: {note}."
    s=ai.ask(f'Write an overall summary of this shop visit in 3 to 4 short sentences of very simple English, using only these notes. Also list up to 3 extra important points the salesperson should remember, taken only from the notes. Return JSON {{"summary": string, "points": [string]}}. Notes: {facts}')
    s=s if isinstance(s,dict) else {}
    summary=s.get("summary") or f"Visited {o['Outlet Name']}. Main blocker: {f['reason']}. "+" ".join(notes)
    extra=[str(x) for x in s.get("points",[])][:3]
    text=f"{summary}\n\nImportant points:\n"+"\n".join("• "+x for x in points+extra)
    if note: facts_line="\nBDM's overall summary: "+note; text+=facts_line
    c=db(); c.execute("UPDATE visit SET ended=?,reason=?,promise=?,promise_by=?,order_units=?,due=?,paid=?,mode=?,ref=?,token=?,expires=?,status='Unconfirmed' WHERE id=? AND ended IS NULL",
      (now(),str(text),f.get("promise",""),f.get("promise_by",""),int(f.get("order_units") or 0),due,paid,f["mode"],f.get("ref",""),secrets.token_urlsafe(12),time.time()+600,i)); c.commit()
    return {"id":i}

@app.get("/api/done/{i}")
def done(i:int,r:Request):
    v=get(i); url=os.getenv("BASE_URL") or str(r.base_url)
    url=url.rstrip("/")+f"/owner/{v['token']}"
    b=io.BytesIO(); qrcode.make(url,image_factory=qrcode.image.svg.SvgPathImage).save(b)
    import base64
    return {**v,"url":url,"qr":"data:image/svg+xml;base64,"+base64.b64encode(b.getvalue()).decode()}

def pending(t):
    v=db().execute("SELECT * FROM visit WHERE token=? AND status='Unconfirmed' AND expires>?",(t,time.time())).fetchone()
    if not v: raise HTTPException(410,"This link is used or expired.")
    return v
@app.get("/api/owner/{t}")
def owner(t:str):
    v=pending(t); return {k:v[k] for k in ("order_units","promise","promise_by","due","paid","mode","ref")}|{"shop":OUT[v["outlet"]]["Outlet Name"]}
@app.post("/api/owner/{t}")
async def answer(t:str,r:Request):
    v=pending(t); ok=(await r.json()).get("ok")
    c=db(); c.execute("UPDATE visit SET status=? WHERE id=?",("Confirmed" if ok else "Disputed",v["id"])); c.commit(); return {}

@app.get("/api/boss")
def boss(r:Request):
    if not is_admin(r): raise HTTPException(401,"Log in first")
    vs=[dict(v)|{"shop":OUT[v["outlet"]]["Outlet Name"]} for v in db().execute("SELECT * FROM visit WHERE ended IS NOT NULL ORDER BY id DESC")]
    today=now()[:10]; team=[]
    for code,b in BDMS.items():
        m=[v for v in vs if v["bdm"]==code]; latest={}
        for v in m: latest.setdefault(v["outlet"],v["due"]-v["paid"])
        done=len({v["outlet"] for v in m if v["started"][:10]==today})
        count=lambda k,x: sum(str(v[k] or "").startswith(x) for v in m)
        team.append({"code":code,"name":b["Name"],"town":town(b["Territory"]),"today":done,"pct":min(100,round(done/6*100)),"visits":len(m),
          "confirmed":count("status","Confirmed"),"unconfirmed":count("status","Unconfirmed"),"disputed":count("status","Disputed"),
          "far":count("gps","far"),"kept":count("kept","Yes"),"broken":count("kept","No"),"collected":sum(v["paid"] for v in m),
          "balance":sum(latest.values()),"units":sum(v["order_units"] or 0 for v in m),"log":m,"left":[card(o) for o in beat(code,3)]})
    total={k:sum(t[k] for t in team) for k in ("today","visits","confirmed","disputed","far","kept","broken","collected","units")}
    total["target"]=6*len(team); total["pct"]=round(100*sum(min(t["today"],6) for t in team)/total["target"])
    return {"total":total,"team":team}

DIST=Path("web/dist/browser")
@app.get("/{path:path}")
def spa(path:str):
    f=(DIST/path).resolve()
    return FileResponse(f if f.is_file() and DIST.resolve() in f.parents else DIST/"index.html")
