"""Proof of Work - flip clock widget.
Run:  python widget.py     (small window, stays on top, drag it anywhere)
Saves study time to tracker.db every minute. Works offline, no extra libraries."""
import tkinter as tk, sqlite3, os, time, datetime as dt
from collections import defaultdict
try:
    import winsound
except ImportError:
    winsound = None

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "tracker.db")
BG, CARD, FG, MU, PUR, AMB = "#16171a", "#2a2c31", "#f2f0eb", "#8b8f98", "#b794ff", "#e0b341"
FONT = ("Bahnschrift SemiBold", 34)
STUDY_MIN, BREAK_MIN = 50, 10


def _con():
    c = sqlite3.connect(DB, timeout=5)
    c.execute("CREATE TABLE IF NOT EXISTS study(date TEXT PRIMARY KEY, seconds INTEGER DEFAULT 0)")
    return c


def db_add(date, secs):
    c = _con()
    c.execute("INSERT INTO study(date,seconds) VALUES(?,?) ON CONFLICT(date) DO UPDATE SET seconds=seconds+excluded.seconds",
              (date, secs))
    c.commit()
    c.close()


def db_get(date):
    c = _con()
    r = c.execute("SELECT seconds FROM study WHERE date=?", (date,)).fetchone()
    c.close()
    return r[0] if r else 0


class Card:
    """One flip card: top half + bottom half, with a flap that folds when the number changes."""
    def __init__(s, parent, w=80, h=80):
        s.w, s.H = w, h // 2 - 1
        s.f = tk.Frame(parent, width=w, height=h, bg=BG)
        s.top = s._half(0)
        s.bot = s._half(s.H + 2)
        s.val, s.flap, s.job = None, None, None

    def _half(s, y):
        c = tk.Canvas(s.f, width=s.w, height=s.H, bg=CARD, highlightthickness=0)
        c.place(x=0, y=y)
        return c

    def _draw(s, c, txt, y):
        c.delete("all")
        c.create_text(s.w // 2, y, text=txt, fill=FG, font=FONT)

    def set(s, txt):
        if txt == s.val:
            return
        old, s.val = s.val, txt
        if s.job:
            s.f.after_cancel(s.job)
            s.job = None
        if s.flap:
            s.flap.destroy()
            s.flap = None
        if old is None:
            s._draw(s.top, txt, s.H)
            s._draw(s.bot, txt, 0)
            return
        s._draw(s.top, txt, s.H)
        s._step(old, txt, 0)

    def _step(s, old, new, i, n=5):
        if s.flap:
            s.flap.destroy()
            s.flap = None
        if i >= 2 * n:
            s._draw(s.bot, new, 0)
            s.job = None
            return
        if i < n:  # old top half folds down
            hh = max(1, int(s.H * (1 - (i + 1) / n)))
            s.flap = tk.Canvas(s.f, width=s.w, height=hh, bg=CARD, highlightthickness=0)
            s.flap.create_text(s.w // 2, hh, text=old, fill=FG, font=FONT)
            s.flap.place(x=0, y=s.H, anchor="sw")
        else:      # new bottom half unfolds
            hh = max(1, int(s.H * ((i - n + 1) / n)))
            s.flap = tk.Canvas(s.f, width=s.w, height=hh, bg=CARD, highlightthickness=0)
            s.flap.create_text(s.w // 2, 0, text=new, fill=FG, font=FONT)
            s.flap.place(x=0, y=s.H + 2, anchor="nw")
        s.job = s.f.after(28, s._step, old, new, i + 1)


class Widget:
    def __init__(s):
        r = s.r = tk.Tk()
        r.overrideredirect(True)
        r.attributes("-topmost", True)
        r.configure(bg=BG)
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        r.geometry(f"290x215+{sw - 310}+{sh - 300}")
        bar = tk.Frame(r, bg=BG)
        bar.pack(fill="x", padx=10, pady=(8, 0))
        tk.Label(bar, text="Proof of Work", fg=MU, bg=BG, font=("Bahnschrift", 10)).pack(side="left")
        x = tk.Label(bar, text="\u2715", fg=MU, bg=BG, cursor="hand2")
        x.pack(side="right")
        x.bind("<Button-1>", lambda e: s.quit())
        s.model = tk.Label(bar, text="Study", fg=PUR, bg=BG, font=("Bahnschrift", 10))
        s.model.pack(side="right", padx=10)
        row = tk.Frame(r, bg=BG)
        row.pack(pady=10)
        s.cards = [Card(row) for _ in range(3)]
        for c in s.cards:
            c.f.pack(side="left", padx=4)
        s.todayl = tk.Label(r, text="Today  0h 00m", fg=PUR, bg=BG, font=("Bahnschrift", 13))
        s.todayl.pack()
        bf = tk.Frame(r, bg=BG)
        bf.pack(pady=10)
        mk = lambda t, cmd: tk.Button(bf, text=t, command=cmd, bg="#272a30", fg=FG, bd=0, relief="flat",
                                      activebackground="#3a3d44", activeforeground=FG, padx=12, pady=4, cursor="hand2")
        s.bstart = mk("Start", s.toggle)
        s.bstop = mk("Stop", s.stop)
        s.bpomo = mk("Pomodoro: Off", s.toggle_pomo)
        for b in (s.bstart, s.bstop, s.bpomo):
            b.pack(side="left", padx=3)
        for w in (r, bar, row, s.todayl):  # drag the window
            w.bind("<ButtonPress-1>", lambda e: setattr(s, "_d", (e.x_root - r.winfo_x(), e.y_root - r.winfo_y())))
            w.bind("<B1-Motion>", lambda e: r.geometry(f"+{e.x_root - s._d[0]}+{e.y_root - s._d[1]}"))
        s.running, s.session = False, 0.0
        s.pomo, s.phase, s.remain = False, "study", STUDY_MIN * 60
        s.pend = defaultdict(float)
        s.last = dt.datetime.now()
        s.lastflush = s.lastread = time.time()
        s.dbtoday = db_get(s.last.date().isoformat())
        r.protocol("WM_DELETE_WINDOW", s.quit)
        s.tick()

    def toggle(s):
        if s.running:
            s.flush()
            s.running = False
            s.bstart.config(text="Start")
        else:
            s.running, s.last = True, dt.datetime.now()
            s.bstart.config(text="Pause")

    def stop(s):
        s.flush()
        s.running, s.session = False, 0.0
        s.phase, s.remain = "study", STUDY_MIN * 60
        s.bstart.config(text="Start")
        s.setmode()

    def toggle_pomo(s):
        s.pomo = not s.pomo
        s.phase, s.remain = "study", STUDY_MIN * 60
        s.bpomo.config(text="Pomodoro: " + ("On" if s.pomo else "Off"))
        s.setmode()

    def setmode(s):
        brk = s.pomo and s.phase == "break"
        s.model.config(text="Break" if brk else ("Pomodoro" if s.pomo else "Study"), fg=AMB if brk else PUR)

    def quit(s):
        s.flush()
        s.r.destroy()

    def switch(s):
        s.phase = "break" if s.phase == "study" else "study"
        s.remain = (BREAK_MIN if s.phase == "break" else STUDY_MIN) * 60
        s.setmode()
        try:
            winsound.Beep(880, 400) if winsound else s.r.bell()
        except Exception:
            s.r.bell()

    def flush(s):
        s.lastflush = time.time()
        for k, v in list(s.pend.items()):
            whole = int(v)
            if whole > 0:
                try:
                    db_add(k, whole)
                    s.pend[k] = v - whole
                except Exception:
                    pass  # database busy, try again next minute
        s.read_today()

    def read_today(s):
        s.lastread = time.time()
        try:
            s.dbtoday = db_get(dt.date.today().isoformat())
        except Exception:
            pass

    def tick(s):
        now = dt.datetime.now()
        if s.running:
            d = (now - s.last).total_seconds()
            if not (s.pomo and s.phase == "break"):
                if now.date() != s.last.date():  # crossed midnight: split the time between the two days
                    mid = dt.datetime.combine(now.date(), dt.time.min)
                    s.pend[s.last.date().isoformat()] += (mid - s.last).total_seconds()
                    s.pend[now.date().isoformat()] += (now - mid).total_seconds()
                else:
                    s.pend[now.date().isoformat()] += d
                s.session += d
            if s.pomo:
                s.remain -= d
                if s.remain <= 0:
                    s.switch()
        s.last = now
        if now.date().isoformat() != getattr(s, "_day", now.date().isoformat()):
            s.read_today()
        s._day = now.date().isoformat()
        secs = max(int(s.remain if s.pomo else s.session), 0)
        for c, v in zip(s.cards, (secs // 3600, secs % 3600 // 60, secs % 60)):
            c.set(f"{v:02d}")
        t = int(s.dbtoday + s.pend.get(s._day, 0))
        s.todayl.config(text=f"Today  {t // 3600}h {t % 3600 // 60:02d}m")
        if time.time() - s.lastflush >= 60:
            s.flush()
        elif time.time() - s.lastread >= 10:
            s.read_today()
        s.r.after(250, s.tick)


if __name__ == "__main__":
    Widget().r.mainloop()
