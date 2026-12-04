import json,sys,os,re
S='/tmp/claude-0/-home-claude/0de3fcb9-6637-50b0-ae78-320e0b26018c/scratchpad/g'
m=json.load(open(S+'/manifest.json'))
done=set(json.load(open(S+'/done.json')))
DEFAULT=0
subs={'Boots':350,'Casual Leather Shoes':390,'Formal Shoes':432,'Hi-Top Sneakers':473,'Low-Top Sneakers':513,'Sandals':555,'Slip Ons':595}
cols={'Black':258,'White':300,'Gray':340,'Brown':382,'Beige':423,'Yellow':463,'Red':505,'Orange':545,'Pink':587,'Purple':627}
italy={'Gucci','Ferragamo','Roberto Cavalli','Dolce & Gabbana','Dolce&Gabbana','Bottega Veneta','Golden Goose','Jimmy Choo','Alexander McQueen','Common Projects'}
des={'Ferragamo':'Salvatore Ferragamo','Dolce&Gabbana':'Dolce & Gabbana'}
def ok(x):
    if f"{x['item_id']}|{x['size']}" in done: return False
    try: s=float(x['size'])
    except: return False
    if s>8.5 or s<5: return False
    if x['brand'] not in italy: return False
    c=x['color'].split()[0].split('/')[0]
    if c not in cols: return False
    return os.path.isdir(f"{S}/{x['item_id']}") and x['sub'] in subs
q=[x for x in m if ok(x)]
q.sort(key=lambda x:-(x['price']-x['floor']))
def short(t):
    t=re.sub(r"\b(Men's|Authentic|New|Mens)\b","",t); t=re.sub(r"\s+"," ",t).strip()
    while len(t)>60: t=t.rsplit(' ',1)[0]
    return t
i=int(sys.argv[1]); x=q[i]
print('QUEUE',len(q),file=sys.stderr)
c=x['color'].split()[0].split('/')[0]
size=float(x['size']); y=int(20+40.7*((size-5)/0.5))
name=short(x['title'])
b=x['brand']; d=des.get(b,b)
desc=f"Brand new, never worn, with box. {name}. Men's US {x['size']}. Ships promptly with tracking."
ph=[f"{S}/{x['item_id']}/{n}.jpg" for n in range(1,5) if os.path.exists(f"{S}/{x['item_id']}/{n}.jpg")]
A=lambda a,**k:{"name":"computer","input":dict(action=a,tabId=1984493154,**k)}
L=lambda xy,s:A("left_click",coordinate=list(xy),action_summary=s)
T=lambda t,s:A("type",text=t,action_summary=s)
sc=lambda n:A("scroll",coordinate=[720,400],scroll_direction="down",scroll_amount=n)
acts=[{"name":"navigate","input":{"tabId":1984493154,"url":"https://www.grailed.com/sell/new"}},
L((507,310),"Opens department"),L((368,396),"Menswear"),L((420,518),"Footwear"),L((932,310),"Opens sub-category"),L((828,subs[x['sub']]),"Sub-category"),
L((507,368),"Designer field"),T(d,"Types designer"),L((355,408),"Picks designer"),
*([A("zoom",region=[320,280,1120,440],scale=0.3)] if b!='Gucci' else []),
L((932,368),"Opens size"),L((817,y),"Selects size"),L((507,572),"Item name"),T(name,"Types name"),sc(5),
L((507,218),"Color dropdown"),L((387,cols[c]),"Color"),L((507,386),"Condition"),L((388,425),"New/Never Worn"),
L((717,567),"Description"),T(desc,"Types description"),sc(5),L((507,325),"Style"),L((360,405),"Luxury"),
L((507,512),"Country"),T("Italy","Types Italy"),L((340,548),"Picks Italy"),sc(5),
L((520,275),"Price"),T(str(x['price']),"Types price"),L((669,331),"Accept offers off"),L((520,527),"Floor"),T(str(x['floor']),"Types floor"),
{"name":"find","input":{"tabId":1984493154,"query":"empty photo slot file inputs"}},
*[{"name":"file_upload","input":{"tabId":1984493154,"ref":r,"paths":[p]}} for r,p in zip(["ref_505","ref_508","ref_511","ref_514"],ph)],
L((557,621),"Saves as draft"),A("wait",duration=2),A("screenshot",scale=0.3)]
print(json.dumps(acts))
print('META',x['item_id'],x['size'],name,x['price'],x['floor'],ph,file=sys.stderr)
