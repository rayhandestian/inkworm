"""Random web pages with realistic layout. page(rng) returns (html, width)."""
import json,random,re,html,glob,colorsys,os
from charset import norm,IDX,ACC
HERE=os.path.dirname(os.path.abspath(__file__))
FONTS=[f for f in json.load(open(HERE+'/fonts.json')) if not f['name'].endswith(' SC')]
POP=set("Roboto;Open Sans;Inter;Noto Sans;Lato;Montserrat;Poppins;Source Sans 3;Arimo;Tinos;Carlito;Caladea;Gelasio;Merriweather;Roboto Slab;Playfair Display;PT Sans;PT Serif;Nunito;Raleway;Ubuntu;Work Sans;IBM Plex Sans;IBM Plex Serif;DM Sans;Noto Serif;Lora;Mulish;Karla;Libre Franklin;Rubik;Fira Sans;Barlow;Manrope;Public Sans;Selawik;Figtree;Albert Sans;Hind;Cabin;Oxygen;Heebo;Titillium Web;Libre Baskerville;EB Garamond;Crimson Text;Bitter;Source Serif 4;Space Grotesk;Plus Jakarta Sans;Outfit;Exo 2;Quicksand;Geist".split(';'))
MONO=[f for f in FONTS if f['cat']=='MONOSPACE']
POPM=set("Roboto Mono;Source Code Pro;JetBrains Mono;Fira Code;Fira Mono;IBM Plex Mono;Inconsolata;Cousine;Ubuntu Mono;Space Mono;DM Mono;Anonymous Pro;Red Hat Mono;Geist Mono;Noto Sans Mono;Azeret Mono;Sometype Mono;Reddit Mono;Martian Mono;Spline Sans Mono;Overpass Mono;PT Mono;Share Tech Mono;Cutive Mono;Oxygen Mono;Nova Mono;Sono;Victor Mono;Google Sans Code;Atkinson Hyperlegible Mono;Lekton;Courier Prime;M PLUS 1 Code;Xanh Mono;Syne Mono;B612 Mono;Chivo Mono;Commit Mono;Kode Mono".split(';'))
SYS=['Liberation Sans','Liberation Serif','DejaVu Sans','DejaVu Serif','DejaVu Sans Condensed','Carlito','Caladea','Gelasio','FreeSans','FreeSerif','Inter','Fira Sans','Liberation Sans Narrow','Bitstream Charter']
SYSM=['Liberation Mono','DejaVu Sans Mono','FreeMono']
TEST_FONTS=set(f['name'] for i,f in enumerate(sorted(FONTS,key=lambda f:f['name'])) if i%29==7 and f['name'] not in POP|POPM)
TEST_FONTS|={'Red Hat Mono','Victor Mono','Fira Mono','B612 Mono'}
bycat={}
for f in FONTS:
    if f['name'] in TEST_FONTS: continue
    bycat.setdefault(f['cat'],[]).append(f)
TXT={os.path.basename(p)[:-4]:open(p,encoding='utf-8').read() for p in glob.glob(HERE+'/text/*.txt')}
CODE={os.path.basename(p):open(p,encoding='utf-8').read().split('\n\x00\n') for p in glob.glob(HERE+'/code/*')}
PHOTOS=sorted(glob.glob(HERE+'/photos/*.jpg'))
LANGS=[l for l in TXT if l not in('en','simple')]
esc=html.escape
def clean(s): return ''.join(c for c in norm(s) if c in IDX)
MILD=os.environ.get('MILD')
class G:
    def __init__(s,rng,testfonts=False):
        s.r=rng; s.faces={}; s.css=[]; s.testfonts=testfonts
        s.lang='en' if rng.random()<(.62 if MILD else .55) else rng.choice(LANGS)
        if rng.random()<.08: s.lang='simple'
    # ---- text
    def raw(s,n):
        t=TXT[s.lang if s.r.random()<.9 else 'en']; 
        for _ in range(20):
            N=len(t)-n-200; i=int(N*(.95+.05*s.r.random())) if s.testfonts else int(N*.94*s.r.random()); j=t.find(' ',i)
            u=clean(re.sub(r'\s+',' ',t[j+1:j+1+n+30])); u=u[:n].rsplit(' ',1)[0] if len(u)>n else u
            if len(u)>n*.6: return u
        return u
    def prose(s,n):
        t=s.raw(n); k=s.r.random()
        if k<.05: t=t.upper()
        elif k<.13: t=' '.join(w.upper() if s.r.random()<.3 else w for w in t.split(' '))
        elif k<.16: t=' '.join(w.title() for w in t.split(' '))
        if s.r.random()<.12:      # brackets, citations and other punctuation that prose lacks
            w=t.split(' '); 
            for _ in range(s.r.randint(1,4)):
                i=s.r.randrange(len(w)); a,b=s.r.choice(['()','[]','{}','<>','""',"''",'“”','‘’','**','``','()','[]']); w[i]=a+w[i]+b+s.r.choice(['','',',','.',';',':'])
            t=' '.join(w)
        return t[:1].upper()+t[1:]
    def title(s):
        w=s.raw(s.r.choice([12,20,30,45,60])); r=s.r.random()
        return w.title() if r<.4 else w.upper() if r<.5 else w[:1].upper()+w[1:]
    def num(s):
        r=s.r; k=r.randrange(16); a=r.randrange(10**r.randint(1,7))
        if k==0: return str(a)
        if k==1: return f'{a:,}'
        if k==2: return r.choice('$€£¥')+f'{a/100:,.2f}'
        if k==3: return f'{r.uniform(-100,100):.{r.randint(0,3)}f}%'
        if k==4: return f'{r.randint(1,12)}/{r.randint(1,28)}/{r.randint(1970,2030)}'
        if k==5: return f'{r.randint(1970,2030)}-{r.randint(1,12):02}-{r.randint(1,28):02}'
        if k==6: return f'{r.randint(0,23)}:{r.randint(0,59):02}'+r.choice(['',' AM',' PM',f':{r.randint(0,59):02}'])
        if k==7: return f'{r.uniform(0,999):.1f} '+r.choice(['KB','MB','GB','ms','s','kg','km','cm','°C','°F','kWh','px'])
        if k==8: return 'v'+'.'.join(str(r.randint(0,30)) for _ in range(3))
        if k==9: return f'+{r.randint(1,99)} {r.randint(100,999)} {r.randint(100,999)} {r.randint(1000,9999)}'
        if k==10: return f'({r.randint(200,999)}) {r.randint(200,999)}-{r.randint(1000,9999)}'
        if k==11: return '%0*x'%(r.choice([6,7,8,12,16,32]),r.getrandbits(128)%(16**8))
        if k==12: return f'{r.uniform(-9,9):.{r.randint(1,6)}f}'
        if k==13: return '.'.join(str(r.randint(0,255)) for _ in range(4))+r.choice(['',':8080','/24'])
        if k==14: return '#%06X'%r.getrandbits(24)
        return ''.join(r.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789') for _ in range(r.randint(4,14)))
    def url(s):
        r=s.r; w=[re.sub(r'\W','',x).lower() for x in s.raw(60).split()]; w=[x for x in w if x.isascii() and x] or ['a']; g=lambda:r.choice(w)
        k=r.randrange(5)
        if k==0: return f'https://www.{g()}{g()}.{r.choice(["com","org","net","io","dev","co.uk","de","id"])}/{g()}/{g()}-{g()}'
        if k==1: return f'{g()}.{g()}@{g()}.com'
        if k==2: return f'/{g()}/{g()}/{g()}.{r.choice(["py","js","txt","json","png","conf","md"])}'
        if k==3: return f'{g()}.{r.choice(["com","org","io"])}'
        return f'https://{g()}.com/{g()}?{g()}={r.randrange(999)}&{g()}={g()}'
    def rnd(s):
        r=s.r; k=r.random(); n=r.randint(3,18)
        if k<.5: return ''.join(r.choice(''.join(map(chr,range(33,127)))) for _ in range(n))
        if k<.75: return ' '.join(''.join(r.choice(list(IDX)) for _ in range(r.randint(1,6))) for _ in range(r.randint(1,4))).strip()
        return ' '.join(r.choice('IlL1|!iíìjJ0OoQDUV5S8B6G2Zz7T.,;:\'"`’“”-–—_~=+rnmcldbq9gaeec()[]{}<>/\\&%@') for _ in range(n)).replace(' ',r.choice(['','',' ']))
    def ui(s):
        r=s.r; k=r.random()
        if k<.45:
            w=s.raw(26).split()[:r.randint(1,4)]; w=' '.join(w).strip(' ,.;:-()') or 'OK'; q=r.random()
            return w.title() if q<.5 else w.upper() if q<.65 else w[:1].upper()+w[1:]
        if k<.6: return s.num()
        if k<.65: return s.url()
        if k<.70: return s.rnd()
        return r.choice("Home|About|Contact|Sign in|Log in|Sign up|Settings|Search|Search…|File|Edit|View|Help|Cancel|OK|Save|Save as…|Delete|Next|Previous|Back|Submit|Download|Upload|Share|Copy|Paste|Undo|Redo|New|Open|Close|Exit|Yes|No|More|Less|Show more|Read more|Learn more|Get started|Subscribe|Follow|Like|Reply|Comment|Comments|Menu|Profile|Account|Dashboard|Users|Teams|Projects|Issues|Pull requests|Actions|Wiki|Insights|Code|Blame|Raw|History|Branch: main|Terms|Privacy|Cookies|Accept all|Reject|Preferences|Language|English|Today|Yesterday|Now|Just now|Loading…|Error|Warning|Success|Failed|Pending|Done|To do|In progress|Total|Subtotal|Tax|Shipping|Add to cart|Buy now|Price|Quantity|Name|Email|Password|Username|Phone|Address|City|Country|State|ZIP code|Date|Time|Size|Type|Status|Description|Title|Category|Tags|Author|Published|Updated|Views|Likes|Followers|Following|Posts|Photos|Videos|Music|Play|Pause|Stop|Mute|Volume|Full screen|1x|2x|HD|4K|New Tab|Untitled|Desktop|Documents|Downloads|Pictures|Recent|Favorites|Trash|Network|Wi-Fi|Bluetooth|Battery|100%|Sound|Display|Notifications|General|Advanced|Select all|None|All|Any|Filter|Sort by|Relevance|Newest|Oldest|A–Z|Popular|Trending|Top|Latest|Best|Free|Premium|Pro|Beta|Version 2.0|© 2026|All rights reserved.|Skip to content|Table of contents|References|See also|Notes|External links".split('|'))
    def cell(s):
        k=s.r.random(); return s.num() if k<.6 else s.ui() if k<.93 else s.rnd()
    # ---- fonts
    def font(s,kind=None):
        r=s.r; k=r.random(); 
        if s.testfonts: pool=[f for f in FONTS if f['name'] in TEST_FONTS and (kind!='mono' or f['cat']=='MONOSPACE') and f['cat']!='HANDWRITING']; f=r.choice(pool)
        elif kind=='mono':
            if k<.18: return "'%s'"%r.choice(SYSM),False
            pool=[f for f in MONO if f['name'] in POPM and f['name'] not in TEST_FONTS] if k<.85 else [f for f in MONO if f['name'] not in TEST_FONTS]; f=r.choice(pool)
        elif kind=='body':
            if MILD: k*=.78
            if k<.25: return "'%s'"%r.choice(SYS),False
            if k<.68: f=r.choice([f for f in FONTS if f['name'] in POP])
            else: f=r.choice(bycat['SANS_SERIF' if r.random()<.62 else 'SERIF'])
        else:
            if k<.12: return "'%s'"%r.choice(SYS),False
            if k<.45: f=r.choice([f for f in FONTS if f['name'] in POP])
            else: f=r.choice(bycat[r.choices(['SANS_SERIF','SERIF','DISPLAY','HANDWRITING'],[.35,.2,.36,.09])[0]])
        if f['name'] not in s.faces:
            i='f%d'%len(s.faces); s.faces[f['name']]=(i,f['caseless']>.35)
            for p,st,w in f['files']:
                ww='100 900' if f['var'] else str(w)
                s.css.append(f"@font-face{{font-family:{i};font-style:{st};font-weight:{ww};src:url('file://{HERE}/{p}')}}")
        return s.faces[f['name']]
    # ---- colours
    def colors(s,dark=None):
        r=s.r; 
        if dark is None: dark=r.random()<.33
        def lum(c): 
            f=lambda v:v/12.92 if v<=.03928 else ((v+.055)/1.055)**2.4
            return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])
        for _ in range(100):
            sat=r.random()**2*(1 if r.random()<.35 else .25); h=r.random()
            L=r.uniform(.0,.3)**1 if dark else 1-r.random()**2*.28
            if r.random()<.35: L=0 if dark and r.random()<.3 else (.1 if dark else 1); sat=0
            if r.random()<.12: L=r.uniform(.2,.8); sat=r.random()
            bg=colorsys.hls_to_rgb(h,L,sat)
            lb=lum(bg); up=lb<.18 if r.random()<.96 else r.random()<.5
            fL=r.uniform(.55,1) if up else r.uniform(0,.5)
            if r.random()<.35: fL=r.uniform(.85,1) if up else r.uniform(0,.15)
            fg=colorsys.hls_to_rgb(r.random(),fL,r.random()**2 if r.random()<.6 else 0)
            lf=lum(fg); cr=(max(lf,lb)+.05)/(min(lf,lb)+.05)
            if cr>(2.2 if r.random()<.12 else 3.6): break
        hx=lambda c:'#%02x%02x%02x'%tuple(int(round(v*255)) for v in c)
        return hx(bg),hx(fg),lb<.18
    def accent(s,dark):
        r=s.r; return 'hsl(%d %d%% %d%%)'%(r.randrange(360),r.randint(30,100),r.randint(60,82) if dark else r.randint(18,42))
    def size(s): return round(s.r.choice([11,12,12,13,13,13,14,14,14,15,15,16,16,16,17,18] if MILD else [10,11,12,12,13,13,14,14,14,15,16,16,16,17,18,20])*(1 if s.r.random()<.7 else s.r.uniform(.85,1.2)),2)
    # ---- blocks
    def inline(s,t,dark):
        """sprinkle links, bold, code and highlights into running text"""
        r=s.r; w=t.split(' '); out=[]; i=0
        while i<len(w):
            if r.random()<s.deco:
                n=r.randint(1,5); x=esc(' '.join(w[i:i+n])); i+=n; k=r.random()
                if k<.45: x=f'<a style="color:{s.accent(dark)};text-decoration:{r.choice(["none","underline","underline"])}">{x}</a>'
                elif k<.65: x=f'<b>{x}</b>'
                elif k<.8: x=f'<i>{x}</i>'
                elif k<.92: x=f'<code style="font-family:{s.mono[0]};font-size:.88em;background:rgba(127,127,127,.18);border-radius:3px;padding:.1em .3em">{x}</code>'
                elif k<.96: x=x+f'<sup style="font-size:{s.r.choice([.6,.7,.75,.8])}em">{s.r.choice(["[%d]","[%d]","%d","(%d)"])%s.r.randint(1,120)}</sup>'
                else: x=f'<span style="background:{"#554400" if dark else "#fff3a0"}">{x}</span>'
                out.append(x)
            else: out.append(esc(w[i])); i+=1
        return ' '.join(out)
    def up(s,t,font): return t.upper() if font[1] else t
    def st(s,font,fs,extra=''):
        r=s.r; w=r.choices([400,300,500,600,700,800],[.62,.06,.1,.08,.12,.02])[0]
        ls=f'letter-spacing:{r.uniform(-.03,.12):.3f}em;' if r.random()<.1 else ''
        return f'font-family:{font[0]};font-size:{fs}px;font-weight:{w};{"font-style:italic;" if r.random()<.05 else ""}{ls}line-height:{r.choice([1.15,1.2,1.3,1.4,1.5,1.5,1.6,1.8])};{extra}'
    def b_article(s,dark):
        r=s.r; f=s.font('body'); h=s.font() if r.random()<.6 else f; fs=s.size(); o=[]
        for _ in range(r.randint(1,3)):
            if r.random()<.7: o.append(f'<h2 style="{s.st(h,round(fs*r.uniform(1.2,2.8),1))}margin:.6em 0 .4em">{esc(s.up(s.title(),h))}</h2>')
            for _ in range(r.randint(1,3)):
                o.append(f'<p style="margin:.5em 0">{s.inline(s.up(s.prose(r.randint(100,900)),f),dark)}</p>')
        al=r.choice(['left','left','left','justify','center'])
        return f'<div style="{s.st(f,fs)}text-align:{al}">{"".join(o)}</div>'
    def b_code(s,dark):
        r=s.r; f=s.font('mono') if r.random()<.93 else s.font('body'); fs=r.choice([10,11,12,12,13,13,14,14,15,16,18]); bg,fg,dk=s.colors(r.random()<.6)
        c=r.choice(CODE[r.choice(list(CODE))]).split('\n'); i=r.randrange(max(1,len(c)-30)); c=[clean(l) for l in c[i:i+r.randint(4,30)]]
        c=[l for l in c if l.strip()]; ind=min((len(l)-len(l.lstrip()) for l in c),default=0); c=[l[ind:] for l in c]
        pal=[s.accent(dk) for _ in range(6)]; o=[]; ln=r.random()<.3; a=r.randrange(1,900)
        for j,l in enumerate(c):
            if s.r.random()<.85:
                x=re.sub(r'("[^"]*"|\'[^\']*\')|(//.*|#.*)|(\b\d[\w.]*)|(\b(?:def|class|return|if|else|for|while|import|from|const|let|var|function|func|fn|pub|struct|type|public|static|void|int|new|self|this)\b)|([A-Za-z_]\w*)|([^\w\s]+)|(\s+)',
                  lambda m:''.join((f'<span style="color:{pal[g-1]}">{esc(m.group(g))}</span>' if g<=4 else esc(m.group(g))) for g in range(1,8) if m.group(g)),l)
            else: x=esc(l)
            num=f'<span style="color:{pal[5]};opacity:.7;display:inline-block;width:3.2em;margin-right:1.4em;text-align:right">{a+j}</span>' if ln else ''
            o.append(num+x)
        return f'<pre style="background:{bg};color:{fg};padding:{r.randint(6,20)}px;margin:8px 0;overflow:hidden;border-radius:{r.choice([0,4,8])}px;{s.st(f,fs)}">'+'\n'.join(o)+'</pre>'
    def b_table(s,dark):
        r=s.r; f=s.font('body'); fs=s.size(); nc=r.randint(2,7); b=r.choice(['1px solid rgba(127,127,127,.45)','0','0','1px solid currentColor']); pad=f'{r.randint(1,10)}px {r.randint(6,20)}px'; o=[]
        for i in range(r.randint(3,12)):
            bg=f'background:rgba(127,127,127,{.12 if i%2 else 0})' if r.random()<.9 else ''
            o.append(f'<tr style="{bg}">'+''.join(f'<{"th" if i==0 else "td"} style="border:{b};padding:{pad};text-align:{r.choice(["left","right","center"])}">{esc(s.up(s.ui() if i==0 or c==0 else s.cell(),f))}</{"th" if i==0 else "td"}>' for c in range(nc))+'</tr>')
        return f'<table style="border-collapse:collapse;{s.st(f,fs)}white-space:nowrap">{"".join(o)}</table>'
    def b_ui(s,dark):
        r=s.r; f=s.font('body'); o=[]; fs=s.size()
        for _ in range(r.randint(3,16)):
            bg,fg,_=s.colors(); k=r.random(); t=esc(s.up(s.ui(),f)); ic=s.icon(fs*1.2) if r.random()<.25 else ''
            stl=f'background:{bg};color:{fg};' if k<.5 else f'border:1px solid rgba(127,127,127,.6);' if k<.75 else ''
            o.append(f'<span style="display:inline-block;margin:{r.randint(2,10)}px {r.randint(6,22)}px;padding:{r.randint(2,12)}px {r.randint(6,22)}px;border-radius:{r.choice([0,3,6,20])}px;{stl}{s.st(f,fs if r.random()<.7 else s.size())}">{ic}{t}</span>')
        return '<div>'+''.join(o)+'</div>'
    def icon(s,z):
        r=s.r; p=' '.join(f'{r.choice("LLQ" if i else "M")}{r.randint(2,22)} {r.randint(2,22)}'+(f' {r.randint(2,22)} {r.randint(2,22)}' if False else '') for i in range(r.randint(3,7))).replace('Q','L')
        if r.random()<.35: return f'<span data-x style="font-family:Noto Color Emoji;font-size:{z:.0f}px;margin-right:.4em">{r.choice("😀🎉🔥✅⭐📷🔍⚙🏠👍❤🚀📁🔔💡")}</span>'
        extra=f'<circle cx="{r.randint(6,18)}" cy="{r.randint(6,18)}" r="{r.randint(2,9)}"/>' if r.random()<.6 else ''
        fill=r.choice(['none','currentColor']); 
        return f'<svg width="{z:.0f}" height="{z:.0f}" viewBox="0 0 24 24" fill="{fill}" stroke="currentColor" stroke-width="2" style="vertical-align:middle;margin-right:.5em"><path d="{p}"/>{extra}</svg>'
    def b_big(s,dark):
        r=s.r; f=s.font(); t=s.title() if r.random()<.7 else s.ui(); fs=r.randint(24,90)
        return f'<div style="{s.st(f,fs)}margin:6px 0;color:{s.accent(dark) if r.random()<.5 else "inherit"}">{esc(s.up(t,f))}</div>'
    def b_hero(s,dark):
        r=s.r; f=s.font(); g=s.font('body'); ph='file://'+r.choice(PHOTOS); dim=r.uniform(.25,.75); wh=r.random()<.8; ov=0 if wh else 255
        inner=f'<div style="{s.st(f,r.randint(20,64))}">{esc(s.up(s.title(),f))}</div><div style="{s.st(g,r.randint(12,24))}">{esc(s.up(s.prose(r.randint(30,200)),g))}</div>'
        return f'<div style="background:linear-gradient(rgba({ov},{ov},{ov},{dim}),rgba({ov},{ov},{ov},{dim})),url({ph});background-size:cover;color:{"#fff" if wh else "#111"};padding:{r.randint(10,50)}px;{"text-shadow:0 1px 3px #000;" if wh and r.random()<.4 else ""}">{inner}</div>'
    def b_grad(s,dark):
        r=s.r; a,fg,dk=s.colors(); f=s.font('body'); h=r.randrange(360); L=r.randint(8,30) if dk else r.randint(80,96)
        return f'<div style="background:linear-gradient({r.randrange(360)}deg,{a},hsl({h} {r.randint(0,80)}% {L}%));color:{fg};padding:{r.randint(8,30)}px;margin:6px 0;border-radius:{r.choice([0,8,16])}px;{s.st(f,s.size())}">{esc(s.up(s.prose(r.randint(20,300)),f))}</div>'
    def b_photo(s,dark):
        r=s.r; f=s.font('body'); return f'<div style="display:flex;gap:{r.randint(8,24)}px;align-items:center"><img src="file://{r.choice(PHOTOS)}" style="width:{r.randint(80,320)}px"><div style="{s.st(f,s.size())}">{s.inline(s.up(s.prose(r.randint(30,300)),f),dark)}</div></div>'
    def b_list(s,dark):
        r=s.r; f=s.font('body'); fs=s.size(); m=r.choice(['• ','– ','- ','* ','n','a','✓ ','→ ','']); o=[]
        for i in range(r.randint(3,10)):
            q=f'{i+1}. ' if m=='n' else f'({chr(97+i)}) ' if m=='a' else m
            o.append(f'<div style="margin:{r.randint(0,4)}px 0 {r.randint(0,4)}px {r.randint(0,30)}px">{esc(q)}{s.inline(s.up(s.prose(r.randint(8,120)),f),dark)}</div>')
        return f'<div style="{s.st(f,fs)}">{"".join(o)}</div>'
    def b_sql(s,dark):
        r=s.r; f=s.font('mono' if r.random()<.75 else 'body'); g=lambda:re.sub(r'\W','',s.raw(40).split(' ')[0]).lower()[:12] or 'a'; o=[]
        for _ in range(r.randint(2,6)):
            o.append(r.choice([lambda:f'SELECT {g()}, COUNT(*) FROM {g()} WHERE {g()} = {r.randrange(999)} AND {g()} IS NOT NULL',lambda:f'[ {g().upper()} [ {g()} ] {{ ONLY | {g().upper()} }} ] [, ...]',lambda:f'INSERT INTO {g()} ({g()}, {g()}) VALUES (\'{g()}\', {r.randrange(99)});',lambda:f'export {g().upper()}_{g().upper()}="{g()}"',lambda:f'{g()}.{g()}({g()}[, {g()}][, options])',lambda:f'GROUP BY {g()} HAVING SUM({g()}) > {r.randrange(9999)} ORDER BY {g()} DESC LIMIT {r.randrange(100)}',lambda:f'#define {g().upper()}_{g().upper()} 0x{r.getrandbits(16):04X}',lambda:f'{g()}(?:{g()}|\\d+)*[a-z0-9_]+?$',lambda:f'{g().title()}{g().title()}<{g().title()}> {g()} = new {g().title()}{g().title()}();'])())
        return f'<div style="{s.st(f,s.size())}">'+''.join(f'<div>{esc(s.up(clean(l),f))}</div>' for l in o)+'</div>'
    def b_random(s,dark):
        r=s.r; f=s.font(r.choice(['body','mono',None])); return f'<div style="{s.st(f,s.size())}">'+''.join(f'<div>{esc(s.up(r.choice([s.rnd,s.num,s.url,s.rnd])(),f))}</div>' for _ in range(r.randint(3,9)))+'</div>'
    def b_kv(s,dark):
        r=s.r; f=s.font('body'); fs=s.size(); w=r.randint(200,420)
        return f'<div style="width:{w}px;{s.st(f,fs)}">'+''.join(f'<div style="display:flex;justify-content:space-between;border-bottom:{r.choice([0,1])}px dotted"><span>{esc(s.up(s.ui()[:24],f))}</span><span>{esc(s.num())}</span></div>' for _ in range(r.randint(3,10)))+'</div>'
    def page(s,scan=False):
        r=s.r; s.deco=r.choice([0,.01,.03,.06]); s.mono=s.font('mono')
        cols=r.choice([1,2,2,3,3]); W=r.randint(900,1400); gap=r.randint(16,40)
        if scan: bg,fg,dk='#ffffff','#%02x%02x%02x'%((r.randint(0,60),)*3),False; s.deco=min(s.deco,.01)
        else: bg,fg,dk=s.colors()
        B=[(s.b_article,5),(s.b_code,3),(s.b_table,2.5),(s.b_ui,3),(s.b_big,1.5),(s.b_hero,.8),(s.b_grad,1.5),(s.b_photo,.8),(s.b_list,2),(s.b_random,1.6),(s.b_kv,1.2),(s.b_sql,1.5)]
        if scan: B=[(s.b_article,6),(s.b_table,3),(s.b_big,1),(s.b_list,2),(s.b_random,2),(s.b_kv,2),(s.b_code,.5)]
        colh=[]
        for c in range(cols):
            o=[]
            for _ in range(r.randint(7,11)):
                f=r.choices([b[0] for b in B],[b[1] for b in B])[0]
                if not scan and r.random()<.3:
                    b2,f2,d2=s.colors(); o.append(f'<div style="background:{b2};color:{f2};padding:{r.randint(4,24)}px;margin:8px 0;border-radius:{r.choice([0,6,12])}px;{r.choice(["","border:1px solid rgba(127,127,127,.5);","box-shadow:0 2px 8px rgba(0,0,0,.3);"])}">{f(d2)}</div>')
                else: o.append(f'<div style="margin:{r.randint(2,18)}px 0">{f(dk)}</div>')
            colh.append(f'<div style="flex:{r.choice([1,1,2])};min-width:0;overflow:hidden">{"".join(o)}</div>')
        return f'<!doctype html><meta charset=utf-8><style>*{{box-sizing:border-box}}{"".join(s.css)}body{{margin:0;padding:{r.randint(4,30)}px;background:{bg};color:{fg};display:flex;gap:{gap}px;width:{W}px;font-size:14px}}</style><body>{"".join(colh)}',W
if __name__=='__main__':
    import sys; h,w=G(random.Random(int(sys.argv[1]))).page(); open('/tmp/p.html','w').write(h); print(len(h),w,len(TEST_FONTS))
