"""Self-check for sessions.py: python3 tests/test_sessions.py"""
import json
import os
import sys
import tempfile
from datetime import datetime, time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "reportsmith", "scripts"))
import sessions as S

tmp = tempfile.mkdtemp()
work, other = os.path.join(tmp, "work"), os.path.join(tmp, "work-other")
os.makedirs(work); os.makedirs(other)
tz = datetime.now().astimezone().tzinfo
lo = datetime.combine(datetime(2026, 11, 19).date(), time.min, tz)
hi = datetime.combine(datetime(2026, 11, 19).date(), time.max, tz)
day = datetime(2026, 11, 19, 10, 0, tzinfo=tz).isoformat()
old = datetime(2026, 11, 1, 10, 0, tzinfo=tz).isoformat()


def write(name, rows):
    p = os.path.join(tmp, name)
    with open(p, "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows))
    return p


claude = write("c.jsonl", [
    {"type": "ai-title", "aiTitle": "Fix payments"},
    {"type": "user", "timestamp": old, "cwd": work, "message": {"content": "old prompt"}},
    {"type": "user", "timestamp": day, "cwd": work, "message": {"content": "fix double charge, token=abc123 on 10.0.0.5"}},
    {"type": "user", "timestamp": day, "cwd": work, "message": {"content": "<system-reminder>noise</system-reminder>"}},
    {"type": "assistant", "timestamp": day, "cwd": work, "message": {"content": [
        {"type": "tool_use", "name": "Edit", "input": {"file_path": os.path.join(work, "pay.py")}},
        {"type": "text", "text": "Fixed and tested."}]}},
])
s = S.read_claude(claude, lo, hi)
assert s["title"] == "Fix payments"
assert len(s["prompts"]) == 1, s["prompts"]          # old + noise dropped
assert s["files"] == {os.path.join(work, "pay.py")}
assert s["answer"] == "Fixed and tested."
out = S.render([dict(s, cwd=work)], [work])
assert "abc123" not in out and "10.0.0.5" not in out, out   # redacted
assert "pay.py" in out and "no edits" not in out
assert "no edits" in S.render([dict(s, cwd=work, files=set())], [work])   # read-only session flagged

codex = write("rollout-2026-11-19T10-00-00-01a1d364-a1a4-7c33-86d3-726fb31efd45.jsonl", [
    {"type": "session_meta", "timestamp": day, "payload": {"cwd": work}},
    {"type": "response_item", "timestamp": day, "payload": {"type": "message", "role": "user", "content": [
        {"type": "input_text", "text": "<environment_context>x</environment_context>"},
        {"type": "input_text", "text": "add retry"}]}},
    {"type": "response_item", "timestamp": day, "payload": {"type": "custom_tool_call", "input": "*** Update File: src/a.py\n"}},
    {"type": "event_msg", "timestamp": day, "payload": {"type": "task_complete", "last_agent_message": "Retry added."}},
])
c = S.read_codex(codex, lo, hi)
assert c["prompts"] == ["add retry"] and c["files"] == {"src/a.py"} and c["answer"] == "Retry added."

# Scope: sibling folder with shared prefix must not match; exclude wins.
assert S.in_scope(os.path.join(work, "x"), [work], [])
assert not S.in_scope(other, [work], [])
assert not S.in_scope(os.path.join(work, "x"), [work], [os.path.join(work, "x")])
print("ok")

# Paths: inside → relative, agent-internal → dropped, elsewhere → flagged.
assert S.show_path(os.path.join(work, "src", "a.py"), [work]) == os.path.join("src", "a.py")
assert S.show_path(os.path.join(work, "a", "b", "c", "d.py"), [work]) == os.path.join("a", "…", "d.py")
assert S.show_path(os.path.expanduser("~/.claude/x/memory/m.md"), [work]) is None
assert S.show_path("/opt/elsewhere/proj/f.py", [work]).startswith("outside:")
assert not S.show_path("/tmp/scratch/wt784/src/a/Pay.java", [work]).startswith("outside:")   # scratch worktree
print("ok paths")

# Extra redaction patterns from config.
S.REDACT.append((S.re.compile(r"acme-internal-\w+"), "[redacted]"))
assert S.redact("deployed to acme-internal-db7") == "deployed to [redacted]"
print("ok redact")
from datetime import date
assert S.period_label(date(2026, 12, 11), date(2026, 12, 11)) == "2026-12-11 (Fri)"
assert S.period_label(date(2026, 12, 7), date(2026, 12, 11)) == "2026-12-07 (Mon) to 2026-12-11 (Fri)"
assert S.is_noise("ok") and S.is_noise("Okay!") and S.is_noise("This session is being continued from a previous conversation. x")
assert not S.is_noise("set to todo")

# opencode: SQLite session -> message -> part; subagent sessions skipped.
import sqlite3
db = os.path.join(tmp, "opencode.db")
con = sqlite3.connect(db)
con.executescript("""
CREATE TABLE session (id text, parent_id text, directory text, title text, time_created int, time_updated int);
CREATE TABLE message (id text, session_id text, data text);
CREATE TABLE part (id text, message_id text, session_id text, time_created int, data text);
""")
ms = int(datetime(2026, 11, 19, 10, 0, tzinfo=tz).timestamp() * 1000)
con.execute("INSERT INTO session VALUES ('ses_main', NULL, ?, 'Fix login', ?, ?)", (work, ms, ms))
con.execute("INSERT INTO session VALUES ('ses_sub', 'ses_main', ?, 'subagent', ?, ?)", (work, ms, ms))
con.execute("INSERT INTO message VALUES ('m1', 'ses_main', ?)", (json.dumps({"role": "user"}),))
con.execute("INSERT INTO message VALUES ('m2', 'ses_main', ?)", (json.dumps({"role": "assistant"}),))
rows = [("p1", "m1", {"type": "text", "text": "fix the login timeout"}),
        ("p2", "m1", {"type": "text", "text": "injected", "synthetic": True}),
        ("p3", "m2", {"type": "tool", "tool": "edit", "state": {"input": {"filePath": os.path.join(work, "auth.ts")}}}),
        ("p4", "m2", {"type": "patch", "files": [os.path.join(work, "session.ts")]}),
        ("p5", "m2", {"type": "text", "text": "Timeout raised to 30s."})]
for pid, mid, d in rows:
    con.execute("INSERT INTO part VALUES (?, ?, 'ses_main', ?, ?)", (pid, mid, ms, json.dumps(d)))
con.commit(); con.close()
o = S.read_opencode(db, lo, hi)
assert len(o) == 1 and o[0]["title"] == "Fix login" and o[0]["cwd"] == work
assert o[0]["prompts"] == ["fix the login timeout"]
assert o[0]["files"] == {os.path.join(work, "auth.ts"), os.path.join(work, "session.ts")}
assert o[0]["answer"] == "Timeout raised to 30s."
assert S.read_opencode(os.path.join(tmp, "missing.db"), lo, hi) == []
print("ok opencode")

# Discord payload limits.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "reportsmith", "scripts"))
import discord as D
assert D.payload("short report") == {"content": "short report"}
big = D.payload("**Weekly**\n" + "x" * 3000)
assert big["embeds"][0]["title"] == "Weekly" and len(big["embeds"][0]["description"]) == 3000
huge = D.payload("Weekly\n" + ("line\n" * 2000))
assert len(huge["embeds"][0]["description"]) <= D.EMBED_MAX and "cut" in huge["embeds"][0]["description"]
print("ok discord")

# Traffic archive: newer numbers replace a date, older dates are kept.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".github", "scripts"))
import traffic as T
p = os.path.join(tmp, "daily.csv")
H = ["date", "clones", "unique_clones", "views", "unique_views"]
T.merge(p, ["date"], H, [{"date": "2026-01-01", "clones": 1, "unique_clones": 1, "views": 2, "unique_views": 1}])
T.merge(p, ["date"], H, [{"date": "2026-01-01", "clones": 5, "unique_clones": 3, "views": 9, "unique_views": 4},
                         {"date": "2026-01-02", "clones": 0, "unique_clones": 0, "views": 1, "unique_views": 1}])
import csv as _csv
rows = list(_csv.DictReader(open(p)))
assert [r["date"] for r in rows] == ["2026-01-01", "2026-01-02"] and rows[0]["clones"] == "5", rows
d = T.daily({"clones": [{"timestamp": "2026-01-03T00:00:00Z", "count": 2, "uniques": 1}]}, {"views": []})
assert d == [{"date": "2026-01-03", "clones": 2, "unique_clones": 1, "views": 0, "unique_views": 0}]
T.badges(p, tmp)
b = json.load(open(os.path.join(tmp, "badge-clones.json")))
assert b == {"schemaVersion": 1, "label": "clones", "message": "5", "color": "58a6ff"}, b
assert json.load(open(os.path.join(tmp, "badge-views.json")))["message"] == "10"
print("ok traffic")
