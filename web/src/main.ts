import { Component } from '@angular/core';
import { inject } from '@angular/core';
import { DomSanitizer } from '@angular/platform-browser';
import { bootstrapApplication } from '@angular/platform-browser';
import { FormsModule } from '@angular/forms';

@Component({ selector: 'app-root', standalone: true, imports: [FormsModule], template: `
<header><button class="brand" (click)="home()">BDM Visit Helper</button>
  <nav><button (click)="home()">Team</button><button class="pill" (click)="view='login'">Admin login</button></nav></header>
@if (view === 'home') {
<section class="hero"><div class="in"><div>
  <h1>Know which shop to visit next</h1>
  <p>A daily route, the right questions and a promise you can follow up, for every counter.</p>
  <a class="cta" href="#team" (click)="go($event)">Choose your name</a></div>
  <svg viewBox="0 0 420 320" role="img" aria-label="Phone showing a visit route">
   <ellipse cx="215" cy="285" rx="180" ry="24" fill="#2b3a6b"/>
   <g fill="#8fa2e8"><path d="M35 190l45-26 45 26v55l-45 26-45-26z"/><path d="M305 160l40-23 40 23v70l-40 23-40-23z"/></g>
   <g fill="#c3cdf5"><path d="M35 190l45-26 45 26-45 26z"/><path d="M305 160l40-23 40 23-40 23z"/></g>
   <rect x="140" y="30" width="140" height="250" rx="22" fill="#10173a"/><rect x="150" y="46" width="120" height="218" rx="10" fill="#f4f6ff"/>
   <path d="M175 232C260 205 165 165 240 135S190 90 235 75" fill="none" stroke="#2f46d0" stroke-width="5" stroke-dasharray="10 8"/>
   <g fill="#f2a900"><circle cx="175" cy="232" r="12"/><circle cx="212" cy="178" r="12"/><circle cx="240" cy="135" r="12"/></g>
   <path d="M235 45c-22 0-22 27 0 44 22-17 22-44 0-44z" fill="#e5484d"/><circle cx="235" cy="65" r="7" fill="#fff"/>
   <rect x="282" y="52" width="100" height="56" rx="10" fill="#fff"/><g fill="#2f46d0"><rect x="296" y="82" width="12" height="16"/><rect x="316" y="72" width="12" height="26"/><rect x="336" y="64" width="12" height="34"/></g>
   <circle cx="90" cy="105" r="30" fill="#0f7b5f"/><path d="M76 105l10 10 19-20" fill="none" stroke="#fff" stroke-width="7"/>
  </svg></div></section>
}
<main [class.wide]="view==='home' || view==='admin'">
@if (err) { <div class="card">⚠ {{err}}</div> }
@if (busy) { <p>Loading…</p> }
@switch (view) {
 @case ('home') { <h2 id="team">Who is visiting today?</h2>
  <div class="team">@for (b of bdms; track b.code) { <button class="card person" (click)="beat(b.code)"><span class="avatar">{{b.name.charAt(0)}}</span><span><b>{{b.name}}</b><small>{{b.town}}</small></span></button> }</div> }
 @case ('beat') {
  <button class="btn alt back" (click)="view='home'">‹ Back</button><h2>Today’s shops</h2><div class="route">
  @for (s of list; track s.code) { <div class="stop"><span class="num">{{$index+1}}</span><button class="card" [disabled]="s.done" [class.completed]="s.done" (click)="open(s.code)"><span class="tag" [class]="'tag '+cls(s.tag)">{{s.tag}}</span><b>{{s.name}}</b><br><small>@if (s.done) {<b>✓ Completed today · {{s.state}}</b><br>}{{s.why}}@if (!s.located) { (location unknown)}</small></button></div> }
  </div>
  <button class="btn" (click)="n=n+1; beat(bdm)">Add one more shop</button> }
 @case ('shop') {
  <button class="btn alt back" (click)="beat(bdm)">‹ Back</button>
  <div class="card"><h2>{{shop.name}}</h2>{{shop.owner}} · {{shop.type}} · {{shop.status}} · credit {{shop.creditDays}} days<br><br><span [class]="'tag '+cls(shop.tag)">{{shop.tag}}</span>{{shop.why}}</div>
  <div class="card">Units by month<div class="bars">@for (x of shop.units; track x.m) { <div [style.height.%]="x.u/max*100"></div> }</div><div class="lab">@for (x of shop.units; track x.m) { <span>{{x.m.slice(5)}}: {{x.u}}</span> }</div></div>
  <div class="card">Last visit: {{shop.lastVisit}} {{shop.remark}}@if (shop.promise) {<br><b>Promised: {{shop.promise}}</b>}</div>
  <button class="btn" (click)="start()">Start visit</button> }
 @case ('visit') {
  <h2>{{shop.name}}</h2><span class="tag">{{ai ? 'AI questions' : 'Standard questions'}}</span>
  <div class="card">🕒 Started {{g.started}} · running {{elapsed}}<br>📍 {{g.gps}}</div>
  @if (shop.promise) { <div class="card ask"><b>Last promise: {{shop.promise}}</b><br>Was it kept?<div class="yn">@for (y of ['Yes','No']; track y) { <button type="button" [class.on]="f.kept===y" (click)="f.kept=y">{{y}}</button> }</div></div> }
  @if (g.gps?.startsWith('far')) { <div class="card ask"><label>You are far from this shop. Why?<select [(ngModel)]="f.far_reason"><option value="">Choose a reason</option><option>Met owner elsewhere</option><option>Shop has moved</option><option>Weak GPS indoors</option><option>Phone call visit</option></select></label></div> }
  <div class="card">@for (a of answers; track $index) { <label>{{a.q}}<input [(ngModel)]="a.a"></label> }
  <label>Main blocker<select [(ngModel)]="f.reason">@for (r of reasons; track r) { <option>{{r}}</option> }</select></label>@if (f.reason==='Other') { <label>Describe the problem<input [(ngModel)]="f.other"></label> }
  <label>What will we do?<input [(ngModel)]="f.promise"></label><label>By when<input type="date" [(ngModel)]="f.promise_by"></label>
  <label>Next order (units)<input type="number" min="0" [(ngModel)]="f.order_units"></label></div>
  <div class="card">@if (shop.assumed) {<small>Opening due is assumed (unpaid July bill). Confirm with the owner.</small>}<label>Amount due ₹<input type="number" min="0" [(ngModel)]="f.due"></label><label>Paid now ₹<input type="number" min="0" [(ngModel)]="f.paid"></label>
  <b>Balance ₹{{(f.due||0)-(f.paid||0)}}</b><label>Paid by<select [(ngModel)]="f.mode"><option>None</option><option>Cash</option><option>UPI</option></select></label>
  @if (f.mode==='UPI') { <label>UPI reference<input [(ngModel)]="f.ref"></label> }</div>
  <div class="card"><label>Overall summary of the meeting<textarea rows="4" [(ngModel)]="f.overall" placeholder="What happened, and anything else important"></textarea></label></div>
  @if (err) { <div class="card err">⚠ {{err}}</div> }
  <button class="btn" [disabled]="busy" (click)="end()">{{busy ? 'Saving…' : 'End visit'}}</button> }
 @case ('done') {
  <div class="card"><h2>Owner: scan to confirm</h2><img [src]="done.qr" alt="QR code"><p>Start {{done.started}}<br>End {{done.ended}}<br>GPS {{done.gps}}</p><small>Valid for 10 minutes, one use.</small>@if (local) {<br><a [href]="done.url" target="_blank">Open owner page (testing only)</a>}</div>
  <div class="card summary"><h3>Meeting summary</h3>{{done.reason}}</div>
  @if (reply_ === 'Unconfirmed') {<div class="card ask">⏳ Waiting for the owner to confirm…</div><button class="btn alt" (click)="next()">Owner can’t confirm, continue</button>}
  @else {<div class="card ack" [class.bad]="reply_==='Disputed'">{{reply_==='Confirmed' ? '✅ Owner confirmed this visit' : '⚠ Owner said this is not correct'}}</div><button class="btn" (click)="next()">Next shop</button>} }
 @case ('owner') {
  @if (own) { <div class="card"><h2>{{own.shop}}</h2>Next order: {{own.order_units}} units<br>We will: {{own.promise}} {{own.promise_by}}<br>Due ₹{{own.due}}<br>Paid ₹{{own.paid}} ({{own.mode}} {{own.ref}})<br><b>Balance ₹{{own.due-own.paid}}</b></div>
  <button class="btn" (click)="reply(true)">Confirm</button><button class="btn alt" (click)="reply(false)">Not correct</button> } }
 @case ('thanks') { <div class="card">Thank you.</div> }
 @case ('login') {
  <div class="card"><label>Admin password<input type="password" [(ngModel)]="pw"></label><button class="btn" (click)="login()">Log in</button></div>
  <button class="btn alt" (click)="view='home'">Back</button> }
 @case ('admin') {
  @if (!who) {
  <h2>Today’s overview</h2>
  <div class="over card"><div class="ring" [style.--p]="boss.total.pct"><b>{{boss.total.pct}}%</b></div><div><b class="big">{{boss.total.today}} / {{boss.total.target}}</b><br>planned visits completed today<br><small>Target: 6 shops per BDM</small></div></div>
  <div class="tiles">@for (t of tiles(boss.total); track t.label) { <div><b>{{t.value}}</b>{{t.label}}</div> }</div>
  <div class="actions"><a class="btn" href="/admin/report">⬇ Excel report</a><a class="btn alt" href="/admin/template">Task template</a><label class="btn alt">⬆ Assign existing shops<input type="file" hidden accept=".xlsx,.csv" (change)="upload($event)"></label></div>
  <h2>Team</h2><div class="areas">@for (t of boss.team; track t.code) { <button class="card area" (click)="pick(t)"><span class="tag">{{t.town}}</span><b>{{t.name}}</b><div class="prog"><i [style.width.%]="t.pct"></i></div><small>{{t.today}}/6 today · {{t.visits}} total @if (t.disputed) {· {{t.disputed}} disputed} @if (t.far) {· {{t.far}} far}</small></button> }</div>
  } @else {
  <button class="btn alt back" (click)="who=null; map=null">‹ All BDMs</button><button class="btn" (click)="pdf()">⬇ Save this BDM’s report as PDF</button><h2>{{who.name}} · {{who.town}}</h2>
  <div class="over card"><div class="ring" [style.--p]="who.pct"><b>{{who.pct}}%</b></div><div><b class="big">{{who.today}} / 6</b><br>visited today</div></div>
  <div class="tiles">@for (t of tiles(who); track t.label) { <div><b>{{t.value}}</b>{{t.label}}</div> }<div><b>₹{{who.balance.toLocaleString('en-IN')}}</b>Balance at visited shops</div></div>
  @if (map) { <iframe [src]="map" title="Visit location"></iframe> }
  <h2>Shops visited</h2>@for (v of who.log; track v.id) { <div class="card"><span [class]="'tag '+v.status">{{v.status}}</span><b>{{v.shop}}</b><br><small>{{v.started}} to {{v.ended}}<br>GPS {{v.gps}} @if (v.far_reason) {· Reason: {{v.far_reason}}} @if (v.kept) {· Last promise kept: {{v.kept}}}</small><br>Paid ₹{{v.paid}} · Order {{v.order_units}} units<span class="summary" style="display:block">{{v.reason}}</span>@if (v.lat) {<button class="btn alt back" (click)="show(v)">📍 Show on map</button>}</div> } @empty { <div class="card">No visits yet.</div> }
  <h2>Priority shops left</h2>@for (x of who.left; track x.code) { <div class="card"><span [class]="'tag '+cls(x.tag)">{{x.tag}}</span><b>{{x.name}}</b><br><small>{{x.why}}</small></div> }
  } } }</main>` })
class App {
  view = 'home'; err = ''; busy = false; bdms: any[] = []; list: any[] = []; shop: any; max = 1; n = 6; bdm = ''; pw = '';
  answers: any[] = []; ai = false; f: any; id = 0; done: any; own: any; boss: any; token = '';
  g: any = {}; elapsed = '0:00'; map: any; timer: any; safe = inject(DomSanitizer);
  reasons = ['No problem', 'Credit', 'Stock', 'Margin', 'Competitor', 'Low demand', 'Owner unavailable', 'Other'];
  local = ['localhost', '127.0.0.1'].includes(location.hostname);
  who: any = null;
  tiles(x: any) { return [{ label: 'Visits (all time)', value: x.visits }, { label: 'Owner confirmed', value: x.confirmed }, { label: 'Disputed', value: x.disputed }, { label: 'Far from shop', value: x.far }, { label: 'Promises kept', value: x.kept + ' / ' + (x.kept + x.broken) }, { label: 'Collected', value: '₹' + x.collected.toLocaleString('en-IN') }, { label: 'Units ordered', value: x.units }]; }
  reply_ = 'Unconfirmed'; poll: any;
  watch(id: number) { clearInterval(this.poll); this.reply_ = 'Unconfirmed';
    this.poll = setInterval(async () => { try { const r = await fetch('/api/status/' + id); const s = (await r.json()).status; if (s && s !== 'Unconfirmed') { this.reply_ = s; clearInterval(this.poll); } } catch {} }, 3000); }
  next() { clearInterval(this.poll); this.beat(this.bdm); scrollTo(0, 0); }
  pdf() { const t = document.title; document.title = `${this.who.name} - visit report ${new Date().toLocaleDateString('en-CA')}`; print(); document.title = t; }
  pick(t: any) { this.who = t; this.map = null; scrollTo(0, 0); }
  show(v: any) { this.map = this.safe.bypassSecurityTrustResourceUrl(`https://www.openstreetmap.org/export/embed.html?bbox=${v.lon - .004},${v.lat - .003},${v.lon + .004},${v.lat + .003}&layer=mapnik&marker=${v.lat},${v.lon}`); scrollTo({ top: 200, behavior: 'smooth' }); }
  home() { this.view = 'home'; this.err = ''; }
  go(e: Event) { e.preventDefault(); document.getElementById('team')?.scrollIntoView({ behavior: 'smooth' }); }
  cls(t: string) { return t === 'Gone quiet' ? 'quiet' : t; }
  constructor() {
    const m = location.pathname.match(/^\/owner\/(.+)$/);
    if (m) { this.token = m[1]; this.view = 'owner'; this.api('/api/owner/' + this.token).then(x => this.own = x); }
    else this.api('/api/bdms').then(x => this.bdms = x);
  }
  async api(url: string, body?: any) {
    this.err = ''; this.busy = true;
    try {
      const file = body instanceof FormData;
      const r = await fetch(url, body ? { method: 'POST', body: file ? body : JSON.stringify(body), headers: file ? {} : { 'Content-Type': 'application/json' } } : {});
      const json = r.headers.get('content-type')?.includes('json') ? await r.json() : {};
      if (!r.ok) throw new Error(json.detail || 'Request failed');
      return json;
    } catch (e: any) { this.err = e.message; throw e; } finally { this.busy = false; }
  }
  async beat(code: string) { if (code !== this.bdm) this.n = 6; this.bdm = code; this.list = await this.api(`/api/beat/${code}?n=${this.n}`); this.view = 'beat'; }
  async open(code: string) { this.shop = await this.api('/api/shop/' + code); this.max = Math.max(1, ...this.shop.units.map((x: any) => x.u)); this.view = 'shop'; }
  async start() {
    const p: any = await new Promise(ok => navigator.geolocation ? navigator.geolocation.getCurrentPosition(x => ok({ lat: x.coords.latitude, lon: x.coords.longitude, acc: Math.round(x.coords.accuracy) }), () => ok({}), { timeout: 8000, enableHighAccuracy: true }) : ok({}));
    const s = await this.api(`/api/start/${this.bdm}/${this.shop.code}`, p);
    this.id = s.id; this.g = { ...p, ...s };
    const t0 = Date.now(); clearInterval(this.timer); this.elapsed = '0:00';
    this.timer = setInterval(() => { const n = Math.floor((Date.now() - t0) / 1000); this.elapsed = `${Math.floor(n / 60)}:${String(n % 60).padStart(2, '0')}`; }, 1000);
    const q = await this.api('/api/questions/' + this.shop.code);
    this.ai = q.ai; this.answers = q.questions.map((x: string) => ({ q: x, a: '' }));
    this.f = { reason: 'No problem', promise: '', promise_by: '', order_units: 0, due: Math.max(0, this.shop.balance), paid: 0, mode: 'None', ref: '', kept: '', far_reason: '', other: '', overall: '' }; this.view = 'visit';
  }
  async end() { await this.api('/api/visit/' + this.id, { ...this.f, answers: this.answers }); clearInterval(this.timer); this.done = await this.api('/api/done/' + this.id); this.watch(this.id); scrollTo(0, 0); this.view = 'done'; }
  async reply(ok: boolean) { await this.api('/api/owner/' + this.token, { ok }); this.view = 'thanks'; }
  async login() { const d = new FormData(); d.append('password', this.pw); await this.api('/login', d); await this.admin(); }
  async admin() { this.boss = await this.api('/api/boss'); this.who = null; this.map = null; this.view = 'admin'; }
  async upload(e: any) { const d = new FormData(); d.append('file', e.target.files[0]); await this.api('/admin/upload', d); await this.admin(); }
}
bootstrapApplication(App);
