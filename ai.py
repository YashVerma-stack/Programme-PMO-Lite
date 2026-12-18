"""ALL AI use is in this one file. The rest of the app never talks to a model.

AI is OFF unless you set AI_ENABLED=1 and ANTHROPIC_API_KEY. With AI off (or for a programme
where AI is not allowed) the status note is built from fixed rules, so the tool still works.
To change the model or host (for example a UAE or KSA hosted one), change only this file."""
import json
import os
import subprocess
import tempfile
import urllib.request
from datetime import datetime
from pathlib import Path

AI_ENABLED = os.environ.get("AI_ENABLED", "0") == "1"      # the one AI switch
API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = os.environ.get("AI_MODEL", "claude-haiku-5-5")
API_URL = os.environ.get("AI_API_URL", "https://api.anthropic.com/v1/messages")
# TEST-ONLY: AI_MODE=claude_cli calls the local `claude -p` command (a Claude Code subscription, no API key).
# It only works on the developer machine. Do not use it for the submission or for any real client.
AI_MODE = os.environ.get("AI_MODE", "api")
LOG_FILE = Path(__file__).parent / "logs" / "ai_calls_log.csv"


def log_ai_use(programme_id, user, what):
    """Every AI decision (used or skipped) is written to the log file."""
    if not LOG_FILE.exists():
        LOG_FILE.write_text("time,programme,user,model,what\n", encoding="utf-8")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S},{programme_id},{user},{"claude_cli (TEST-ONLY)" if AI_MODE == "claude_cli" else MODEL},{what}\n")


def call_model_cli(prompt):
    """TEST-ONLY: ask the local Claude Code command-line tool. Same prompt, same facts only."""
    done = subprocess.run(["claude", "-p", prompt], capture_output=True, text=True, timeout=180,
                          cwd=tempfile.gettempdir())  # neutral folder, so no project files are read
    if done.returncode != 0 or not done.stdout.strip():
        raise RuntimeError("claude command failed")
    return done.stdout.strip()


def call_model(prompt):
    """The only place a model is called. Returns text."""
    if AI_MODE == "claude_cli":
        return call_model_cli(prompt)
    body = json.dumps({"model": MODEL, "max_tokens": 400,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request(API_URL, data=body, headers={
        "x-api-key": API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as reply:
        return json.loads(reply.read())["content"][0]["text"]


def rule_based_note(facts):
    """No-AI version of the note, built only from the computed facts."""
    text = f"{facts['name']} is {facts['rag']} as of {facts['as_of']}."
    if facts["reasons"]:
        text += " Why: " + "; ".join(facts["reasons"]) + "."
    text += (f" {facts['open_raid']} RAID items are open, {facts['overdue']} overdue."
             f" {facts['session_flags']} sessions have calendar flags.")
    if facts["sponsor_actions"]:
        text += " Needed from sponsor: " + "; ".join(facts["sponsor_actions"]) + "."
    return text


def make_note(facts, programme, user):
    """Returns (text, source). Keeps the note to 150 words or fewer."""
    source = "Rules (no AI)"
    text = None
    if not AI_ENABLED:
        log_ai_use(programme["programme_id"], user, "AI skipped: global AI switch is off")
    elif not programme["ai_on"]:
        log_ai_use(programme["programme_id"], user, "AI skipped: AI not allowed for this programme")
    elif not API_KEY and AI_MODE != "claude_cli":
        log_ai_use(programme["programme_id"], user, "AI skipped: no API key set")
    else:
        prompt = ("Write a weekly programme status note for a sponsor in 150 words or fewer, plain text, no markdown. "
                  "Use ONLY these facts, add no new numbers or names:\n" + json.dumps(facts))
        try:
            text = call_model(prompt)
            source = "AI (TEST-ONLY claude_cli)" if AI_MODE == "claude_cli" else f"AI ({MODEL})"
            log_ai_use(programme["programme_id"], user, "AI note drafted (facts only sent, no personal data)")
        except Exception as error:  # fall back to the rule-based note
            log_ai_use(programme["programme_id"], user, f"AI call failed: {type(error).__name__}")
    if text is None:
        text = rule_based_note(facts)
    words = text.split()
    if len(words) > 150:
        text = " ".join(words[:150]) + " ..."
    return text, source
