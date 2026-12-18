# Tool C: Programme PMO Lite (MVP)

A small programme office tool: RAG status, milestones, session checks, 1:1 capacity, RAID log and a data-checks page.
Synthetic data only. "As of" date is fixed at **15 Feb 2027** (`AS_OF` in `data.py`).

## Run it (3 commands, Windows PowerShell, from this folder)
```
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python -m uvicorn app:app
```
Open http://127.0.0.1:8000 and pick a demo user. Run `python test_checks.py` to check the planted errors are found.

## Files
- `app.py` pages and roles (FastAPI)
- `data.py` reads `../toolC_pmo/*.csv` and runs all checks (CSV files are never changed)
- `ai.py` the ONLY place AI is used, plus the AI call log
- `templates/` HTML pages, `logs/` generated logs (data issues, AI calls, saved notes)
- `AI_LOG.md` how AI was used to build this

## Brief requirement -> where
| Requirement | Where |
|---|---|
| Portfolio, RAG + rules on screen | `/portfolio` |
| Milestones plan / forecast / actual | programme page |
| Session calendar checks (weekend, Ramadan/Eid/national days, faculty in two cities, attendance, clearance) | `/sessions`, `data.py` |
| 1:1 capacity by ISO week (requested + booked vs capacity) | `/capacity` |
| RAID flags (overdue, no owner), sponsor actions list | `/raid` |
| As-of date used everywhere | `AS_OF` in `data.py` |
| Bad rows listed, not hidden | `/data-checks`, `logs/data_issues_log.md` |
| Should-have: AI status note, <=150 words | programme page (Draft, then approved by a named person) |
| Sector pack: attendance trend, quarter-end watch, clearance vs session date | programme page, `/sessions` |
| Should-have: working-day calculator, sponsor one-page | `/workdays`, `/sponsor/P2` (Print button) |
| Works with AI off; one AI place; AI log | default is off; `ai.py`; `logs/ai_calls_log.csv`; `AI_LOG.md` |
| Role-based access | demo users in `app.py` (`USERS`, `PAGES`) |

## How each bad row is handled
Block = row not used. Correct = fixed with a note shown. Flag = used but marked. Note = accepted.
Full list: `/data-checks` or `logs/data_issues_log.md`.

## AI
Off by default. To turn on: set `AI_ENABLED=1` and `ANTHROPIC_API_KEY` (and optionally `AI_MODEL`, `AI_API_URL` for a UAE/KSA-hosted model).
The AI call code is **not tested with a real key** (none was used). Defence (P3) never calls AI. Notes are always "Draft" until the programme manager approves.

## Left out, and why
- No real login or passwords: roles are chosen from a list (demo of access rules only).
- Working days skip weekends and "No sessions" days, not other public holidays.
- Ramadan/Eid dates are "expected": change `calendar_exceptions.csv` if the moon sighting differs.
- Attendance-trend chart, email, calendar sync: not built (time box, and brief says no sending).
- 1:1 rule follows the brief literally: requested + booked hours added together. If booked hours are already part of requested, this over-counts.

## TEST-ONLY: AI through Claude Code (no API key)
Set `AI_ENABLED=1` and `AI_MODE=claude_cli` to make `ai.py` call the local `claude -p` command. It uses the developer's
Claude Code subscription, so it **only works on this machine**. It is for testing the Draft/approval flow, not for the submission.
Off by default. Never used for P3 (AI off). Notes made this way show "AI (TEST-ONLY claude_cli)" and are logged.

## Brief checklist (honest status)
| Requirement in the Tool C brief | Status | Where to see it |
|---|---|---|
| Portfolio of 3 programmes with RAG, rules shown | Done | `/portfolio` |
| Milestones plan vs forecast vs actual | Done | programme page |
| Session calendar: country weekend | Done | `/sessions` (SE03, SE24) |
| Calendar exceptions: Ramadan, Eid, national days | Done | `/sessions` (SE16, SE26) |
| Faculty booked in two cities on one day | Done (found SE02/SE12) | `/sessions` |
| Attendance above expected | Done (SE01) | `/sessions` |
| 1:1 capacity by ISO week, overloads flagged | Done (F01, 2027-W07) | `/capacity` |
| RAID: overdue and no-owner flags; sponsor actions list | Done | `/raid` |
| "As of" 15 Feb 2027 used everywhere | Done | `AS_OF` in `data.py` |
| Bad rows listed, not hidden; each handled | Done | `/data-checks`, `logs/data_issues_log.md` |
| Should-have: AI status note <=150 words, Draft + approver + time, AI off for P3 | Done (real call tested only in TEST-ONLY mode; API-key path untested) | programme page |
| Should-have: working-day calculator | Done | `/workdays` |
| Should-have: sponsor one-page | Done (print / save as PDF) | `/sponsor/P2` |
| Sector pack: BFSI quarter-end + attendance trend | Done | programme page, `/sessions` (SE11) |
| Sector pack: energy actions with no owner | Done | `/raid` (I004) |
| Sector pack: energy virtual-session readiness | Partly: only shows the video-room issue (I004), no readiness score | `/raid` |
| Sector pack: defence clearance vs session date, AI off | Done | `/sessions` (SE34), P3 note |
| Works with AI off; one AI place; every AI output Draft + approver | Done | `ai.py`, programme page |
| Role-based access | Done (demo logins, no passwords) | login page |
| README with run steps (3 commands or fewer), built / left out | Done | this file |
| Data issues log | Done | `logs/data_issues_log.md` |
| AI log with 3-5 entries, one real AI error | Done (4 entries, incl. the SE33 / F02 error) | `AI_LOG.md` |
| Partner memo (one page) | Draft written, please read and edit | `PARTNER_MEMO.md` |
| Send to jyoti@whitespaces.com with "Tool C" and your name | **Yours to do** | |
