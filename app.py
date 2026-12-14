"""Community Run race desk: registration, results, and an OS paging demo.

Run with:  python -m pip install -r requirements.txt
          python app.py
Then open http://127.0.0.1:5000
"""
from __future__ import annotations

import csv
import io
import sqlite3
import threading
from collections import OrderedDict
from contextlib import closing
from pathlib import Path

from flask import Flask, Response, abort, redirect, render_template_string, request, url_for

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "community_run.db"
app = Flask(__name__)


class DemandPager:
    """A small LRU page cache representing a limited set of RAM frames.

    The runner records live in SQLite (the backing store). A profile lookup
    faults into the simulated RAM cache when its bib page is not resident.
    This is an educational simulation, not actual operating-system paging.
    """

    def __init__(self, capacity: int = 3) -> None:
        self.capacity = capacity
        self.frames: OrderedDict[int, None] = OrderedDict()
        self.hits = 0
        self.faults = 0
        self.last_lookup = "—"
        self.lock = threading.Lock()

    def lookup(self, bib: int) -> None:
        with self.lock:
            if bib in self.frames:
                self.hits += 1
                self.frames.move_to_end(bib)
                self.last_lookup = f"Bib {bib} · RAM hit"
                return
            self.faults += 1
            if len(self.frames) >= self.capacity:
                self.frames.popitem(last=False)  # evict least recently used page
            self.frames[bib] = None
            self.last_lookup = f"Bib {bib} · page fault → loaded"

    def resize(self, capacity: int) -> None:
        with self.lock:
            self.capacity = capacity
            while len(self.frames) > capacity:
                self.frames.popitem(last=False)

    def reset(self) -> None:
        with self.lock:
            self.frames.clear()
            self.hits = self.faults = 0
            self.last_lookup = "—"

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "capacity": self.capacity,
                "frames": list(self.frames.keys()),
                "hits": self.hits,
                "faults": self.faults,
                "hit_rate": round(100 * self.hits / (self.hits + self.faults)) if self.hits + self.faults else None,
                "last_lookup": self.last_lookup,
            }


pager = DemandPager()


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def initialize() -> None:
    with closing(connect()) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS runners (
            bib INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            age INTEGER NOT NULL,
            phone TEXT NOT NULL DEFAULT '',
            finish_time TEXT NOT NULL DEFAULT ''
        )""")
        # Start bib numbering at 101 for a friendlier event bib.
        db.execute("INSERT OR IGNORE INTO sqlite_sequence(name, seq) VALUES('runners', 100)")
        db.commit()


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Common Ground Run | Race Desk</title>
<style>
:root{--ink:#18332c;--muted:#60756e;--green:#17634d;--lime:#c6ee6b;--paper:#f5f5ed;--line:#dce4d9}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:14px system-ui,-apple-system,"Segoe UI",sans-serif}header{background:#123f34;color:#fff;padding:22px max(18px,calc((100vw - 1160px)/2));display:flex;justify-content:space-between;align-items:center}.brand{font-weight:900;letter-spacing:.04em}.brand small{display:block;color:#c4d6cf;font-weight:400;letter-spacing:0}main{max-width:1160px;margin:28px auto;padding:0 20px}.hero{display:flex;justify-content:space-between;align-items:end;margin-bottom:20px;gap:20px}.eyebrow{color:var(--green);font-size:10px;font-weight:800;letter-spacing:.13em;text-transform:uppercase}h1{font-size:32px;letter-spacing:-.05em;margin:5px 0}h2{font-size:16px;margin:0}p{color:var(--muted);margin:5px 0}.stats{display:flex;gap:9px}.stat,.panel{background:white;border:1px solid var(--line);border-radius:15px;padding:17px}.stat strong{display:block;font-size:21px}.stat small{font-size:9px;color:var(--muted);text-transform:uppercase;letter-spacing:.1em}.grid{display:grid;grid-template-columns:minmax(260px,.8fr) minmax(0,1.6fr);gap:16px;align-items:start}.panel-head{display:flex;justify-content:space-between;gap:12px;margin-bottom:15px}.panel-head p{font-size:11px}.tag{color:var(--green);font-size:9px;font-weight:800;letter-spacing:.1em}label{display:block;font-size:11px;font-weight:750;margin:0 0 5px}input,select{width:100%;border:1px solid #d8e1d8;border-radius:9px;background:#fcfdf9;padding:10px;color:var(--ink);font:inherit;font-size:12px}.field{margin-bottom:11px}.row{display:grid;grid-template-columns:1fr 1fr;gap:9px}button,.button{border:0;border-radius:9px;padding:9px 12px;font:inherit;font-size:11px;font-weight:800;cursor:pointer;text-decoration:none;display:inline-block}.primary{width:100%;background:var(--green);color:white;padding:11px}.secondary{background:#eaf1e8;color:#235541}.toolbar{display:flex;gap:8px;margin-bottom:11px}.toolbar input{flex:1;min-width:100px}.toolbar select{width:130px}.table-wrap{overflow:auto;border:1px solid #e4eae1;border-radius:10px}table{border-collapse:collapse;width:100%;text-align:left;white-space:nowrap;font-size:11px}th{padding:10px;background:#f7f9f4;color:#71847a;font-size:9px;text-transform:uppercase;letter-spacing:.08em}td{padding:11px;border-top:1px solid #edf0e9}.bib{color:#20604a;font-weight:850}.actions{display:flex;gap:5px;justify-content:end}.actions button{padding:6px 8px;font-size:10px}.muted{color:#819087}.empty{text-align:center;color:var(--muted);padding:26px;font-size:12px}.memory{margin-top:16px;background:#173f35;color:white;border-radius:15px;padding:17px}.memory p{color:#bad0c6;font-size:11px;max-width:700px}.memory-controls{display:flex;align-items:center;gap:8px;margin:12px 0;flex-wrap:wrap}.memory-controls label{color:#d0e0d8;margin:0}.memory-controls select{width:auto;min-width:75px;padding:7px}.frames{display:flex;gap:7px;flex-wrap:wrap}.frame{border:1px solid #4b7567;background:#204d41;color:#e9f4e9;border-radius:8px;padding:7px 9px;font-size:10px;min-width:80px}.frame small{display:block;color:#a8c1b5;font-size:8px;text-transform:uppercase}.frame.empty{border-style:dashed;color:#86a398}.memory-foot{display:flex;gap:20px;flex-wrap:wrap;margin-top:12px;color:#bfd2c8;font-size:10px}.memory-foot b{color:var(--lime)}.note{text-align:center;color:#85928a;font-size:10px;margin:17px}.inline{display:inline}.inline button{padding:7px 9px}.certificate{max-width:760px;margin:45px auto;background:#fff;border:8px double var(--green);padding:55px;text-align:center}.certificate h1{font-family:Georgia,serif;color:var(--green);font-size:42px}.certificate .name{font:34px Georgia,serif;margin:26px}.certmeta{display:flex;justify-content:space-around;border-top:1px solid #bbb;padding-top:18px;margin-top:36px;font-size:12px}@media(max-width:800px){.grid{grid-template-columns:1fr}.hero{align-items:start;flex-direction:column}.stats{width:100%}.stat{flex:1}}@media(max-width:520px){main{padding:0 13px}.toolbar{flex-wrap:wrap}.toolbar input{flex-basis:100%}.toolbar select{flex:1}.panel{padding:14px}.stat{padding:11px}header{padding:18px}.certificate{padding:25px}.certificate h1{font-size:32px}}
@media print{body *{visibility:hidden!important}.certificate,.certificate *{visibility:visible!important}.certificate{display:block!important;position:absolute;inset:0;margin:0;width:100%;height:100vh;max-width:none;display:grid!important;align-content:center;border-width:8px}}
</style></head><body>
<header><div class="brand">↗ &nbsp; COMMON GROUND RUN<small>Race day registration & results desk</small></div><span>● EVENT DESK · READY</span></header>
<main><section class="hero"><div><div class="eyebrow">Community run · Race operations</div><h1>Runner desk</h1><p>Register on the spot. Find a runner fast. Print their finish certificate.</p></div><div class="stats"><div class="stat"><strong>{{ runners|length }}</strong><small>Registered</small></div><div class="stat"><strong>{{ finished }}</strong><small>Finished</small></div><div class="stat"><strong>{{ (memory.hit_rate|string + '%') if memory.hit_rate is not none else '—' }}</strong><small>Page hit rate</small></div></div></section>
<section class="grid"><article class="panel"><div class="panel-head"><div><h2>Quick registration</h2><p>Add a runner to the live event list.</p></div><span class="tag">01 / ENTRY</span></div>
<form method="post" action="{{ url_for('register') }}"><div class="field"><label for="name">Runner name</label><input id="name" name="name" required maxlength="70" placeholder="e.g. Aisha Rahman"></div><div class="row"><div class="field"><label for="category">Race category</label><select id="category" name="category">{% for c in categories %}<option>{{ c }}</option>{% endfor %}</select></div><div class="field"><label for="age">Age</label><input id="age" name="age" type="number" min="3" max="110" required placeholder="Age"></div></div><div class="field"><label for="phone">Contact number</label><input id="phone" name="phone" type="tel" placeholder="Optional"></div><button class="primary">＋ &nbsp; Register runner</button></form><p style="font-size:10px;margin-top:10px">Bib numbers are automatic. Records are saved in a local SQLite database.</p></article>
<article class="panel"><div class="panel-head"><div><h2>Registration & results</h2><p>Search by runner or bib. Record finish times and print certificates.</p></div><span class="tag">02 / RESULTS</span></div>
<form class="toolbar" method="get"><input name="q" value="{{ query }}" type="search" placeholder="⌕ Search name or bib number…"><select name="category"><option value="">All categories</option>{% for c in categories %}<option value="{{ c }}" {{ 'selected' if category == c else '' }}>{{ c }}</option>{% endfor %}</select><button class="secondary">Search</button><a class="button secondary" href="{{ url_for('export_csv') }}">Export CSV</a></form>
<div class="table-wrap"><table><thead><tr><th>Bib</th><th>Runner</th><th>Category</th><th>Finish</th><th style="text-align:right">Actions</th></tr></thead><tbody>{% for r in runners %}<tr><td class="bib">{{ r.bib }}</td><td><b>{{ r.name }}</b><br><span class="muted">Age {{ r.age }}</span></td><td>{{ r.category }}</td><td>{{ r.finish_time or '—' }}</td><td><div class="actions"><form class="inline" method="post" action="{{ url_for('record_finish', bib=r.bib) }}"><input type="hidden" name="return_to" value="{{ return_to }}"><input aria-label="Finish time" name="finish_time" placeholder="HH:MM:SS" value="{{ r.finish_time }}" style="width:85px;padding:6px"><button class="secondary">Save</button></form>{% if r.finish_time %}<a class="button secondary" href="{{ url_for('certificate', bib=r.bib) }}" target="_blank">Print</a>{% endif %}</div></td></tr>{% endfor %}</tbody></table>{% if not runners %}<div class="empty">No runners match this view.</div>{% endif %}</div></article></section>
<section class="memory"><div class="panel-head"><div><h2>OS memory lab · Runner profile paging</h2><p>Runner records are virtual pages backed by SQLite. Profile lookups check simulated RAM frames; a miss triggers demand paging and LRU replacement.</p></div><span class="tag" style="color:var(--lime)">DEMAND PAGING · LRU</span></div><div class="memory-controls"><form method="post" action="{{ url_for('memory_capacity') }}" class="inline"><label for="capacity">RAM frames</label> <select id="capacity" name="capacity" onchange="this.form.submit()">{% for n in range(2,7) %}<option value="{{ n }}" {{ 'selected' if memory.capacity == n else '' }}>{{ n }}</option>{% endfor %}</select></form><form method="post" action="{{ url_for('memory_reset') }}" class="inline"><button class="secondary">Reset memory stats</button></form></div><div class="frames">{% for i in range(memory.capacity) %}{% if i < memory.frames|length %}<div class="frame"><small>RAM frame {{ i+1 }}</small>Bib {{ memory.frames[i] }}</div>{% else %}<div class="frame empty"><small>RAM frame {{ i+1 }}</small>Empty</div>{% endif %}{% endfor %}</div><div class="memory-foot"><span>Last lookup: <b>{{ memory.last_lookup }}</b></span><span>Page faults: <b>{{ memory.faults }}</b></span><span>Hits: <b>{{ memory.hits }}</b></span><span>Virtual pages: <b>{{ total }}</b></span></div></section><p class="note">Paging is simulated in Python to demonstrate demand paging, RAM frames, page faults, and LRU replacement.</p></main></body></html>"""

CERTIFICATE = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Finisher certificate</title><style>body{font:16px system-ui;color:#18332c;margin:0}.certificate{margin:6vh auto;max-width:780px;min-height:78vh;border:8px double #17634d;padding:45px;text-align:center;display:grid;align-content:center}.kicker{text-transform:uppercase;letter-spacing:.2em;font-size:12px}.certificate h1{color:#17634d;font:44px Georgia,serif;margin:18px}.name{font:36px Georgia,serif;margin:25px}.time{font-size:20px;font-weight:bold}.meta{display:flex;justify-content:space-around;border-top:1px solid #bbb;padding-top:20px;margin-top:40px;font-size:13px}@media print{.certificate{margin:0;max-width:none;height:95vh;page-break-inside:avoid}}</style><section class="certificate"><div class="kicker">Common Ground Run · Official finisher</div><h1>Certificate<br>of Achievement</h1><p>This certifies that</p><div class="name">{{ runner.name }}</div><p>successfully completed the</p><h2>{{ runner.category }}</h2><p class="time">Finish time &nbsp; {{ runner.finish_time }}</p><div class="meta"><span>Runner bib<br><b>{{ runner.bib }}</b></span><span>Community Run<br><b>Race Day</b></span><span>Achievement<br><b>FINISHER</b></span></div></section><script>window.addEventListener('load',()=>window.print())</script></html>"""

CATEGORIES = ("5K Fun Run", "10K Challenge", "Kids Dash", "Walk & Roll")


@app.get("/")
def index():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    sql = "SELECT * FROM runners WHERE 1=1"
    args: list[object] = []
    if query:
        sql += " AND (lower(name) LIKE ? OR CAST(bib AS TEXT) LIKE ?)"
        args.extend([f"%{query.lower()}%", f"%{query}%"])
    if category in CATEGORIES:
        sql += " AND category = ?"
        args.append(category)
    sql += " ORDER BY bib DESC"
    with closing(connect()) as db:
        runners = db.execute(sql, args).fetchall()
        total = db.execute("SELECT COUNT(*) FROM runners").fetchone()[0]
        finished = db.execute("SELECT COUNT(*) FROM runners WHERE finish_time != ''").fetchone()[0]
    # Searching produces realistic virtual-memory access patterns. Cache pages
    # for each matching profile, including concurrent requests safely.
    for runner in runners:
        pager.lookup(runner["bib"])
    return render_template_string(PAGE, runners=runners, finished=finished, total=total,
                                  memory=pager.snapshot(), categories=CATEGORIES,
                                  query=query, category=category,
                                  return_to=url_for("index", q=query, category=category))


@app.post("/register")
def register():
    name = request.form.get("name", "").strip()
    age_raw = request.form.get("age", "")
    category = request.form.get("category", "")
    if not name or len(name) > 70 or category not in CATEGORIES:
        abort(400, "Please provide a valid runner name and race category.")
    try:
        age = int(age_raw)
    except ValueError:
        abort(400, "Age must be a number.")
    if not 3 <= age <= 110:
        abort(400, "Age must be between 3 and 110.")
    with closing(connect()) as db:
        cur = db.execute("INSERT INTO runners(name,category,age,phone) VALUES(?,?,?,?)",
                         (name, category, age, request.form.get("phone", "").strip()))
        db.commit()
        bib = cur.lastrowid
    pager.lookup(bib)
    return redirect(url_for("index"))


@app.post("/runner/<int:bib>/finish")
def record_finish(bib: int):
    finish_time = request.form.get("finish_time", "").strip()
    with closing(connect()) as db:
        cur = db.execute("UPDATE runners SET finish_time=? WHERE bib=?", (finish_time[:30], bib))
        db.commit()
        if not cur.rowcount:
            abort(404)
    pager.lookup(bib)
    return redirect(request.form.get("return_to") or url_for("index"))


@app.get("/runner/<int:bib>/certificate")
def certificate(bib: int):
    with closing(connect()) as db:
        runner = db.execute("SELECT * FROM runners WHERE bib=?", (bib,)).fetchone()
    if runner is None:
        abort(404)
    if not runner["finish_time"]:
        abort(400, "Save a finish time before printing the certificate.")
    pager.lookup(bib)
    return render_template_string(CERTIFICATE, runner=runner)


@app.get("/export.csv")
def export_csv():
    with closing(connect()) as db:
        runners = db.execute("SELECT bib,name,category,age,phone,finish_time FROM runners ORDER BY bib").fetchall()
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(("Bib", "Name", "Category", "Age", "Contact", "Finish time"))
    writer.writerows(tuple(r) for r in runners)
    return Response("\ufeff" + output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=community-run-results.csv"})


@app.post("/memory/capacity")
def memory_capacity():
    try:
        capacity = int(request.form.get("capacity", "3"))
    except ValueError:
        capacity = 3
    pager.resize(max(2, min(6, capacity)))
    return redirect(url_for("index"))


@app.post("/memory/reset")
def memory_reset():
    pager.reset()
    return redirect(url_for("index"))


initialize()

if __name__ == "__main__":
    # Debug mode is intentionally off so the event desk is not exposed via the
    # Werkzeug development debugger. For a real public event, use a production WSGI server.
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
