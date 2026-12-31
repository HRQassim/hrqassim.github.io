#!/usr/bin/env python3
"""LinkedIn 'مادة من نظام العمل' card, 1080x1080, same look as the quote card.
usage: python3 art.py <key>   (cards defined in CARDS)"""
import sys
from playwright.sync_api import sync_playwright
CARDS={
 "113":dict(n="113",t="إجازات المناسبات",rows=[("5 أيام","الزواج، أو وفاة الزوج أو أحد الأصول أو الفروع"),("3 أيام","وفاة الأخ أو الأخت"),("3 أيام","ولادة مولود، تُؤخذ خلال 7 أيام من الولادة")],note="كلها بأجر كامل، وما تنخصم من رصيد الإجازة السنوية"),
 "154":dict(n="154",t="ساعة الرضاعة",rows=[("ساعة يوميًا","للأم العاملة بعد عودتها من إجازة الوضع"),("بأجر كامل","تنحسب من ساعات العمل الفعلية"),("24 شهر","من تاريخ الولادة، حسب اللائحة التنفيذية")],note="وتختار وقتها بما يناسب العمل، وتبلّغ جهة العمل كتابيًا"),
 "151":dict(n="151",t="إجازة الوضع",rows=[("12 أسبوع","بأجر كامل، بعد ما كانت 10 أسابيع"),("6 أسابيع","إلزامية بعد الولادة"),("6 أسابيع","توزّعها العاملة كما تشاء، من 4 أسابيع قبل الموعد المتوقع")],note="ولها تمديدها شهر بدون أجر"),
}
k=sys.argv[1];c=CARDS[k]
rows="".join(f'<div class="r"><b>{a}</b><span>{b}</span></div>' for a,b in c["rows"])
h=f'''<!doctype html><html dir="rtl"><head><meta charset="utf-8"><style>@font-face{{font-family:Cairo;src:url(Cairo.ttf)}}*{{margin:0;box-sizing:border-box}}html{{overflow:hidden;width:1080px;height:1080px}}
body{{width:1080px;height:1080px;font-family:Cairo;background:radial-gradient(80% 70% at 85% 10%,#35547D 0,#20324C 55%,#18263B 100%);color:#fff;padding:84px 90px;display:flex;flex-direction:column;position:relative;overflow:hidden}}
body:after{{content:"";position:absolute;width:760px;height:760px;border-radius:50%;border:1.5px solid rgba(255,255,255,.07);left:-300px;bottom:-320px}}
.top{{display:flex;align-items:center;gap:16px;font-size:24px;color:#C9D8E8;font-weight:600}}.top img{{width:54px}}
.kick{{margin-top:70px;font-size:26px;color:#8FB8DD;font-weight:700}}
h1{{display:flex;align-items:baseline;gap:22px;margin-top:4px}}h1 .n{{font-size:120px;font-weight:800;line-height:1.1;color:#fff}}h1 .t{{font-size:50px;font-weight:800;color:#DCE8F4}}
.rows{{margin-top:34px;display:flex;flex-direction:column;gap:16px}}
.r{{display:flex;align-items:center;gap:26px;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.10);border-radius:22px;padding:22px 28px}}
.r b{{flex:none;min-width:190px;font-size:36px;font-weight:800;color:#8FB8DD}}.r span{{font-size:27px;line-height:1.5;color:#EAF1F8;font-weight:600}}
.note{{margin-top:26px;font-size:24px;color:#C9D8E8}}
.ft{{margin-top:auto;display:flex;align-items:center;justify-content:space-between;border-top:1px solid rgba(255,255,255,.18);padding-top:28px;font-size:22px;color:#C9D8E8}}
.yp{{display:inline-flex;align-items:center;gap:12px;height:46px;padding:0 22px;border-radius:99px;background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.22);color:#fff;font-size:19px}}.yp i{{width:4px;height:4px;border-radius:50%;background:rgba(255,255,255,.55)}}.yp span{{color:#D6E4F1;font-weight:600;letter-spacing:.4px}}
.lq{{display:flex;align-items:center;gap:16px}}.lq>span{{text-align:left;line-height:1.35}}.lq b{{display:block;font-size:20px;color:#fff;font-weight:700}}.lq small{{font-size:17px;color:#9FB6CD}}.lq img{{width:92px;height:92px;border-radius:12px;background:#fff;padding:5px}}</style></head><body>
<div class="top"><img src="logo-icon-white.png">مجتمع محترفي الموارد البشرية</div>
<div class="kick">مادة من نظام العمل</div>
<h1><span class="n">{c["n"]}</span><span class="t">{c["t"]}</span></h1>
<div class="rows">{rows}</div><div class="note">{c["note"]}</div>
<div class="ft"><span class="yp"><b>ياسر الصقعبي</b><i></i><span dir="ltr">055 265 5676</span></span><span class="lq"><span><b>تابعني على لينكدإن</b><small>hrqassim.github.io</small></span><img src="qr_li.png"></span></div>
</body></html>'''
open(f"art-{k}.html","w").write(h)
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':1080,'height':1080},device_scale_factor=2)
    pg.goto(f"file:///home/claude/info/art-{k}.html");pg.wait_for_timeout(800);pg.screenshot(path=f"/home/claude/info/لينكدإن-المادة-{k}.png")
