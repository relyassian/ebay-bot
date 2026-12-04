import asyncio
from playwright.async_api import async_playwright
F="/tmp/claude-0/fonts/node_modules/@fontsource"
ff=f'''@font-face{{font-family:B4;font-weight:400;src:url("file://{F}/bodoni-moda/files/bodoni-moda-latin-400-normal.woff2")}}
@font-face{{font-family:B7;font-weight:700;src:url("file://{F}/bodoni-moda/files/bodoni-moda-latin-700-normal.woff2")}}
@font-face{{font-family:B7i;font-style:italic;font-weight:700;src:url("file://{F}/bodoni-moda/files/bodoni-moda-latin-700-italic.woff2")}}
@font-face{{font-family:IT;src:url("file://{F}/italiana/files/italiana-latin-400-normal.woff2")}}'''
def page(bg,fg,fg2,sel):
    # SVG so letters overlap with background-colored outlines (knockout weave)
    return f'''<html><head><style>{ff} body{{margin:0;background:{bg}}} 
text{{paint-order:stroke fill;stroke:{bg};stroke-width:14px;stroke-linejoin:round}}</style></head><body>
<svg width="1000" height="1000" viewBox="0 0 1000 1000">
<text x="500" y="560" font-family="B4" font-size="560" text-anchor="middle" fill="{fg}">A</text>
<text x="330" y="640" font-family="B7i" font-style="italic" font-weight="700" font-size="330" text-anchor="middle" fill="{fg2}">R</text>
<text x="690" y="640" font-family="B7i" font-style="italic" font-weight="700" font-size="330" text-anchor="middle" fill="{fg2}">F</text>
<text x="500" y="520" font-family="B7i" font-style="italic" font-weight="700" font-size="250" text-anchor="middle" fill="{fg}">S</text>
<text x="500" y="830" font-family="IT" font-size="58" letter-spacing="34" text-anchor="middle" fill="{sel}" style="stroke:none">SELECT</text>
</svg></body></html>'''
sets={"weave_a":("#4a9ae0","#ffffff","#ffffff","#ffffff"),
      "weave_b":("#ffffff","#0b0b0c","#7BAFD4","#0b0b0c"),
      "weave_c":("#0b0b0c","#ffffff","#7BAFD4","#ffffff")}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={"width":1000,"height":1000})
        for k,v in sets.items():
            open(f"/tmp/claude-0/{k}.html","w").write(page(*v))
            await pg.goto(f"file:///tmp/claude-0/{k}.html"); await pg.wait_for_timeout(500)
            await pg.screenshot(path=f"{k}.png")
        await b.close()
asyncio.run(main())
