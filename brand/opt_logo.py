import asyncio
from playwright.async_api import async_playwright
F="/tmp/claude-0/fonts/node_modules/@fontsource"
def ft(n,fam,w,st="normal"): return f'@font-face{{font-family:{n};font-style:{st};src:url("file://{F}/{fam}/files/{fam}-latin-{w}-{st}.woff2")}}'
ff="".join([ft("C3","cormorant",300),ft("C5","cormorant",500),ft("C3i","cormorant",300,"italic"),ft("C5i","cormorant",500,"italic"),
 ft("B4","bodoni-moda",400),ft("B7","bodoni-moda",700),ft("CG","cinzel",400) if False else "", ft("IT","italiana",400)])
B="#7BAFD4"; CREAM="#f4efe6"; INK="#0b0b0c"; NAVY="#0a1a2f"
def P(bg,fg,css,body): return f'<html><head><style>{ff} body{{margin:0;width:1000px;height:1000px;background:{bg};color:{fg};display:flex;flex-direction:column;align-items:center;justify-content:center}}{css}</style></head><body>{body}</body></html>'
O={}
# 1 thin caps with apostrophe, black
O["o1"]=P(INK,CREAM,f".w{{font:300 190px/1 C3;letter-spacing:30px;margin-left:30px}} .s{{font:500 34px C5;letter-spacing:36px;margin:30px 0 0 36px;color:{B}}}",'<div class="w">RAF’S</div><div class="s">SELECT</div>')
# 2 Bodoni roman cream on navy, with hairline frame
O["o2"]=P(NAVY,CREAM,f".f{{border:1.5px solid {B};padding:70px 80px 56px;text-align:center;position:relative}} .f:after{{content:'';position:absolute;inset:10px;border:1px solid {B};opacity:.5}} .w{{font:400 150px/1 B4;letter-spacing:16px}} .s{{font:400 30px IT;letter-spacing:34px;margin:26px 0 0 34px;color:{B}}}",'<div class="f"><div class="w">RAF’S</div><div class="s">SELECT</div></div>')
# 3 italic Raf's script-ish serif with big R
O["o3"]=P(CREAM,INK,f".w{{font:italic 300 300px/1 C3i;letter-spacing:2px}} .w b{{font:italic 500 420px/0.8 C5i;color:#2f6f9f;font-weight:500}} .s{{font:500 34px C5;letter-spacing:40px;margin:24px 0 0 40px}}",'<div class="w"><b>R</b>af’s</div><div class="s">SELECT</div>')
# 4 monogram R in square + wordmark
O["o4"]=P(INK,CREAM,f".m{{width:230px;height:230px;border:1.5px solid {B};display:flex;align-items:center;justify-content:center;font:italic 300 190px/1 C3i;color:{B}}} .w{{font:300 96px C3;letter-spacing:26px;margin:46px 0 0 26px}} .s{{font:500 28px C5;letter-spacing:34px;margin:20px 0 0 34px;color:{B}}}",'<div class="m">R</div><div class="w">RAF’S</div><div class="s">SELECT</div>')
# 5 stacked: RAF / ’S with rule, bold Bodoni
O["o5"]=P("#ffffff",INK,f".w{{font:700 200px/.95 B7;letter-spacing:6px}} .w i{{font:italic 400 200px C3i;color:{B};font-style:italic}} .h{{width:420px;height:2px;background:{INK};margin:26px 0}} .s{{font:400 36px B4;letter-spacing:30px;margin-left:30px}}",'<div class="w">RAF<i>’s</i></div><div class="h"></div><div class="s">SELECT</div>')
# 6 oval seal
O["o6"]=P(CREAM,INK,f".o{{width:640px;height:420px;border:2px solid {INK};border-radius:50%;display:flex;flex-direction:column;align-items:center;justify-content:center;position:relative}} .o:after{{content:'';position:absolute;inset:14px;border:1px solid {INK};border-radius:50%}} .w{{font:300 130px/1 C3;letter-spacing:14px;margin-left:14px}} .s{{font:500 26px C5;letter-spacing:30px;margin:14px 0 0 30px;color:#2f6f9f}}",'<div class="o"><div class="w">RAF’S</div><div class="s">SELECT</div></div>')
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={"width":1000,"height":1000})
        for k,h in O.items():
            open(f"/tmp/claude-0/{k}.html","w").write(h)
            await pg.goto(f"file:///tmp/claude-0/{k}.html"); await pg.wait_for_timeout(400)
            await pg.screenshot(path=f"{k}.png")
        await b.close()
asyncio.run(main())
from PIL import Image
ims=[Image.open(f"o{i}.png").resize((500,500)) for i in range(1,7)]
sheet=Image.new("RGB",(1500,1000))
for i,im in enumerate(ims): sheet.paste(im,((i%3)*500,(i//3)*500))
sheet.save("opt_sheet.png")
