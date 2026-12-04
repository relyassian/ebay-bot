import asyncio
from playwright.async_api import async_playwright
F="/tmp/claude-0/fonts/node_modules/@fontsource"
ff=f'''@font-face{{font-family:B;font-weight:900;font-style:italic;src:url("file://{F}/bodoni-moda/files/bodoni-moda-latin-900-italic.woff2")}}
@font-face{{font-family:B7;font-weight:700;src:url("file://{F}/bodoni-moda/files/bodoni-moda-latin-700-normal.woff2")}}
@font-face{{font-family:B4;src:url("file://{F}/bodoni-moda/files/bodoni-moda-latin-400-normal.woff2")}}
@font-face{{font-family:GV;src:url("file://{F}/great-vibes/files/great-vibes-latin-400-normal.woff2")}}
@font-face{{font-family:PS;src:url("file://{F}/pinyon-script/files/pinyon-script-latin-400-normal.woff2")}}'''
BLUE="#7BAFD4"
def wrap(bg,body,css=""):
    return f'<html><head><style>{ff} body{{margin:0;width:1000px;height:1000px;background:{bg};display:flex;align-items:center;justify-content:center;flex-direction:column}}{css}</style></head><body>{body}</body></html>'
# 1: badge, four letters in a 2x2 circle, letters overlapping the ring
p1=wrap("#0b0b0c",f'''<div class="b"><div class="g"><span>R</span><span>A</span><span>F</span><span>S</span></div></div><div class="t">SELECT</div>''',
f'''.b{{width:560px;height:560px;border-radius:50%;border:6px solid {BLUE};display:flex;align-items:center;justify-content:center;position:relative}}
.b:after{{content:"";position:absolute;inset:18px;border-radius:50%;border:2px solid #fff}}
.g{{display:grid;grid-template-columns:200px 200px;grid-template-rows:190px 190px;gap:0;font:italic 900 250px/1 B;color:#fff}}
.g span{{display:flex;align-items:center;justify-content:center}} .g span:nth-child(2n){{color:{BLUE}}} .g span:nth-child(3){{margin-top:-20px}} .g span:nth-child(4){{margin-top:-20px}}
.t{{font:400 54px B4;letter-spacing:40px;color:#fff;margin:44px 0 0 40px}}''')
# 2: script Rafs with a swash line from the f tail through to the s
p2=wrap("#ffffff",f'''<div class="s">Rafs</div><svg width="760" height="120" viewBox="0 0 760 120"><path d="M40 50 C 220 100, 420 0, 720 40" stroke="{BLUE}" stroke-width="6" fill="none" stroke-linecap="round"/><circle cx="720" cy="40" r="9" fill="{BLUE}"/></svg><div class="t">SELECT</div>''',
f'''.s{{font:420px/1 GV;color:#0b0b0c;margin-top:-60px}} .t{{font:400 54px B4;letter-spacing:44px;color:#0b0b0c;margin:10px 0 0 44px}}''')
# 3: R A F stacked tall with giant S behind in blue
p3=wrap(BLUE,f'''<div class="w"><div class="S">S</div><div class="r">RAF</div></div><div class="t">SELECT</div>''',
f'''.w{{position:relative;width:700px;height:560px}}
.S{{position:absolute;left:150px;top:-130px;font:italic 900 820px/1 B;color:#0b0b0c;opacity:.95}}
.r{{position:absolute;left:30px;top:140px;font:900 italic 240px/1 B;color:#fff;letter-spacing:-6px;mix-blend-mode:normal;text-shadow:0 0 0 #fff}}
.t{{font:400 54px B4;letter-spacing:44px;color:#fff;margin:30px 0 0 44px}}''')
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={"width":1000,"height":1000})
        for k,h in {"rafs_a":p1,"rafs_b":p2,"rafs_c":p3}.items():
            open(f"/tmp/claude-0/{k}.html","w").write(h)
            await pg.goto(f"file:///tmp/claude-0/{k}.html"); await pg.wait_for_timeout(500)
            await pg.screenshot(path=f"{k}.png")
        await b.close()
asyncio.run(main())
