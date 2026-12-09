import asyncio
from playwright.async_api import async_playwright
F="/tmp/claude-0/fonts/node_modules/@fontsource"
BLUE="#4B9CD3"; NAVY="#13294B"
def wm(bg,fg,acc):
    return f'''<html><head><style>
@font-face{{font-family:S;src:url("file://{F}/pinyon-script/files/pinyon-script-latin-400-normal.woff2")}}
@font-face{{font-family:C;src:url("file://{F}/cormorant-garamond/files/cormorant-garamond-latin-500-normal.woff2")}}
body{{margin:0;width:1600px;height:900px;background:{bg};display:flex;flex-direction:column;align-items:center;justify-content:center}}
.n{{font-family:S;color:{fg};font-size:300px;line-height:1.3;padding-bottom:10px}}
.l{{display:flex;align-items:center;gap:26px;width:900px}}
.l i{{flex:1;height:3px;background:linear-gradient(90deg,transparent,{acc},transparent)}}
.l b{{width:18px;height:18px;background:{acc};transform:rotate(45deg)}}
.s{{font-family:C;color:{acc};font-size:64px;letter-spacing:46px;margin:14px 0 0 46px}}
</style></head><body><div class="n">Raf&#8217;s Select</div><div class="l"><i></i><b></b><i></i></div><div class="s">SELECT</div></body></html>'''
def av(bg,fg,ring):
    return f'''<html><head><style>
@font-face{{font-family:S;src:url("file://{F}/pinyon-script/files/pinyon-script-latin-400-normal.woff2")}}
body{{margin:0;width:1000px;height:1000px;background:{bg};display:flex;align-items:center;justify-content:center}}
.c{{width:860px;height:860px;border-radius:50%;border:6px solid {ring};display:flex;align-items:center;justify-content:center}}
.c div{{width:800px;height:800px;border-radius:50%;border:2px solid {ring};display:flex;align-items:center;justify-content:center;font-family:S;color:{fg};font-size:470px;line-height:1;padding:0 0 40px 0}}
</style></head><body><div class="c"><div>Rs</div></div></body></html>'''
O={"wordmark_blue_on_white":wm("#ffffff",BLUE,NAVY),"wordmark_white_on_blue":wm(BLUE,"#ffffff","#ffffff"),"wordmark_white_on_navy":wm(NAVY,"#ffffff",BLUE),"wordmark_navy_on_cream":wm("#f6f0e2",NAVY,BLUE),
 "avatar_white_on_blue":av(BLUE,"#ffffff","#ffffff"),"avatar_blue_on_white":av("#ffffff",BLUE,NAVY),"avatar_white_on_navy":av(NAVY,"#ffffff",BLUE)}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for k,h in O.items():
            w,hh=(1600,900) if k.startswith("word") else (1000,1000)
            pg=await b.new_page(viewport={"width":w,"height":hh})
            open(f"/tmp/claude-0/{k}.html","w").write(h)
            await pg.goto(f"file:///tmp/claude-0/{k}.html"); await pg.wait_for_timeout(600)
            await pg.screenshot(path=f"{k}.png")
        await b.close()
asyncio.run(main())
