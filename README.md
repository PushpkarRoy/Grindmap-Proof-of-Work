Grindmap: Proof of Work

A personal study and to-do tracker that runs fully offline on your own computer. Every task you finish and every hour you study becomes a square on a GitHub-style heatmap: the more you do, the darker it gets.

Built with Python's standard library, SQLite and plain HTML/JavaScript. No internet, no accounts, no extra packages.

Features

Dashboard (in your browser)

Two heatmaps for the last 12 months: green for tasks completed, purple for study time
Today summary: total, completed, in progress and pending tasks, plus time studied
Weekly and monthly report with separate charts for tasks and study hours
Streaks: current and best streak for tasks and for study
Calendar: click any date to plan it or review it
Task status: Not Done, On Progress, In Review, Delayed, Rescheduled, Done
Task priority: High, Medium, Low
A description and a message box for every task, and notes for every day
Reschedule a task to a new date with a reason, or tick Continue next day
Dark, distraction-free design with a live clock

Flip clock widget (small window)

Always-on-top flip clock that sits in a corner of the screen while you work
Start, Pause and Stop buttons right on the clock
Saves study time to the database every minute
Splits a session across two days if you study past midnight
Optional Pomodoro mode (50 minutes study, 10 minutes break; breaks are not counted)
How the colours work
Green: share of planned tasks finished that day. Done counts as 1 and In Review counts as half.
Purple: study time that day. Levels are under 1h, 1-2h, 2-4h and 4h or more.
Requirements
Python 3.8 or newer (tkinter is included with the standard Windows installer)
Run it
bash
git clone https://github.com/PushpkarRoy/Grindmap-Proof-of-Work.git
cd Grindmap-Proof-of-Work

Start the dashboard (it opens in your browser at http://localhost:8765):

bash
python app.py

Start the flip clock in a second terminal:

bash
python widget.py

Press Ctrl + C in a terminal to stop a program. Refresh the browser with F5 to see new study time from the clock.

Project files
File	What it does
app.py	Local server and database logic
index.html	The dashboard
widget.py	The flip clock widget
tracker.db	Your data. Created automatically on first run and not uploaded to GitHub
Database

All data is stored in one SQLite file, tracker.db.

tasks: id, date, title, descr, status, note, resched_to, carry, parent, priority

days: date, note

study: date, seconds

Dates are stored as YYYY-MM-DD text. Because it is plain SQLite, you can analyse your own habits with pandas:

python
import sqlite3, pandas as pd
con = sqlite3.connect("tracker.db")
tasks = pd.read_sql("SELECT * FROM tasks", con)
study = pd.read_sql("SELECT * FROM study", con)
Privacy

Everything stays on your computer. The app only listens on 127.0.0.1, makes no network calls, and .gitignore keeps your database out of the repository.

Roadmap
Reminders
Keyboard shortcut to start and pause the clock from any window
Subjects for study sessions
Weekly review of the most delayed tasks and the most common reasons
CSV export
One-click start file
Author

Made by PushpkarRoy.