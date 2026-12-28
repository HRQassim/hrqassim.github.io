#!/usr/bin/env python3
"""Write cvx/pub.json: the public, anonymous part of the CV bank (shown without the PIN).
Only category, experience, education, up to 6 skills and the date added — never name, contact,
city, exact title, summary or the CV image. Needs CV_PIN to read cvx/data.bin. Run from the repo root:
  CV_PIN=... python3 -I tools/cvpub.py"""
import json, os, subprocess, sys, tempfile, datetime
tmp = tempfile.mkdtemp()
p = os.path.join(tmp, "cv.json")
subprocess.run([sys.executable, "-I", "tools/cvlock.py", "dump", p], check=True, stdout=subprocess.DEVNULL)
recs = json.load(open(p, encoding="utf-8")); os.remove(p); os.rmdir(tmp)
cut = (datetime.datetime.utcnow() + datetime.timedelta(hours=3) - datetime.timedelta(days=180)).strftime("%Y-%m-%d")
out = [{"id": r["id"], "cat": r.get("cat") or "other", "exp": r.get("exp"), "edu": r.get("edu") or "غير محدد",
        "skills": [s for s in (r.get("skills") or [])][:6], "added": r.get("added") or ""}
       for r in recs if not r.get("added") or r["added"] >= cut]
json.dump(out, open("cvx/pub.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("pub.json:", len(out), "records")
