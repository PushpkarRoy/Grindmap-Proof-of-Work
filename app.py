"""Study Tracker - Phase 1: database + local server for the dashboard.
Run:  python app.py      Stop: Ctrl+C
Everything stays on your computer. No internet, no extra libraries."""
import sqlite3, json, os, shutil, glob, base64, webbrowser, datetime as dt
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "tracker.db")
PORT = 8765
PHOTOS = os.path.join(HERE, "photos")


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c


def backup():
    """Save a dated copy of tracker.db once per day (keeps the newest 14)."""
    if not os.path.exists(DB):
        return
    d = os.path.join(HERE, "backups")
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, f"tracker-{dt.date.today().isoformat()}.db")
    if not os.path.exists(f):
        shutil.copy2(DB, f)
    for old in sorted(glob.glob(os.path.join(d, "tracker-*.db")))[:-14]:
        os.remove(old)


def expire():
    """The day is over: tasks still 'Not Done' become 'Not Completed'."""
    with db() as c:
        c.execute("UPDATE tasks SET status='Not Completed' WHERE status='Not Done' AND date<?",
                  (dt.date.today().isoformat(),))


def init():
    backup()
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY, date TEXT, title TEXT, descr TEXT DEFAULT '',
            status TEXT DEFAULT 'Not Done', note TEXT DEFAULT '',
            resched_to TEXT DEFAULT '', carry INTEGER DEFAULT 0, parent INTEGER);
        CREATE TABLE IF NOT EXISTS days(date TEXT PRIMARY KEY, note TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS study(date TEXT PRIMARY KEY, seconds INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS photos(id INTEGER PRIMARY KEY, date TEXT, file TEXT);
        CREATE TABLE IF NOT EXISTS diary(date TEXT PRIMARY KEY, text TEXT DEFAULT '');
        """)
        try:
            c.execute("ALTER TABLE tasks ADD COLUMN priority TEXT DEFAULT 'Medium'")
        except sqlite3.OperationalError:
            pass  # column already exists
    os.makedirs(PHOTOS, exist_ok=True)


def copy_task(c, t, target):
    """Create a copy of task t on date `target` unless one already exists."""
    if c.execute("SELECT 1 FROM tasks WHERE parent=? AND date=?", (t["id"], target)).fetchone():
        return False
    c.execute("INSERT INTO tasks(date,title,descr,status,parent,priority) VALUES(?,?,?,?,?,?)",
              (target, t["title"], t["descr"], "Not Done", t["id"], t["priority"]))
    return True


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
    expire()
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
    expire()
    with db() as c:
        tasks = [dict(r) for r in c.execute("SELECT * FROM tasks WHERE date=? ORDER BY CASE priority WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END, id", (date,))]
        n = c.execute("SELECT note FROM days WHERE date=?", (date,)).fetchone()
        s = c.execute("SELECT seconds FROM study WHERE date=?", (date,)).fetchone()
        ph = [dict(r) for r in c.execute("SELECT id,file FROM photos WHERE date=? ORDER BY id", (date,))]
        dy = c.execute("SELECT text FROM diary WHERE date=?", (date,)).fetchone()
    for p in ph:
        f = os.path.join(PHOTOS, p.pop("file"))
        p["v"] = int(os.path.getmtime(f)) if os.path.exists(f) else 0
    return {"tasks": tasks, "note": n["note"] if n else "", "seconds": s["seconds"] if s else 0,
            "photos": ph, "summary": dy["text"] if dy else ""}


def save_photo(date, data, pid=None):
    """Store one picture (the browser already shrinks it to a JPEG). Max 3 per day."""
    raw = base64.b64decode(data.split(",", 1)[1])
    if not raw.startswith(b"\xff\xd8"):
        raise ValueError("Please use a JPG, PNG or WebP picture")
    with db() as c:
        if pid is None:
            dt.date.fromisoformat(date)
            if c.execute("SELECT COUNT(*) FROM photos WHERE date=?", (date,)).fetchone()[0] >= 3:
                raise ValueError("Maximum 3 pictures per day")
            pid = c.execute("INSERT INTO photos(date,file) VALUES(?,'')", (date,)).lastrowid
            c.execute("UPDATE photos SET file=? WHERE id=?", (f"{date}-{pid}.jpg", pid))
        f = c.execute("SELECT file FROM photos WHERE id=?", (pid,)).fetchone()["file"]
    with open(os.path.join(PHOTOS, f), "wb") as fh:
        fh.write(raw)


def del_photo(pid):
    with db() as c:
        r = c.execute("SELECT file FROM photos WHERE id=?", (pid,)).fetchone()
        c.execute("DELETE FROM photos WHERE id=?", (pid,))
    if r and os.path.exists(os.path.join(PHOTOS, r["file"])):
        os.remove(os.path.join(PHOTOS, r["file"]))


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
        elif u.path.startswith("/photo/"):
            with db() as c:
                r = c.execute("SELECT file FROM photos WHERE id=?", (int(u.path[7:]),)).fetchone()
            if not r:
                return self.send_error(404)
            with open(os.path.join(PHOTOS, r["file"]), "rb") as f:
                self.send(f.read(), "image/jpeg")
        else:
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                self.send(f.read(), "text/html; charset=utf-8")

    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        p = urlparse(self.path).path
        if p == "/api/task/repeat":  # "Do it again": copy a task to another day
            try:
                dt.date.fromisoformat(b["to"])
                with db() as c:
                    t = c.execute("SELECT * FROM tasks WHERE id=?", (b["id"],)).fetchone()
                    made = bool(t) and copy_task(c, t, b["to"])
                return self.send({"ok": True, "created": made})
            except Exception as e:
                return self.send({"error": str(e)})
        if p.startswith("/api/photo") or p == "/api/diary":
            try:
                if p == "/api/photo":
                    save_photo(b["date"], b["data"])
                elif p == "/api/photo/replace":
                    save_photo(None, b["data"], b["id"])
                elif p == "/api/photo/delete":
                    del_photo(b["id"])
                else:
                    with db() as c:
                        c.execute("INSERT INTO diary(date,text) VALUES(?,?) ON CONFLICT(date) DO UPDATE SET text=excluded.text",
                                  (b["date"], b["text"]))
                return self.send({"ok": True})
            except Exception as e:
                return self.send({"error": str(e)})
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