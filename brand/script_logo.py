import asyncio
from playwright.async_api import async_playwright
F="/tmp/claude-0/fonts/node_modules/@fontsource"
def page(font, file, bg, fg, accent, bg_extra=""):
    return f'''<html><head><style>
@font-face{{font-family:S;src:url("file://{F}/{font}/files/{file}")}}
@font-face{{font-family:C;src:url("file://{F}/cormorant-garamond/files/cormorant-garamond-latin-500-normal.woff2")}}
body{{margin:0;width:1000px;height:1000px;background:{bg};display:flex;flex-direction:column;align-items:center;justify-content:center;{bg_extra}}}
.n{{font-family:S;color:{fg};font-size:185px;line-height:1.25;margin-top:-10px;padding-bottom:20px;text-shadow:0 2px 0 rgba(0,0,0,.25)}}
.l{{display:flex;align-items:center;gap:22px;width:640px;margin:6px 0}}
.l i{{flex:1;height:2px;background:linear-gradient(90deg,transparent,{accent},transparent)}}
.l b{{width:14px;height:14px;background:{accent};transform:rotate(45deg)}}
.s{{font-family:C;color:{accent};font-size:46px;letter-spacing:22px;margin-left:22px}}
</style></head><body><div class="n">Rafs Select</div><div class="l"><i></i><b></b><i></i></div><div class="s">LUXURY &nbsp;AUTHENTICS</div></body></html>'''
gold="linear-gradient(135deg,#8a6a1f,#e8c872 45%,#b48a2e)"
opts={
 "script_a":page("great-vibes","great-vibes-latin-400-normal.woff2","#0d0d0d","#e2bf6a","#c9a24a"),
 "script_b":page("pinyon-script","pinyon-script-latin-400-normal.woff2","#f6f0e2","#14213d","#a8842c"),
 "script_c":page("great-vibes","great-vibes-latin-400-normal.woff2","#0b2e24","#f1e3b8","#d4b25a"),
}
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={"width":1000,"height":1000})
        for k,h in opts.items():
            open(f"/tmp/claude-0/{k}.html","w").write(h)
            await pg.goto(f"file:///tmp/claude-0/{k}.html"); await pg.wait_for_timeout(500)
            await pg.screenshot(path=f"{k}.png")
        await b.close()
asyncio.run(main())
