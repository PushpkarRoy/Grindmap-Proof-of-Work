"""Study Tracker - Phase 1: database + local server for the dashboard.
Run:  python app.py      Stop: Ctrl+C
Everything stays on your computer. No internet, no extra libraries."""
import sqlite3, json, os, webbrowser, datetime as dt
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "tracker.db")
PORT = 8765


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def init():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY, date TEXT, title TEXT, descr TEXT DEFAULT '',
            status TEXT DEFAULT 'Not Done', note TEXT DEFAULT '',
            resched_to TEXT DEFAULT '', carry INTEGER DEFAULT 0, parent INTEGER);
        CREATE TABLE IF NOT EXISTS days(date TEXT PRIMARY KEY, note TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS study(date TEXT PRIMARY KEY, seconds INTEGER DEFAULT 0);
        """)
        try:
            c.execute("ALTER TABLE tasks ADD COLUMN priority TEXT DEFAULT 'Medium'")
        except sqlite3.OperationalError:
            pass  # column already exists


def copy_task(c, t, target):
    """Create a copy of task t on date `target` unless one already exists."""
    if c.execute("SELECT 1 FROM tasks WHERE parent=? AND date=?", (t["id"], target)).fetchone():
        return
    c.execute("INSERT INTO tasks(date,title,descr,status,parent,priority) VALUES(?,?,?,?,?,?)",
              (target, t["title"], t["descr"], "Not Done", t["id"], t["priority"]))


def save_task(b):
    with db() as c:
        if b.get("id"):
            c.execute("UPDATE tasks SET title=?,descr=?,status=?,note=?,resched_to=?,carry=?,priority=? WHERE id=?",
                      (b["title"], b.get("descr", ""), b["status"], b.get("note", ""),
                       b.get("resched_to", ""), int(b.get("carry", 0)), b.get("priority", "Medium"), b["id"]))
            tid = b["id"]
        else:
            tid = c.execute("INSERT INTO tasks(date,title,priority) VALUES(?,?,?)",
                            (b["date"], b["title"], b.get("priority", "Medium"))).lastrowid
        t = c.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
        if t["status"] == "Rescheduled" and t["resched_to"]:
            copy_task(c, t, t["resched_to"])
        if t["carry"] and t["status"] != "Done":
            nxt = (dt.date.fromisoformat(t["date"]) + dt.timedelta(days=1)).isoformat()
            copy_task(c, t, nxt)


def heat():
    out = {}
    with db() as c:
        for r in c.execute("""SELECT date, COUNT(*) p,
                SUM(CASE status WHEN 'Done' THEN 1 WHEN 'In Review' THEN 0.5 ELSE 0 END) s, SUM(status='Done') d
                FROM tasks WHERE status!='Rescheduled' GROUP BY date"""):
            out.setdefault(r["date"], {}).update(planned=r["p"], score=r["s"], done=r["d"])
        for r in c.execute("SELECT date, seconds FROM study"):
            out.setdefault(r["date"], {})["sec"] = r["seconds"]
    return out


def day(date):
    with db() as c:
        tasks = [dict(r) for r in c.execute("SELECT * FROM tasks WHERE date=? ORDER BY CASE priority WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END, id", (date,))]
        n = c.execute("SELECT note FROM days WHERE date=?", (date,)).fetchone()
        s = c.execute("SELECT seconds FROM study WHERE date=?", (date,)).fetchone()
    return {"tasks": tasks, "note": n["note"] if n else "", "seconds": s["seconds"] if s else 0}


class H(BaseHTTPRequestHandler):
    def send(self, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/api/heat":
            self.send(heat())
        elif u.path == "/api/day":
            self.send(day(q["date"][0]))
        else:
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self.send(f.read(), "text/html; charset=utf-8")

    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        p = urlparse(self.path).path
        with db() as c:
            if p == "/api/task":
                pass
            elif p == "/api/task/delete":
                c.execute("DELETE FROM tasks WHERE id=?", (b["id"],))
            elif p == "/api/day":
                c.execute("INSERT INTO days(date,note) VALUES(?,?) ON CONFLICT(date) DO UPDATE SET note=excluded.note",
                          (b["date"], b["note"]))
            elif p == "/api/study":
                c.execute("""INSERT INTO study(date,seconds) VALUES(?,?)
                             ON CONFLICT(date) DO UPDATE SET seconds=MAX(0,seconds+excluded.seconds)""",
                          (b["date"], int(b["add_seconds"])))
        if p == "/api/task":
            save_task(b)
        self.send({"ok": True})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    init()
    print(f"Study Tracker running at http://localhost:{PORT}  (Ctrl+C to stop)")
    webbrowser.open(f"http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()