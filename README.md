<div align="center">

# 🗺️ Grindmap: Proof of Work

### An offline-first study and task tracker with GitHub-style heatmaps, streaks and an always-on-top flip clock

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![Tkinter](https://img.shields.io/badge/Tkinter-Flip_Clock-306998?style=for-the-badge&logo=python&logoColor=white)
![Offline](https://img.shields.io/badge/Offline-First-2ea44f?style=for-the-badge)
![Dependencies](https://img.shields.io/badge/Dependencies-Zero-8957e5?style=for-the-badge)

<!--
  DASHBOARD IMAGE (hero)
  ONE IMAGE FOR THE WHOLE PROJECT
  1. Open the dashboard and keep the flip clock visible in a corner of the screen.
  2. Take one screenshot of everything (full page, or zoom the browser out to fit the whole page).
  3. Save it as:  images/dashboard.png
  4. Keep width="1200". The height adjusts automatically to match your screenshot.
     To resize it, change only the width number.
-->
<img src="images/dashboard.png" alt="Grindmap dashboard with green task heatmap, purple study heatmap, streaks and weekly report" width="1200">

</div>       

---  

## 📑 Table of Contents

- [Project Overview](#-project-overview)
- [The Problem](#-the-problem)
- [Features](#-features)
- [Architecture](#-architecture)
- [How the Scoring Works](#-how-the-scoring-works)
- [Database Schema](#-database-schema)
- [API Reference](#-api-reference)
- [Getting Started](#-getting-started)
- [Daily Workflow](#-daily-workflow)
- [Analyse Your Own Data](#-analyse-your-own-data)
- [Repository Structure](#-repository-structure)
- [Tech Stack](#-tech-stack)
- [Design Decisions](#-design-decisions)
- [Privacy and Data Ownership](#-privacy-and-data-ownership)
- [Known Limitations](#-known-limitations)
- [Roadmap](#-roadmap)
- [Skills Demonstrated](#-skills-demonstrated)
- [Author](#-author)

---

## 🎯 Project Overview

**Grindmap** turns daily effort into a visible record. Every task you finish becomes a green square and every hour you study becomes a purple square, on a 12-month heatmap in the style of a GitHub contribution graph. The darker the square, the more you did.

It has two parts that share one database:

| Part | What it is | Where it runs |
|------|------------|---------------|
| **Dashboard** | Calendar, tasks, heatmaps, charts, streaks | Your browser, served from your own machine |
| **Flip Clock** | A small always-on-top timer that records study time | Its own window, in the corner of your screen |

| | |
|---|---|
| **Domain** | Productivity and personal analytics |
| **Storage** | One local SQLite file |
| **Runtime** | Python standard library only |
| **Network** | None. Works with Wi-Fi switched off |

---

## ❓ The Problem

Most to-do apps answer "what is left to do today?" but not the questions that actually build discipline:

- Am I consistent, or did I only have two good days this week?
- How many hours did I really study, not how many did I plan?
- Which tasks do I keep delaying, and why?
- Is my streak alive?

Grindmap is built around those questions. Because the data lives in plain SQLite, it can also be analysed with SQL or pandas like any other dataset.

---

## ✨ Features

### 📊 Dashboard

- **Two 12-month heatmaps**: green for tasks completed, purple for study time
- **Today panel**: total, completed, in progress and pending tasks, studied time, a progress bar and a warning for open high-priority tasks
- **Weekly and monthly report**: two separate charts, one for tasks and one for study hours, with totals and averages
- **Streaks**: current and best streak for tasks and for study, plus active days this month
- **Calendar**: click any date to plan it or review it, including past dates
- **Live clock** in the header

### ✅ Task Management

| Feature | Detail |
|---------|--------|
| **Status** | Not Done, On Progress, In Review, Delayed, Rescheduled, Done |
| **Priority** | High, Medium, Low, shown as a coloured dot and sorted High first |
| **Description** | A free-text description for every task |
| **Message box** | Record why a task was done, delayed, rescheduled or cancelled |
| **Reschedule** | Move a task to a new date and keep the reason on the original day |
| **Continue next day** | Copy an unfinished task to tomorrow automatically |
| **Day notes** | A notes area for every date |

### ⏱️ Flip Clock Widget

- Borderless, **always-on-top** window you can drag to any corner
- **Start, Pause and Stop** buttons on the clock itself, so you never open the code or the dashboard
- Shows **today's total study time** next to the timer
- **Autosaves every 60 seconds**, so a crash loses at most one minute
- **Midnight-safe**: a session that crosses 12:00 AM is split between the two days
- Optional **Pomodoro mode**: 50 minutes study, 10 minutes break. Breaks are not counted as study time

---

## 🏗️ Architecture

```mermaid
flowchart LR
    A["Browser Dashboard<br/>index.html"] <-->|"JSON over HTTP<br/>127.0.0.1:8765"| B["Python Server<br/>app.py"]
    B <--> D[("SQLite<br/>tracker.db")]
    C["Flip Clock Widget<br/>widget.py"] -->|"autosave every 60s"| D
```

**How the pieces talk to each other**

1. `app.py` serves the dashboard and exposes a small JSON API on `127.0.0.1` only.
2. `index.html` calls that API to read and write tasks, notes and study time, then draws the heatmaps, charts and streaks in the browser.
3. `widget.py` is a separate process. It writes study time straight into the same SQLite file, so both parts stay in sync without talking to each other directly.
4. Refresh the dashboard to see time that the clock has saved.

---

## 🧮 How the Scoring Works

### 🟩 Task heatmap (green)

The colour depends on the **share of planned tasks you completed**, not on the raw count. Finishing 2 of 10 tasks should not look like finishing 10 of 10.

| Status | Counts toward score |
|--------|---------------------|
| Done | 1 |
| In Review | 0.5 |
| On Progress, Not Done, Delayed | 0 |
| Rescheduled | Removed from the planned count (the task moves to its new date) |

| Completion ratio | Level |
|------------------|-------|
| 0% | Empty |
| Under 34% | Level 1 |
| 34% to 66% | Level 2 |
| 67% to 99% | Level 3 |
| 100% | Level 4 (darkest) |

### 🟪 Study heatmap (purple)

| Study time that day | Level |
|---------------------|-------|
| None | Empty |
| Under 1 hour | Level 1 |
| 1 to 2 hours | Level 2 |
| 2 to 4 hours | Level 3 |
| 4 hours or more | Level 4 (darkest) |

### 🔥 Streaks

- A day counts for the **task streak** if at least one task is marked Done.
- A day counts for the **study streak** if at least one minute was studied.
- Today never breaks a streak before midnight. A streak breaks only after a full day is missed.

---

## 🗄️ Database Schema

All data lives in one SQLite file, `tracker.db`, created automatically on first run.

### `tasks`

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER, PK | Unique task id |
| `date` | TEXT | Day the task belongs to (`YYYY-MM-DD`) |
| `title` | TEXT | Task name |
| `descr` | TEXT | Description |
| `status` | TEXT | Not Done, On Progress, In Review, Delayed, Rescheduled or Done |
| `note` | TEXT | Reason or message for the status |
| `resched_to` | TEXT | New date, used when status is Rescheduled |
| `carry` | INTEGER | 1 if "Continue next day" is ticked |
| `parent` | INTEGER | `id` of the original task when this row is a copy |
| `priority` | TEXT | High, Medium or Low (default Medium) |

### `days`

| Column | Type | Description |
|--------|------|-------------|
| `date` | TEXT, PK | The day |
| `note` | TEXT | Notes for that day |

### `study`

| Column | Type | Description |
|--------|------|-------------|
| `date` | TEXT, PK | The day |
| `seconds` | INTEGER | Total study time that day, in seconds |

**Relationships:** the three tables join on `date`. `tasks.parent` points back to `tasks.id` to trace rescheduled and carried-over copies.

---

## 🔌 API Reference

The server only listens on `127.0.0.1`. All bodies are JSON.

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/` | Serves the dashboard |
| GET | `/api/heat` | Per-date totals: planned tasks, score, done count and study seconds |
| GET | `/api/day?date=YYYY-MM-DD` | Tasks, notes and study seconds for one day |
| POST | `/api/task` | Create or update a task. Also creates the copies for Reschedule and Continue next day |
| POST | `/api/task/delete` | Delete a task |
| POST | `/api/day` | Save notes for a day |
| POST | `/api/study` | Add or remove study seconds for a day |

---

## 🚀 Getting Started

### Requirements

- Python **3.8 or newer**. Tkinter is included with the standard Windows installer.
- No packages to install.

### 1. Clone the repository

```bash
git clone https://github.com/PushpkarRoy/Grindmap-Proof-of-Work.git
cd Grindmap-Proof-of-Work
```

### 2. Start the dashboard

```bash
python app.py
```

Your browser opens at `http://localhost:8765`. Leave the terminal running.

### 3. Start the flip clock (second terminal)

```bash
python widget.py
```

A small clock appears in the bottom-right corner of the screen.

### 4. Stop

Press `Ctrl + C` in the terminal to stop the dashboard. Use the ✕ on the clock to close it. The clock saves your time before it closes.

> If `python` is not recognised on Windows, use `py app.py` and `py widget.py`.

---

## 🧭 Daily Workflow

1. **Morning:** open the dashboard, pick today in the calendar and add your tasks with a priority.
2. **While working:** click **Start** on the flip clock. Click **Pause** when you take a break.
3. **During the day:** change task status and write a short message for anything delayed or rescheduled.
4. **Evening:** refresh the dashboard, review the Today panel and check that your streak is alive.
5. **Weekly:** open the Week and Month charts to see where your time and tasks actually went.

---

## 📈 Analyse Your Own Data

Because everything is plain SQLite, you can analyse it like any other dataset.

```python
import sqlite3
import pandas as pd

con = sqlite3.connect("tracker.db")

tasks = pd.read_sql("SELECT * FROM tasks", con, parse_dates=["date"])
study = pd.read_sql("SELECT * FROM study", con, parse_dates=["date"])

# Completion rate by priority
print(tasks.assign(done=tasks.status.eq("Done")).groupby("priority").done.mean())

# Average study hours by weekday
study["hours"] = study.seconds / 3600
print(study.groupby(study.date.dt.day_name()).hours.mean())
```

---

## 📁 Repository Structure

```
Grindmap-Proof-of-Work/
│
├── app.py            # Local server, API and database logic
├── index.html        # Dashboard (HTML, CSS and JavaScript in one file)
├── widget.py         # Flip clock widget (Tkinter)
├── images/           # Dashboard screenshot used in this README
├── .gitignore        # Keeps tracker.db and cache files out of Git
├── README.md
└── tracker.db        # Created on first run. Your data. Not in the repository
```

---

## 🧰 Tech Stack

| Category | Tools |
|----------|-------|
| **Language** | Python, JavaScript, HTML, CSS |
| **Server** | `http.server` (Python standard library) |
| **Database** | SQLite via `sqlite3` |
| **Desktop widget** | Tkinter |
| **Charts and heatmaps** | Hand-built with CSS and JavaScript, no chart library |
| **Version Control** | Git, GitHub |

---

## 🧠 Design Decisions

| Decision | Reason |
|----------|--------|
| **Python standard library only** | No installation friction and nothing to break. It runs wherever Python runs. |
| **Two processes, one SQLite file** | A browser tab cannot stay on top of other windows, so the timer is a separate desktop widget. The shared database keeps both in sync with no extra messaging layer. |
| **Upserts for writes** | `INSERT ... ON CONFLICT DO UPDATE` keeps study totals correct even when the dashboard and the clock write to the same day. |
| **Score by ratio, not count** | A day with 2 of 2 tasks done should look better than a day with 2 of 10. |
| **Time is attributed by date** | A session that crosses midnight is split, so each day shows the time actually studied on that day. |
| **Derived values are not stored** | Streaks, heatmap levels and charts are calculated from `tasks` and `study`, so there is one source of truth. |
| **Reschedule keeps history** | The original task stays on its old date with the reason, and a copy appears on the new date. Nothing is silently lost. |
| **Local only** | The server binds to `127.0.0.1`, so nobody else on the network can reach it. |

---

## 🔒 Privacy and Data Ownership

- All data stays on your computer in `tracker.db`.
- The app makes **no network requests** and uses no accounts, analytics or cloud storage.
- `tracker.db` is excluded from GitHub through `.gitignore`. Anyone who clones the project starts with an empty database.
- To back up your data, copy the `tracker.db` file.

---

## ⚠️ Known Limitations

- Built for **one user on one computer**. There is no login, by design.
- Developed and tested on **Windows**. The widget uses Tkinter and should work on macOS and Linux, but that has not been tested.
- The dashboard does not refresh by itself. Press `F5` to see time the clock has just saved.
- Study time is stored as a **daily total**. Individual sessions and subjects are not recorded yet.
- Run **one** clock window at a time. Two clocks would count the same time twice.
- Closing the clock window without its ✕ button can lose up to the last minute of study time.

---

## 🛣️ Roadmap

- [ ] Reminders for tasks and dates
- [ ] Global keyboard shortcut to start and pause the clock
- [ ] One-click start file that launches the dashboard and the clock together
- [ ] Study subjects and a per-subject breakdown
- [ ] Session history table for detailed time analysis
- [ ] Weekly review of the most delayed tasks and the most common reasons
- [ ] CSV export and backup button
- [ ] Daily study goal with a progress ring

---

## 🏆 Skills Demonstrated

- **Full-stack design** with a Python backend, a JSON API and a JavaScript front end
- **Relational data modelling** with SQLite, including self-referencing rows and upserts
- **Desktop GUI development** with Tkinter, including a custom flip animation
- **Inter-process data sharing** through a single database file
- **Time and date logic**, including midnight splitting and daily attribution
- **Data visualisation** built from scratch: heatmaps, bar charts and streak logic
- **Product thinking:** defining scoring rules, intensity levels and streak rules
- **Privacy-first design** and **clear documentation**

---

## 👨‍💻 Author

**Pushpkar Roy**

[![GitHub](https://img.shields.io/badge/GitHub-PushpkarRoy-181717?style=flat&logo=github)](https://github.com/PushpkarRoy)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=flat&logo=linkedin)](https://www.linkedin.com/in/pushpkar-roy/)

---

<div align="center">

⭐ If this project helps you build consistency, please give it a star!

</div>
