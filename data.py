"""Reads the CSV files and runs every check.
Nothing here changes the CSV files. Bad rows are listed in `issues`, never hidden."""
import csv
import os
import re
from datetime import date, datetime, timedelta
from pathlib import Path

AS_OF = date(2027, 2, 15)  # the "as of" date used for every calculation
DATA_DIR = Path(os.environ.get("DATA_DIR", Path(__file__).parent.parent / "toolC_pmo"))
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# ---------- small helpers ----------

def read_csv(name):
    with open(DATA_DIR / name, newline="", encoding="utf-8-sig") as f:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def parse_date(text):
    """Returns (date, note). note is set when we had to correct the format."""
    try:
        return datetime.strptime(text, "%Y-%m-%d").date(), ""
    except ValueError:
        pass
    try:  # DD/MM/YYYY is corrected, with a note
        return datetime.strptime(text, "%d/%m/%Y").date(), "date was written as DD/MM/YYYY, read as day/month"
    except ValueError:
        return None, "date not understood"


def to_minutes(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def weekend_of(text):
    """'Friday-Saturday' -> {4, 5} (Monday is 0)."""
    return {DAYS.index(d) for d in text.split("-")}


def is_workday(d, weekend, holidays):
    return d.weekday() not in weekend and d not in holidays


def working_days_between(start, end, weekend, holidays=()):
    """Working days after `start` up to and including `end`. Negative if end is earlier."""
    if end < start:
        return -working_days_between(end, start, weekend, holidays)
    count, d = 0, start
    while d < end:
        d += timedelta(days=1)
        if is_workday(d, weekend, holidays):
            count += 1
    return count


def add_working_days(start, n, weekend, holidays=()):
    d = start
    while n > 0:
        d += timedelta(days=1)
        if is_workday(d, weekend, holidays):
            n -= 1
    return d


def check_sequence(file, rows, col, issues):
    """Finds repeated and missing ID numbers, e.g. A005 and X005 both use 5."""
    seen = {}
    for r in rows:
        m = re.search(r"(\d+)$", r[col])
        if m:
            seen.setdefault(int(m.group(1)), []).append(r[col])
    for num, ids in seen.items():
        if len(ids) > 1:
            issues.append(dict(file=file, row=" and ".join(ids), severity="Flag",
                               problem=f"ID number {num} is used more than once",
                               handling="Flagged. Rows kept because the full ID is still unique."))
    for num in range(1, max(seen) + 1):
        if num not in seen:
            issues.append(dict(file=file, row=f"number {num}", severity="Flag",
                               problem=f"ID number {num} is missing from the sequence",
                               handling="Flagged. A row may be missing from the file."))


# ---------- the main build ----------

def build():
    issues = []

    def issue(file, row, problem, handling, severity="Flag"):
        issues.append(dict(file=file, row=row, problem=problem, handling=handling, severity=severity))

    # --- programmes and calendar rules ---
    programmes = {}
    for r in read_csv("programmes.csv"):
        r["weekend_set"] = weekend_of(r["weekend"])
        r["ai_on"] = r["ai_allowed"] == "Y"
        r["start"], _ = parse_date(r["start_date"])
        r["end"], _ = parse_date(r["end_date"])
        programmes[r["programme_id"]] = r

    exceptions = []
    for r in read_csv("calendar_exceptions.csv"):
        r["from"], _ = parse_date(r["date_from"])
        r["to"], _ = parse_date(r["date_to"])
        r["countries"] = r["country"].split(";")
        exceptions.append(r)

    def holidays_for(country):  # days with "No sessions" count as non-working days
        days = set()
        for e in exceptions:
            if country in e["countries"] and e["rule"] == "No sessions":
                d = e["from"]
                while d <= e["to"]:
                    days.add(d)
                    d += timedelta(days=1)
        return days

    for p in programmes.values():
        p["holidays"] = holidays_for(p["country"])

    faculty = {r["faculty_id"]: r for r in read_csv("faculty.csv")}
    for f in faculty.values():
        f["clearance"], _ = parse_date(f["ksa_security_clearance_until"])
        f["capacity"] = float(f["weekly_1to1_capacity_hours"])

    # --- sessions ---
    session_rows = read_csv("sessions.csv")
    check_sequence("sessions.csv", session_rows, "session_id", issues)
    sessions = []
    for r in session_rows:
        sid = r["session_id"]
        s = dict(r, flags=[], blocked=False, corrected="", date_raw=r["date"])
        s["date"], note = parse_date(r["date"])
        if s["date"] is None:
            s["blocked"] = True
            issue("sessions.csv", sid, f"date '{r['date']}' not understood", "Blocked: not used anywhere", "Block")
        elif note:
            s["corrected"] = note
            issue("sessions.csv", sid, f"date '{r['date']}': {note}",
                  f"Corrected to {s['date']} with a note. The original text is kept.", "Correct")
        prog = programmes.get(r["programme_id"])
        if prog is None:
            s["blocked"] = True
            issue("sessions.csv", sid, f"programme {r['programme_id']} is not in programmes.csv (city is '{r['city']}')",
                  "Blocked: left out of the calendar and all checks", "Block")
        s["expected"] = int(r["expected_attendance"] or 0)
        s["actual"] = int(r["actual_attendance"]) if r["actual_attendance"] else None
        s["prog"] = prog
        sessions.append(s)

    def flag(s, text):
        s["flags"].append(text)
        issue("sessions.csv", s["session_id"], text, "Flagged on the session calendar")

    for s in sessions:
        if s["blocked"]:
            continue
        p, d = s["prog"], s["date"]
        fac = faculty.get(s["faculty_id"])
        # weekend by country
        if d.weekday() in p["weekend_set"]:
            flag(s, f"{DAYS[d.weekday()]} is a weekend in {p['country']}")
        # calendar exceptions (Ramadan, Eid, national days)
        for e in exceptions:
            if p["country"] in e["countries"] and e["from"] <= d <= e["to"]:
                if e["rule"] == "No sessions":
                    flag(s, f"{e['name']}: no sessions allowed")
                elif "end by" in e["rule"]:
                    limit = re.search(r"\d\d:\d\d", e["rule"]).group(0)
                    if to_minutes(s["end_time"]) > to_minutes(limit):
                        flag(s, f"{e['name']}: must end by {limit}, this ends {s['end_time']}")
        # join with faculty.csv
        if fac is None:
            flag(s, f"faculty {s['faculty_id']} is not in faculty.csv")
        elif p["country"] == "KSA" and fac["clearance"] < d:
            flag(s, f"{fac['name']}'s Saudi clearance ends {fac['clearance']}, session is {d}")
        # attendance
        if s["actual"] is not None and s["actual"] > s["expected"]:
            flag(s, f"attendance {s['actual']} is above expected {s['expected']}")
        if s["actual"] is None and d < AS_OF:
            flag(s, "session is in the past but has no attendance")
        # other join checks
        if s["city"] != p["city"]:
            flag(s, f"city {s['city']} differs from programme city {p['city']}")
        if not (p["start"] <= d <= p["end"]):
            flag(s, "date is outside the programme dates")
        if to_minutes(s["end_time"]) <= to_minutes(s["start_time"]):
            flag(s, "end time is not after start time")
        # quarter-end watch for BFSI (last 14 days of March)
        if p["sector"] == "BFSI" and date(d.year, 3, 17) <= d <= date(d.year, 3, 31):
            flag(s, "within 2 weeks of quarter-end: managers may be pulled out (watch attendance)")

    # faculty booked in two places on the same day
    by_day = {}
    for s in sessions:
        if not s["blocked"] and s["faculty_id"] in faculty:
            by_day.setdefault((s["faculty_id"], s["date"]), []).append(s)
    for (fid, d), group in by_day.items():
        for a in group:
            for b in group:
                if a is not b and (a["city"] != b["city"] or
                                   (to_minutes(a["start_time"]) < to_minutes(b["end_time"]) and
                                    to_minutes(b["start_time"]) < to_minutes(a["end_time"]))):
                    flag(a, f"{fid} is also booked on {d} in {b['city']} ({b['session_id']})")
    sessions.sort(key=lambda s: (s["date"] or date.max, s["session_id"]))

    # --- milestones ---
    ms_rows = read_csv("milestones.csv")
    check_sequence("milestones.csv", ms_rows, "milestone_id", issues)
    milestones = []
    for r in ms_rows:
        m = dict(r, flags=[])
        p = programmes.get(r["programme_id"])
        if p is None:
            issue("milestones.csv", r["milestone_id"], f"programme {r['programme_id']} not found", "Blocked", "Block")
            continue
        m["plan"], _ = parse_date(r["plan_date"])
        m["forecast"], _ = parse_date(r["forecast_date"])
        m["actual"], _ = parse_date(r["actual_date"]) if r["actual_date"] else (None, "")
        latest = m["actual"] or m["forecast"]
        m["slip"] = working_days_between(m["plan"], latest, p["weekend_set"], p["holidays"])
        for label in ("plan", "forecast", "actual"):
            d = m[label]
            if d and d.weekday() in p["weekend_set"]:
                m["flags"].append(f"{label} date {d} is a {DAYS[d.weekday()]}, a weekend in {p['country']}")
        if not m["actual"] and m["forecast"] < AS_OF:
            m["flags"].append("forecast date has passed and the milestone is not done")
        for text in m["flags"]:
            issue("milestones.csv", m["milestone_id"], text, "Flagged on the milestone table")
        m["state"] = "Done" if m["actual"] else ("Slipping" if m["slip"] > 0 else "On plan")
        milestones.append(m)

    # --- RAID ---
    raid_rows = read_csv("raid_log.csv")
    check_sequence("raid_log.csv", raid_rows, "item_id", issues)
    raid = []
    for r in raid_rows:
        x = dict(r, flags=[])
        x["due"], _ = parse_date(r["due_date"])
        x["open"] = r["status"] != "Closed"
        x["overdue"] = x["open"] and x["due"] < AS_OF
        x["days_over"] = (AS_OF - x["due"]).days if x["overdue"] else 0
        if x["overdue"]:
            x["flags"].append(f"overdue by {x['days_over']} days")
        if x["open"] and not r["owner"]:
            x["flags"].append("no owner")
        if not r["priority"] and r["type"] != "Decision":
            x["flags"].append("no priority")
        for text in x["flags"]:
            issue("raid_log.csv", r["item_id"], text, "Flagged on the RAID log and the weekly action list")
        if not r["priority"] and r["type"] == "Decision":
            issue("raid_log.csv", r["item_id"], "decision has no priority",
                  "Accepted: decisions do not need a priority", "Note")
        x["sponsor_action"] = r["owner_side"] == "Sponsor"
        raid.append(x)

    # --- 1:1 capacity (joins requests with faculty) ---
    load = {}
    for r in read_csv("one_to_one_requests.csv"):
        fid, week = r["faculty_id"], r["iso_week"]
        if fid not in faculty:
            issue("one_to_one_requests.csv", r["request_id"], f"faculty {fid} not in faculty.csv", "Blocked", "Block")
            continue
        if r["programme_id"] not in programmes:
            issue("one_to_one_requests.csv", r["request_id"], f"programme {r['programme_id']} not found", "Blocked", "Block")
            continue
        row = load.setdefault((fid, week), dict(faculty_id=fid, week=week, requested=0.0, booked=0.0,
                                                 capacity=faculty[fid]["capacity"], requests=[]))
        row["requested"] += float(r["hours_requested"])
        row["booked"] += float(r["hours_booked"])
        row["requests"].append(r["request_id"])
    capacity = sorted(load.values(), key=lambda c: (c["faculty_id"], c["week"]))
    for c in capacity:
        c["total"] = c["requested"] + c["booked"]
        c["over"] = c["total"] > c["capacity"]
        if c["over"]:
            issue("one_to_one_requests.csv", ", ".join(c["requests"]),
                  f"{c['faculty_id']} {c['week']}: requested {c['requested']:g} + booked {c['booked']:g} = "
                  f"{c['total']:g}h, capacity {c['capacity']:g}h", "Flagged as overload on the capacity page")

    for p in programmes.values():
        p["rag"], p["rag_reasons"] = rag_for(p, milestones, raid)

    return dict(programmes=programmes, faculty=faculty, sessions=sessions, milestones=milestones,
                raid=raid, capacity=capacity, exceptions=exceptions, issues=issues)


def rag_for(p, milestones, raid):
    """Red / Amber / Green with the reasons. These rules are also printed on the portfolio page."""
    red, amber = [], []
    for m in milestones:
        if m["programme_id"] == p["programme_id"] and not m["actual"]:
            if m["slip"] > 5:
                red.append(f"{m['milestone_id']} {m['milestone']} is forecast {m['slip']} working days late")
            elif m["slip"] >= 1:
                amber.append(f"{m['milestone_id']} {m['milestone']} is forecast {m['slip']} working days late")
    for x in raid:
        if x["programme_id"] == p["programme_id"] and x["overdue"]:
            text = f"{x['item_id']} ({x['priority']}) is overdue by {x['days_over']} days"
            if x["priority"] == "High":
                red.append(text)
            elif x["priority"] == "Medium":
                amber.append(text)
    if red:
        return "Red", red + amber
    if amber:
        return "Amber", amber
    return "Green", []


def write_issue_log(issues):
    """Saves the bad-rows list to a file so it is logged, not only shown on screen."""
    path = Path(__file__).parent / "logs" / "data_issues_log.md"
    lines = ["# Data issues log", "", f"Made by the tool from the CSV files. As of {AS_OF}.", "",
             "| File | Row | Problem | What the tool does |", "|---|---|---|---|"]
    for i in issues:
        lines.append(f"| {i['file']} | {i['row']} | {i['problem']} | {i['severity']}: {i['handling']} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
