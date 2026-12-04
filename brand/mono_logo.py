import asyncio
from playwright.async_api import async_playwright
B="#7BAFD4"
def svg(bg,fg,acc,path,extra=""):
    return f'''<html><body style="margin:0;background:{bg}"><svg width="1000" height="1000" viewBox="0 0 1000 1000">
<g fill="none" stroke="{fg}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round">{path}</g>{extra}</svg></body></html>'''
# A: single stroke R: stem up, bowl, leg flows into an S-curve ending in a loop
A='''<path d="M330 760 L330 250 C330 220 350 210 380 210 L520 210 C640 210 660 380 540 410 C500 420 430 425 400 425 L440 425 C520 425 560 470 600 540 C650 625 730 700 650 760 C590 805 520 760 560 700 C600 640 700 650 720 720" stroke="#fff"/>'''
B_='''<path d="M300 780 L300 220 L520 220 C660 220 660 450 520 450 L300 450 M470 450 C560 450 600 560 640 640 C690 740 820 780 720 840 C640 890 580 800 660 760" />'''
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={"width":1000,"height":1000})
        for k,h in {"m_a":svg("#0b0b0c",B,B,A.replace('stroke="#fff"','')),"m_b":svg("#0b0b0c",B,B,B_)}.items():
            open(f"/tmp/claude-0/{k}.html","w").write(h)
            await pg.goto(f"file:///tmp/claude-0/{k}.html"); await pg.screenshot(path=f"{k}.png")
        await b.close()
asyncio.run(main())
