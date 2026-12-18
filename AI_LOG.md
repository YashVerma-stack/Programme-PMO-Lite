# AI log

**Tool used:** Claude Code (Claude Sonnet 5.5) to write the code, templates and these notes. The tool itself uses no AI unless `AI_ENABLED=1` (see `ai.py`; runtime calls are logged in `logs/ai_calls_log.csv`).
Please read, check and edit this log in your own words before you submit.

| # | What was delegated | What was checked | Result |
|---|---|---|---|
| 1 | Write the FastAPI app, checks and pages from the brief | Ran the app, opened every page as every role, got 403 for pages a role should not see | Worked. |
| 2 | A quick first summary of the data listed the planted errors | Re-ran the checks in code | **AI was wrong/incomplete:** it said SE33 was "missing from the ID sequence" (SE33 exists; the real problem is programme P4 does not exist) and it missed that F02 is booked in Dubai (SE02) and Abu Dhabi (SE12) on 19 Jan. Caught because the code checks the CSVs, not the summary. `test_checks.py` now fails if SE33 is not blocked or the F02 clash is not flagged. |
| 3 | Write the RAG rule | Hand-counted M11: 6 working days late (UAE, Eid days skipped), so Red; P1 Amber, P3 Amber | Matches `test_checks.py`. |
| 4 | Write the AI note code | Not run against a real model (no key). Only the AI-off path was run | Limit stated in README. |

**TEST-ONLY note:** `AI_MODE=claude_cli` in `ai.py` calls the local `claude -p` command to test one real AI status note. It only works on the developer machine and is off by default.
