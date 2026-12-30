#!/usr/bin/env python3
"""LinkedIn version of an infographic with Yasser's name/number.
usage: python3 libadge.py 07-sick [a|b] -> li-07-sick-a.png
a: subtle frosted pill in the footer, above the source line
b: subtle frosted pill top-left, in place of the series pill"""
import sys
from playwright.sync_api import sync_playwright
n=sys.argv[1];v=sys.argv[2] if len(sys.argv)>2 else "a"
s=open(f"{n}.html",encoding="utf-8").read()
PILL='<span class="yp"><b>ياسر الصقعبي</b><i></i><span dir="ltr">055 265 5676</span></span>'
CSS='''<style>.yp{display:inline-flex;align-items:center;gap:12px;height:44px;padding:0 20px;border-radius:99px;
background:rgba(255,255,255,.10);border:1px solid rgba(255,255,255,.22);-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px);
font-size:18px;color:#fff;white-space:nowrap}.yp b{font-weight:700}.yp i{width:4px;height:4px;border-radius:50%;background:rgba(255,255,255,.55)}
.yp span{font-weight:600;color:#D6E4F1;letter-spacing:.4px}</style>'''
if v=="a":
    s=s.replace('<div class="src">','<div class="src" style="display:flex;flex-direction:column;align-items:flex-start;gap:12px">'+PILL+'<span>',1)
    s=s.replace('(لم تتغير في تعديلات 2025)</div>','(لم تتغير في تعديلات 2025)</span></div>',1) if '(لم تتغير في تعديلات 2025)</div>' in s else s
else:
    s=s.replace('<div class="series">⚖️ مادة وتفسير','<div class="series" style="background:none;border:0;padding:0">'+PILL,1)
s=s.replace("</body>",CSS+"</body>",1)
open(f"li-{n}-{v}.html","w",encoding="utf-8").write(s)
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_page(viewport={'width':1080,'height':1350},device_scale_factor=2)
    pg.goto(f"file:///home/claude/info/li-{n}-{v}.html");pg.wait_for_timeout(1200);pg.screenshot(path=f"li-{n}-{v}.png")
