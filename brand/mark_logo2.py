import asyncio
from playwright.async_api import async_playwright
F="/tmp/claude-0/fonts/node_modules/@fontsource"
ff=f'''@font-face{{font-family:B;font-weight:900;font-style:italic;src:url("file://{F}/bodoni-moda/files/bodoni-moda-latin-900-italic.woff2")}}
@font-face{{font-family:B4;font-weight:400;src:url("file://{F}/bodoni-moda/files/bodoni-moda-latin-400-normal.woff2")}}
@font-face{{font-family:I;src:url("file://{F}/italiana/files/italiana-latin-400-normal.woff2")}}'''
def html(bg,fg,acc,mode):
    if mode=="mono":   # two interlocked S forming one mark + small wordmark
        body=f'''<div class="m"><span class="s1">S</span><span class="s2">S</span></div>
        <div class="w">RAF<i></i>S &nbsp;SELECT</div>'''
    elif mode=="dash": # wordmark where the dash is a long stroke running into the S
        body=f'''<div class="d"><span>Raf</span><b></b><span class="big">s</span></div><div class="sel">SELECT</div>'''
    else:              # stacked, S shared
        body=f'''<div class="st"><div>RAF</div><div class="row"><i></i><span>S</span></div><div>ELECT</div></div>'''
    return f'''<html><head><style>{ff}
body{{margin:0;width:1000px;height:1000px;background:{bg};color:{fg};display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:B}}
.m{{position:relative;width:520px;height:520px}}
.m span{{position:absolute;font:italic 900 560px/1 B;left:90px;top:-40px}}
.s1{{color:{fg}}} .s2{{color:{acc};transform:scaleY(-1) translate(70px,-30px);mix-blend-mode:normal;opacity:.92}}
.w{{font:400 56px B4;letter-spacing:26px;margin-top:30px;margin-left:26px;display:flex;align-items:center}}
.w i{{display:inline-block;width:70px;height:4px;background:{acc};margin:0 12px 0 14px}}
.d{{display:flex;align-items:flex-end;font:italic 900 300px/0.9 B}}
.d b{{width:150px;height:14px;background:{acc};margin:0 -10px 70px -4px}}
.big{{color:{acc}}}
.sel{{font:400 64px B4;letter-spacing:60px;margin:20px 0 0 60px}}
.st{{font:900 190px/0.95 B;font-style:italic;text-align:left}}
.row{{display:flex;align-items:center}} .row i{{width:260px;height:12px;background:{acc};margin-right:20px}}
.row span{{color:{acc};font-size:300px;line-height:.8}}
</style></head><body>{body}</body></html>'''
sets={"blue_a":("#0b0b0c","#7BAFD4","#ffffff","dash"),
      "blue_b":("#7BAFD4","#ffffff","#0b0b0c","dash"),
      "blue_c":("#ffffff","#0b0b0c","#7BAFD4","dash")}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={"width":1000,"height":1000})
        for k,(bg,fg,acc,m) in sets.items():
            open(f"/tmp/claude-0/{k}.html","w").write(html(bg,fg,acc,m))
            await pg.goto(f"file:///tmp/claude-0/{k}.html"); await pg.wait_for_timeout(500)
            await pg.screenshot(path=f"{k}.png")
        await b.close()
asyncio.run(main())
