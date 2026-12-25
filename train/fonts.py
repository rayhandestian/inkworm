import os,re,json,glob,sys
import freetype as ft, numpy as np
from fontTools.ttLib import TTFont
from charset import CHARS,ASCII
sys.stderr=open(os.devnull,'w')
def ink(face,c):
    face.load_char(c,ft.FT_LOAD_RENDER); b=face.glyph.bitmap
    if not b.width: return None,0,0
    return np.array(b.buffer,np.uint8).reshape(b.rows,b.pitch)[:,:b.width],face.glyph.bitmap_top,b.rows
out=[];bad=0
skip=re.compile(r'barcode|redacted|emoji|icons|symbols|adlam|dingbat|flow|blokk|puzzle|wavefont|linefont|jsmath|musical|egyptian|cuneiform|tapestry|qr|kablammo|nabla|sixtyfour|workbench|bungee (inline|outline|shade|hairline|spice)|rubik [a-z0-9]+ ?[a-z]*$',re.I)
for meta in glob.glob('gfonts/*/*/METADATA.pb'):
    m=open(meta,encoding='utf-8').read(); d=os.path.dirname(meta)
    name=re.search(r'^name: "(.*?)"',m,re.M).group(1)
    cat=re.findall(r'^category: "(.*?)"',m,re.M); cat=cat[0] if cat else '?'
    if 'subsets: "latin"' not in m: continue
    if skip.search(name) and name not in('Rubik','Rubik Mono One'): bad+=1; continue
    files=re.findall(r'style: "(.*?)"\s+weight: (\d+)\s+filename: "(.*?)"',m)
    vf='registry_default_overrides' in m or 'axes {' in m
    fl=[]
    for st,w,fn in files:
        p=os.path.join(d,fn)
        if os.path.exists(p): fl.append((p,st,int(w)))
    if not fl: continue
    p0=min(fl,key=lambda f:(f[1]!='normal',abs(f[2]-400)))[0]
    try:
        t=TTFont(p0,lazy=True); cm=t.getBestCmap(); 
        if any(ord(c) not in cm for c in ASCII): bad+=1; continue
        cov=sum(ord(c) in cm for c in CHARS)/len(CHARS)
        f=ft.Face(p0); f.set_pixel_sizes(0,64)
        same=0;n=0
        for a in 'abdefghijlmnqrtuy':
            A,ta,ha=ink(f,a);B,tb,hb=ink(f,a.upper()); n+=1
            if A is None or B is None: continue
            import cv2
            x=cv2.resize(A,(32,32),interpolation=cv2.INTER_AREA).astype(float);y=cv2.resize(B,(32,32),interpolation=cv2.INTER_AREA).astype(float)
            c=np.corrcoef(x.ravel(),y.ravel())[0,1]
            if c>.93: same+= 1 if abs(ha-hb)<=3 else .5
        r=same/n
        _,xt,xh=ink(f,'x');_,ht,hh=ink(f,'H')
        out.append(dict(name=name,cat=cat,files=fl,var='axes {' in m,cov=round(cov,3),caseless=round(r,2),xr=round(xt/64,3),cap=round(ht/64,3)))
    except Exception as e: bad+=1
json.dump(out,open('fonts.json','w'))
import collections
print(len(out),bad,collections.Counter(o['cat'] for o in out)); print('caseless',[o['name'] for o in out if o['caseless']>.35][:400:8]); print(sum(o['caseless']>.35 for o in out),sum(o['cov']>.97 for o in out))
