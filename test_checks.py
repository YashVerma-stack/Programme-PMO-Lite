"""Simple checks that the planted errors are found. Run: python test_checks.py"""
from data import build

d = build()
flags = {s["session_id"]: " ".join(s["flags"]) for s in d["sessions"]}
rag = {k: p["rag"] for k, p in d["programmes"].items()}

assert rag == {"P1": "Amber", "P2": "Red", "P3": "Amber"}, rag
assert "weekend" in flags["SE03"] and "weekend" in flags["SE24"]
assert "must end by 14:00" in flags["SE16"]
assert "Founding Day" in flags["SE26"]
assert "clearance" in flags["SE34"]                      # needs faculty.csv + programmes.csv joined
assert "not in faculty.csv" in flags["SE32"]
assert "above expected" in flags["SE01"]
assert "also booked" in flags["SE02"] and "also booked" in flags["SE12"]   # same faculty, two cities, same day
assert next(s for s in d["sessions"] if s["session_id"] == "SE13")["corrected"]
assert next(s for s in d["sessions"] if s["session_id"] == "SE33")["blocked"]
assert any(m["milestone_id"] == "M18" and m["flags"] for m in d["milestones"])
assert any(x["item_id"] == "I004" and "no owner" in x["flags"] for x in d["raid"])
assert [c for c in d["capacity"] if c["over"]][0]["week"] == "2027-W07"
print("All checks passed")
