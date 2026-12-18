"""Programme PMO Lite (Tool C). Run: uvicorn app:app --reload"""
import csv
import json
from datetime import date, datetime, timedelta
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import ai
from data import AS_OF, DAYS, add_working_days, build, write_issue_log

app = FastAPI(title="Programme PMO Lite")
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")  # the one CSS file
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
NOTES_FILE = Path(__file__).parent / "logs" / "notes.json"

# Demo users (synthetic). There are no passwords: this is a demo of role-based access only.
USERS = {
    "pm": dict(name="Priya, Programme manager", role="pm"),
    "coord_p1": dict(name="Omar, L&D coordinator (P1)", role="coordinator", programme="P1"),
    "coord_p2": dict(name="Layla, L&D coordinator (P2)", role="coordinator", programme="P2"),
    "sponsor_p2": dict(name="Sponsor, Energy Co One (P2)", role="sponsor", programme="P2"),
    "sponsor_p3": dict(name="Sponsor, Defence Systems Co (P3)", role="sponsor", programme="P3"),
    "faculty_f01": dict(name="Faculty Noor (F01)", role="faculty", faculty="F01"),
    "faculty_f04": dict(name="Faculty Saad (F04)", role="faculty", faculty="F04"),
}

# Which roles may open which page. "own" roles also need to match their own programme.
PAGES = {
    "portfolio": ["pm"], "actions": ["pm"], "data": ["pm"], "ailog": ["pm"],
    "programme": ["pm", "coordinator"], "sessions": ["pm", "coordinator"],
    "raid": ["pm", "coordinator"], "workdays": ["pm", "coordinator"],
    "sponsor": ["pm", "sponsor"], "capacity": ["pm", "faculty"],
}
HOME = {"pm": "/portfolio", "coordinator": "/programme/{programme}",
        "sponsor": "/sponsor/{programme}", "faculty": "/capacity"}


def current_user(request):
    uid = request.cookies.get("user")
    return dict(USERS[uid], id=uid) if uid in USERS else None


def guard(request, page, pid=None):
    """Returns (user, None) if allowed, otherwise (None, response to send back)."""
    user = current_user(request)
    if user is None:
        return None, RedirectResponse("/login")
    allowed = user["role"] in PAGES[page]
    if allowed and pid and user["role"] in ("coordinator", "sponsor") and user["programme"] != pid:
        allowed = False  # coordinators and sponsors only see their own programme
    if not allowed:
        return None, show(request, "forbidden.html", user, status_code=403)
    return user, None


def show(request, template, user, status_code=200, **context):
    context.update(user=user, as_of=AS_OF)
    return templates.TemplateResponse(request, template, context, status_code=status_code)


def load_notes():
    return json.loads(NOTES_FILE.read_text(encoding="utf-8")) if NOTES_FILE.exists() else {}


def save_notes(notes):
    NOTES_FILE.write_text(json.dumps(notes, indent=2), encoding="utf-8")


def facts_for(d, pid):
    """The computed facts the status note is built from."""
    p = d["programmes"][pid]
    raid = [x for x in d["raid"] if x["programme_id"] == pid]
    return dict(name=f"{pid} {p['sector']} ({p['city']})", rag=p["rag"], as_of=str(AS_OF), reasons=p["rag_reasons"],
                open_raid=sum(x["open"] for x in raid), overdue=sum(x["overdue"] for x in raid),
                session_flags=sum(1 for s in d["sessions"] if s["programme_id"] == pid and s["flags"]),
                sponsor_actions=[f"{x['item_id']} {x['description']}" for x in raid if x["sponsor_action"] and x["open"]])


def weekly_actions(d):
    """One list across all programmes: what needs action this week."""
    items = []
    week_end = AS_OF + timedelta(days=7)
    for x in d["raid"]:
        if x["overdue"]:
            items.append((1 if x["priority"] == "High" else 2, x["programme_id"],
                          f"{x['item_id']}: {x['description']} (overdue {x['days_over']} days)", "RAID overdue"))
        elif x["open"] and x["due"] <= week_end:
            items.append((3, x["programme_id"], f"{x['item_id']}: {x['description']} (due {x['due']})", "RAID due this week"))
        if x["open"] and not x["owner"]:
            items.append((1, x["programme_id"], f"{x['item_id']}: {x['description']} has no owner", "No owner"))
    for m in d["milestones"]:
        if not m["actual"] and m["slip"] >= 1:
            items.append((1 if m["slip"] > 5 else 2, m["programme_id"],
                          f"{m['milestone_id']} {m['milestone']}: forecast {m['slip']} working days late", "Milestone slip"))
    for s in d["sessions"]:
        if s["flags"] and s["date"] and s["date"] >= AS_OF and not s["blocked"]:
            items.append((2, s["programme_id"], f"{s['session_id']} on {s['date']}: " + "; ".join(s["flags"]), "Session check"))
    for c in d["capacity"]:
        if c["over"]:
            items.append((2, "", f"{c['faculty_id']} is overloaded in {c['week']}: {c['total']:g}h against {c['capacity']:g}h",
                          "1:1 overload"))
    return sorted(items)


# ---------- pages ----------

write_issue_log(build()["issues"])  # saves the bad-rows log when the app starts


@app.get("/")
def home(request: Request):
    user = current_user(request)
    if user is None:
        return RedirectResponse("/login")
    return RedirectResponse(HOME[user["role"]].format(**user))


@app.get("/login")
def login(request: Request):
    return show(request, "login.html", None, users=USERS)


@app.get("/login/{uid}")
def do_login(uid: str):
    response = RedirectResponse("/", status_code=303)
    if uid in USERS:
        response.set_cookie("user", uid)
    return response


@app.get("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("user")
    return response


@app.get("/portfolio")
def portfolio(request: Request):
    user, denied = guard(request, "portfolio")
    return denied or show(request, "portfolio.html", user, d=build())


@app.get("/programme/{pid}")
def programme(request: Request, pid: str):
    user, denied = guard(request, "programme", pid)
    if denied:
        return denied
    d = build()
    if pid not in d["programmes"]:
        return show(request, "forbidden.html", user, status_code=404)
    # attendance trend: actual vs expected for sessions already held
    trend = [(s["session_id"], s["date"], s["actual"], s["expected"], round(100 * s["actual"] / s["expected"]))
             for s in d["sessions"] if s["programme_id"] == pid and s["actual"] is not None and s["expected"]]
    return show(request, "programme.html", user, d=d, p=d["programmes"][pid], pid=pid, note=load_notes().get(pid), trend=trend,
                milestones=[m for m in d["milestones"] if m["programme_id"] == pid],
                sessions=[s for s in d["sessions"] if s["programme_id"] == pid],
                raid=[x for x in d["raid"] if x["programme_id"] == pid])


@app.post("/programme/{pid}/note")
def make_note(request: Request, pid: str):
    user, denied = guard(request, "portfolio")  # only the programme manager
    if denied:
        return denied
    d = build()
    text, source = ai.make_note(facts_for(d, pid), d["programmes"][pid], user["id"])
    notes = load_notes()
    notes[pid] = dict(text=text, source=source, status="Draft", made_by=user["name"],
                      made_at=datetime.now().strftime("%Y-%m-%d %H:%M"), approved_by="", approved_at="")
    save_notes(notes)
    return RedirectResponse(f"/programme/{pid}", status_code=303)


@app.post("/programme/{pid}/approve")
def approve_note(request: Request, pid: str):
    user, denied = guard(request, "portfolio")
    if denied:
        return denied
    notes = load_notes()
    if pid in notes:
        notes[pid].update(status="Approved", approved_by=user["name"], approved_at=datetime.now().strftime("%Y-%m-%d %H:%M"))
        save_notes(notes)
    return RedirectResponse(f"/programme/{pid}", status_code=303)


@app.get("/sessions")
def sessions(request: Request):
    user, denied = guard(request, "sessions")
    if denied:
        return denied
    d = build()
    rows = d["sessions"]
    if user["role"] == "coordinator":
        rows = [s for s in rows if s["programme_id"] == user["programme"]]
    return show(request, "sessions.html", user, rows=rows, exceptions=d["exceptions"])


@app.get("/capacity")
def capacity(request: Request):
    user, denied = guard(request, "capacity")
    if denied:
        return denied
    d = build()
    rows, sessions_ = d["capacity"], d["sessions"]
    if user["role"] == "faculty":  # faculty only see their own sessions and load
        rows = [c for c in rows if c["faculty_id"] == user["faculty"]]
        sessions_ = [s for s in sessions_ if s["faculty_id"] == user["faculty"]]
    return show(request, "capacity.html", user, rows=rows, sessions=sessions_)


@app.get("/raid")
def raid(request: Request):
    user, denied = guard(request, "raid")
    if denied:
        return denied
    rows = build()["raid"]
    if user["role"] == "coordinator":
        rows = [x for x in rows if x["programme_id"] == user["programme"]]
    return show(request, "raid.html", user, rows=rows)


@app.get("/actions")
def actions(request: Request):
    user, denied = guard(request, "actions")
    return denied or show(request, "actions.html", user, items=weekly_actions(build()))


@app.get("/data-checks")
def data_checks(request: Request):
    user, denied = guard(request, "data")
    return denied or show(request, "data_checks.html", user, issues=build()["issues"])


@app.get("/sponsor/{pid}")
def sponsor(request: Request, pid: str):
    user, denied = guard(request, "sponsor", pid)
    if denied:
        return denied
    d = build()
    note = load_notes().get(pid)
    if note and user["role"] == "sponsor" and note["status"] != "Approved":
        note = None  # sponsors only see approved notes
    return show(request, "sponsor.html", user, p=d["programmes"][pid], pid=pid, note=note,
                milestones=[m for m in d["milestones"] if m["programme_id"] == pid and not m["actual"]][:3],
                sponsor_actions=[x for x in d["raid"] if x["programme_id"] == pid and x["sponsor_action"]])


@app.get("/workdays")
def workdays(request: Request, country: str = "UAE", start: str = "", days: int = 5):
    user, denied = guard(request, "workdays")
    if denied:
        return denied
    d = build()
    prog = next(p for p in d["programmes"].values() if p["country"] == country)
    result = None
    if start:
        first = date.fromisoformat(start)
        end = add_working_days(first, days, prog["weekend_set"], prog["holidays"])
        result = f"{days} working days after {start} is {end} ({DAYS[end.weekday()]})."
    return show(request, "workdays.html", user, country=country, start=start or str(AS_OF), days=days, result=result)


@app.get("/ai-log")
def ai_log(request: Request):
    user, denied = guard(request, "ailog")
    if denied:
        return denied
    # 1) runtime log: every AI use or skip, newest first
    calls = []
    if ai.LOG_FILE.exists():
        with open(ai.LOG_FILE, encoding="utf-8", newline="") as f:
            calls = list(csv.DictReader(f))[::-1]
    # 2) build log: the table in AI_LOG.md (what was delegated to AI while building the tool)
    build_rows = []
    for line in (Path(__file__).parent / "AI_LOG.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 4 and cells[0].isdigit():
            build_rows.append(cells)
    return show(request, "ai_log.html", user, calls=calls, build_rows=build_rows, ai_on=ai.AI_ENABLED)
