import asyncio
from playwright.async_api import async_playwright
F="/tmp/claude-0/fonts/node_modules/@fontsource"
ff=f'''@font-face{{font-family:C3;src:url("file://{F}/cormorant/files/cormorant-latin-300-normal.woff2")}}
@font-face{{font-family:C5;src:url("file://{F}/cormorant/files/cormorant-latin-500-normal.woff2")}}
@font-face{{font-family:C3i;src:url("file://{F}/cormorant/files/cormorant-latin-300-italic.woff2")}}
@font-face{{font-family:B4;src:url("file://{F}/bodoni-moda/files/bodoni-moda-latin-400-normal.woff2")}}'''
def pg(bg,fg,acc,kind):
    if kind=="word":
        body=f'''<div class="h"></div><div class="w">RAFS</div><div class="h"></div><div class="s">S &nbsp;E &nbsp;L &nbsp;E &nbsp;C &nbsp;T</div>'''
        css=f'''.w{{font:300 230px/1 C3;letter-spacing:44px;margin:34px 0 34px 44px}}
        .h{{width:560px;height:1.5px;background:{acc}}} .s{{font:500 36px C5;letter-spacing:22px;margin-top:34px;color:{acc}}}'''
    else:
        body=f'''<div class="c"><div class="rf">R<span>A</span>F</div><div class="sg">S</div></div><div class="s">SELECT</div>'''
        css=f'''.c{{width:520px;height:520px;border:1.5px solid {acc};border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center;position:relative}}
        .c:after{{content:"";position:absolute;inset:16px;border:1px solid {acc};border-radius:50%;opacity:.6}}
        .rf{{font:300 170px/1 C3;letter-spacing:6px}} .rf span{{font-style:italic;font-family:C3i;color:{acc}}}
        .sg{{font:italic 300 150px/.8 C3i;margin-top:6px}}
        .s{{font:500 34px C5;letter-spacing:34px;margin:36px 0 0 34px;color:{acc}}}'''
    return f'''<html><head><style>{ff} body{{margin:0;width:1000px;height:1000px;background:{bg};color:{fg};display:flex;flex-direction:column;align-items:center;justify-content:center}}{css}</style></head><body>{body}</body></html>'''
B="#7BAFD4"
sets={"lux_a":("#0b0b0c","#f4efe6",B,"word"),"lux_b":("#f4efe6","#0b0b0c","#4f86b0","word"),"lux_c":("#0b0b0c","#f4efe6",B,"circ")}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); page=await b.new_page(viewport={"width":1000,"height":1000})
        for k,v in sets.items():
            open(f"/tmp/claude-0/{k}.html","w").write(pg(*v))
            await page.goto(f"file:///tmp/claude-0/{k}.html"); await page.wait_for_timeout(500)
            await page.screenshot(path=f"{k}.png")
        await b.close()
asyncio.run(main())
