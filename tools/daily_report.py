#!/usr/bin/env python3
"""Daily or weekly report (PDF, Arabic) of everything that changed on hrqassim.github.io (--days 7 = the week ending --date).

  python3 -I tools/daily_report.py --date 2026-12-21 --out /home/claude/work/report.pdf [--extra extra.json]

Run from the repo root, with git history that covers the day (clone with --shallow-since=<two days before>).
It compares the site at the end of the day before with the site at the end of the day (Asia/Riyadh):
jobs, CVs, insurance contacts, Saudization decisions, templates, magazine issues, ads, join requests.
CV names need CV_PIN in the environment (the PIN is never printed); without it only counts are shown.
--extra is an optional JSON file the caller writes with things that are not in the repo:
  {"joins": [{"name","phone","city","org","title","exp"}], "pending": [{"t","co","city"}],
   "notes": ["Arabic line", ...]}
The PDF holds personal data (names, phones): keep it OUTSIDE the repo and never commit it.
"""
import argparse, base64, datetime as dt, html, json, os, re, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("--date"); ap.add_argument("--days", type=int, default=1); ap.add_argument("--out", required=True); ap.add_argument("--extra")
a = ap.parse_args()
TZ = dt.timezone(dt.timedelta(hours=3))
day = dt.date.fromisoformat(a.date) if a.date else dt.datetime.now(TZ).date()
first = day - dt.timedelta(days=a.days - 1)
start = dt.datetime.combine(first, dt.time(0), TZ); end = dt.datetime.combine(day, dt.time(0), TZ) + dt.timedelta(days=1)

def git(*args): return subprocess.run(["git", *args], capture_output=True, text=True).stdout.strip()
def rev_before(t):  # last commit before t
    return git("rev-list", "-1", "--before=" + t.isoformat(), "HEAD")
head = rev_before(end); base = rev_before(start)
commits = [l.split("\t", 1) for l in git("log", "--format=%h\t%s", "--since=" + start.isoformat(), "--until=" + end.isoformat()).splitlines() if l]

def show(rev, path):
    if not rev: return None
    r = subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None
def block(rev, bid):
    s = show(rev, "index.html")
    if not s: return []
    m = re.search(r'id="%s">(.*?)</script>' % bid, s.decode("utf-8"), re.S)
    return json.loads(m.group(1)) if m else []
def page(rev):
    s = show(rev, "index.html"); return s.decode("utf-8") if s else ""

# ---- jobs
J0 = {j["id"]: j for j in block(base, "jobdata")}; J1 = {j["id"]: j for j in block(head, "jobdata")}
jobs_new = [J1[i] for i in J1 if i not in J0]
jobs_gone = [J0[i] for i in J0 if i not in J1]
NAMES = {"t": "المسمى", "co": "الجهة", "city": "المدينة", "wa": "رقم التواصل", "em": "الإيميل", "close": "آخر موعد",
         "sal": "الراتب", "desc": "الوصف", "apply": "رابط التقديم", "skills": "المهارات", "n": "عدد الشواغر", "type": "نوع الدوام"}
jobs_edit = []
for i in J1:
    if i in J0:
        ch = [NAMES.get(k, k) for k in J1[i] if k != "posted" and J1[i].get(k) != J0[i].get(k)]
        if ch: jobs_edit.append((J1[i], ch))
today = day.isoformat()
jobs_open = [j for j in J1.values() if not j.get("close") or j["close"] >= today]

# ---- insurance, decisions, templates, ads
key = lambda x: json.dumps(x, ensure_ascii=False, sort_keys=True)
I0 = {key(x) for x in block(base, "insdata")}; ins_new = [x for x in block(head, "insdata") if key(x) not in I0]
I1 = {key(x) for x in block(head, "insdata")}; ins_gone = [x for x in block(base, "insdata") if key(x) not in I1]
D0 = {d["t"]: d for d in block(base, "decdata")}
dec_new = [d for d in block(head, "decdata") if d["t"] not in D0]
dec_upd = [d for d in block(head, "decdata") if d["t"] in D0 and key(d) != key(D0[d["t"]])]
T0 = {t["id"] for t in block(base, "tpldata")}; tpl_new = [t for t in block(head, "tpldata") if t["id"] not in T0]
A0 = {x.get("title") or x.get("t") for x in block(base, "addata")}
ads_new = [x for x in block(head, "addata") if (x.get("title") or x.get("t")) not in A0]
mags = lambda s: sorted({int(n) for n in re.findall(r"hr-professionals(\d+)\.magazinehub", s)} | ({1} if "hr-qassim-magazine" in s else set()))
mag_new = [n for n in mags(page(head)) if n not in mags(page(base))]

# ---- join requests (timestamps only live in the repo)
def jstate(rev, f, k):
    s = show(rev, f"data/{f}"); return set(json.loads(s).get(k, [])) if s else set()
joins_n = len(jstate(head, "join-state.json", "notified") - jstate(base, "join-state.json", "notified"))

# ---- CVs (encrypted)
def cvs(rev):
    meta = show(rev, "cvx/keys.json")
    if not meta: return None, 0
    meta = json.loads(meta); pin = os.environ.get("CV_PIN")
    if not pin: return None, meta.get("n", 0)
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    dk = None
    for k in meta["keys"]:
        try:
            kek = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=base64.b64decode(k["s"]), iterations=meta["it"]).derive(pin.encode())
            dk = AESGCM(kek).decrypt(base64.b64decode(k["iv"]), base64.b64decode(k["w"]), None); break
        except Exception: pass
    blob = show(rev, "cvx/data.bin")
    if dk is None or not blob: return None, meta.get("n", 0)
    recs = json.loads(AESGCM(dk).decrypt(blob[:12], blob[12:], None))
    return {r["id"]: r for r in recs}, len(recs)
C0, n0 = cvs(base); C1, n1 = cvs(head)
CAT = {"hr": "الموارد البشرية", "marketing": "التسويق", "finance": "المالية والمحاسبة", "it": "تقنية المعلومات", "sales": "المبيعات",
       "health": "الصحة", "eng": "الهندسة", "quality": "الجودة والسلامة", "admin": "الإدارة والسكرتارية", "cs": "خدمة العملاء",
       "logistics": "المشتريات واللوجستيات", "legal": "الشؤون القانونية", "other": "أخرى"}
cv_new = cv_ren = cv_gone = []
if C0 is not None and C1 is not None:
    cv_new = [r for i, r in C1.items() if i not in C0]
    cv_ren = [r for i, r in C1.items() if i in C0 and r.get("added") != C0[i].get("added") and (r.get("added") or "") >= first.isoformat()]
    cv_gone = [r for i, r in C0.items() if i not in C1]

extra = json.load(open(a.extra, encoding="utf-8")) if a.extra else {}
joins = extra.get("joins", []); pending = extra.get("pending", []); notes = extra.get("notes", []); quiz = extra.get("quiz")

# ---- page
e = lambda s: html.escape(str(s if s is not None else ""))
DAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
MON = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
dlabel = lambda d: f"{d.day} {MON[d.month - 1]} {d.year}"
def fdate(s):
    try: return dlabel(dt.date.fromisoformat(s))
    except Exception: return s or "—"
def table(cols, rows):
    if not rows: return ""
    return ('<table><thead><tr>' + "".join(f"<th>{c}</th>" for c in cols) + "</tr></thead><tbody>" +
            "".join("<tr>" + "".join(f"<td>{e(v)}</td>" for v in r) + "</tr>" for r in rows) + "</tbody></table>")
sections = []
def sec(icon, title, body, tag=""):
    if body: sections.append(f'<section><h2><span class="ic">{icon}</span>{title}{tag}</h2>{body}</section>')
def sub(t, n): return f'<h3>{t} <b>{n}</b></h3>'

cvbody = ""
if C1 is None:
    if n1 != n0: cvbody = f'<p class="note">تغيّر عدد السير من {n0} إلى {n1} (التفاصيل تحتاج رمز البنك).</p>'
else:
    row = lambda r: [r.get("name"), CAT.get(r.get("cat"), r.get("title") or ""), r.get("city"), r.get("phone")]
    for t, L in [("سير جديدة", cv_new), ("سير تجدّدت", cv_ren), ("سير انتهت مدتها وانحذفت", cv_gone)]:
        if L: cvbody += sub(t, len(L)) + table(["الاسم", "التخصص", "المدينة", "الجوال"], [row(r) for r in L])
sec("📄", "بنك السير الذاتية", cvbody)

jb = ""
jrow = lambda j: [j.get("t"), j.get("co"), j.get("city"), fdate(j.get("close"))]
if jobs_new: jb += sub("وظائف نُشرت", len(jobs_new)) + table(["المسمى", "الجهة", "المدينة", "آخر موعد"], [jrow(j) for j in jobs_new])
if jobs_edit: jb += sub("وظائف تعدّلت", len(jobs_edit)) + table(["المسمى", "الجهة", "اللي تغيّر"], [[j.get("t"), j.get("co"), "، ".join(c)] for j, c in jobs_edit])
if jobs_gone: jb += sub("وظائف انشالت (انتهت أو انقفلت)", len(jobs_gone)) + table(["المسمى", "الجهة", "المدينة", "آخر موعد"], [jrow(j) for j in jobs_gone])
if pending: jb += sub("بانتظار موافقتك", len(pending)) + table(["المسمى", "الجهة", "المدينة"], [[p.get("t"), p.get("co"), p.get("city")] for p in pending])
sec("💼", "الفرص الوظيفية", jb)

jn = ""
if joins: jn = table(["الاسم", "الجوال", "المدينة", "جهة العمل", "المسمى", "الخبرة"], [[x.get("name"), x.get("phone"), x.get("city"), x.get("org"), x.get("title"), x.get("exp")] for x in joins])
elif joins_n: jn = f'<p class="note">طلبات انضمام جديدة: {joins_n}</p>'
sec("👥", "طلبات الانضمام للمجتمع", jn)

db = ""
if dec_new: db += sub("قرارات جديدة", len(dec_new)) + table(["القرار", "النسبة", "يبدأ"], [[d["t"], d.get("pct"), d.get("start")] for d in dec_new])
if dec_upd: db += sub("قرارات تحدّثت", len(dec_upd)) + table(["القرار", "النسبة", "يبدأ"], [[d["t"], d.get("pct"), d.get("start")] for d in dec_upd])
sec("🇸🇦", "قرارات التوطين", db)

ib = ""
if ins_new: ib += sub("أرقام أُضيفت", len(ins_new)) + table(["الاسم", "الشركة", "الجوال"], [[x.get("n"), x.get("c"), x.get("p")] for x in ins_new])
if ins_gone: ib += sub("أرقام انشالت", len(ins_gone)) + table(["الاسم", "الشركة", "الجوال"], [[x.get("n"), x.get("c"), x.get("p")] for x in ins_gone])
sec("🩺", "دليل التأمين الطبي", ib)

# weekly question: the question that ran this week and how many answered (from the answers sheet)
qz = ""
if quiz:
    c, w = int(quiz.get("correct", 0)), int(quiz.get("wrong", 0)); n = c + w
    pct = f"{round(100 * c / n)}%" if n else "—"
    qz = (f'<p class="note"><b>السؤال:</b> {e(quiz.get("q", ""))}<br><b>الإجابة الصحيحة:</b> {e(quiz.get("a", ""))}</p>' +
          table(["عدد اللي جاوبوا", "إجابات صحيحة", "إجابات خاطئة", "نسبة الصح"], [[n, c, w, pct]]))
sec("❓", "سؤال الأسبوع", qz)

ob = ""
if tpl_new: ob += sub("نماذج جديدة", len(tpl_new)) + table(["النموذج", "القسم"], [[t["t"], t.get("c")] for t in tpl_new])
if mag_new: ob += sub("أعداد جديدة من المجلة", len(mag_new)) + "<p>" + "، ".join(f"العدد {n}" for n in mag_new) + "</p>"
if ads_new: ob += sub("إعلانات جديدة", len(ads_new)) + "<p>" + "، ".join(e(x.get("title") or x.get("t")) for x in ads_new) + "</p>"
if notes: ob += "<ul>" + "".join(f"<li>{e(n)}</li>" for n in notes) + "</ul>"
sec("🛠️", "تحديثات أخرى في الموقع", ob)

kpis = [("سير جديدة", len(cv_new) if C1 is not None else max(0, n1 - n0)), ("وظائف نُشرت", len(jobs_new)),
        ("طلبات انضمام", len(joins) or joins_n), ("إجمالي السير", n1), ("وظائف مفتوحة", len(jobs_open))]
logo = base64.b64encode(open("assets/logo-full-white.png", "rb").read()).decode()
font = os.path.abspath("tools/fonts/Cairo.ttf")
WEEK = a.days > 1
TITLE = "التقرير الأسبوعي" if WEEK else "التقرير اليومي"
PERIOD = (f"من {first.day} {MON[first.month-1]}" + (f" {first.year}" if first.year != day.year else "") + f" إلى {dlabel(day)}") if WEEK else f"{DAYS[day.weekday()]} {dlabel(day)}"
empty = f'<div class="empty">ما فيه تحديثات على الموقع {"هذا الأسبوع" if WEEK else "اليوم"} ✨</div>' if not sections else ""
doc = f"""<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><style>
@font-face{{font-family:Cairo;src:url("file://{font}");font-weight:200 1000}}
@page{{size:A4;margin:14mm 0 14mm}}@page:first{{margin-top:0}}*{{box-sizing:border-box}}
body{{margin:0;font-family:Cairo;color:#20324C;background:#fff;font-size:11.5pt;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
.hd{{background:linear-gradient(120deg,#20324C,#35547D);color:#fff;padding:26px 36px 22px;display:flex;align-items:center;justify-content:space-between}}
.hd img{{height:54px}}.hd h1{{margin:0;font-size:21pt;font-weight:800}}.hd p{{margin:2px 0 0;color:#C9D8E8;font-size:11.5pt}}
.wrap{{padding:22px 36px 0}}
.kpis{{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-bottom:20px}}
.k{{background:#EEF3F8;border-radius:14px;padding:10px 8px;text-align:center}}.k b{{display:block;font-size:22pt;font-weight:800;line-height:1.2}}.k span{{font-size:10pt;color:#5B6B80}}
section{{margin-bottom:16px;break-inside:auto}}h2{{font-size:14pt;margin:0 0 8px;padding-bottom:6px;border-bottom:2px solid #5B91BD;display:flex;align-items:center;gap:8px}}
.ic{{font-size:13pt}}h3{{font-size:11.5pt;margin:10px 0 6px;color:#35547D;break-after:avoid}}h2{{break-after:avoid}}h3 b{{background:#20324C;color:#fff;border-radius:999px;padding:0 9px;font-size:10pt;margin-right:4px}}
table{{width:100%;border-collapse:collapse;font-size:10.5pt}}th{{background:#20324C;color:#fff;font-weight:700;padding:6px 8px;text-align:right}}
td{{padding:6px 8px;border-bottom:1px solid #E1E7EF;vertical-align:top}}tbody tr:nth-child(even) td{{background:#F7F9FC}}tr{{break-inside:avoid}}
.note{{background:#F7F9FC;border-radius:10px;padding:8px 12px;margin:4px 0}}ul{{margin:4px 0;padding-right:20px}}li{{margin:3px 0}}
.empty{{text-align:center;font-size:15pt;color:#5B6B80;background:#F7F9FC;border-radius:16px;padding:40px}}
.ft{{margin:24px 36px 0;padding-top:10px;font-size:9pt;color:#83898F;display:flex;justify-content:space-between;border-top:1px solid #E1E7EF}}
</style></head><body>
<div class="hd"><div><h1>{TITLE}</h1><p>{PERIOD} · تحديثات موقع مجتمع محترفي الموارد البشرية</p></div><img src="data:image/png;base64,{logo}"></div>
<div class="wrap"><div class="kpis">{"".join(f'<div class="k"><b>{v}</b><span>{t}</span></div>' for t, v in kpis)}</div>{empty}{"".join(sections)}</div>
<div class="ft"><span>hrqassim.github.io</span><span>أُعدّ تلقائيًا · سرّي، فيه بيانات شخصية</span></div>
</body></html>"""

from playwright.sync_api import sync_playwright
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
hp = os.path.splitext(os.path.abspath(a.out))[0] + ".html"
open(hp, "w", encoding="utf-8").write(doc)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.goto("file://" + hp); pg.wait_for_timeout(400)
    pg.pdf(path=a.out, format="A4", print_background=True, prefer_css_page_size=True)
    b.close()
os.remove(hp)
print(json.dumps({"pdf": a.out, "changes": len(sections), "commits": len(commits), "cv_new": len(cv_new), "jobs_new": len(jobs_new),
                  "jobs_edit": len(jobs_edit), "jobs_gone": len(jobs_gone), "joins": len(joins) or joins_n, "ins_new": len(ins_new),
                  "dec": len(dec_new) + len(dec_upd), "tpl": len(tpl_new), "mag": mag_new}, ensure_ascii=False))
