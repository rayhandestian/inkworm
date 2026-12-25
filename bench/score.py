"""Run OCR engines over screenshot folders and score them the same way."""
import json,glob,sys,re,time,unicodedata,os,cv2,numpy as np
from collections import Counter
def edit(a,b):
    if a==b: return 0
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1): q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]
SUB={'‘':"'",'’':"'",'`':"'",'´':"'",'“':'"','”':'"','„':'"','«':'"','»':'"','–':'-','—':'-','−':'-','…':'...','\u00a0':' ','‐':'-','‑':'-','×':'x','º':'°'}
def N(s): 
    s=unicodedata.normalize('NFC',s); s=''.join(SUB.get(c,c) for c in s); s=re.sub('[•·●▪◦\u200b]','',s); return re.sub(r'\s+',' ',s).strip()
def words_from_line(t,x0,y0,x1,y1):
    t=t.strip(); n=max(1,len(t)); out=[]
    for m in re.finditer(r'\S+',t): out.append((m.group(),x0+(x1-x0)*m.start()/n,y0,x0+(x1-x0)*m.end()/n,y1))
    return out
def score_page(G,W):
    """G: truth lines, W: OCR words (text,x0,y0,x1,y1)"""
    used=set(); e=n=0; hit=tot=0; gw=Counter(); ow=Counter(); ign=Counter(); exact=0; nl=0
    for l in G:
        y0,y1=l['y']-l['a'],l['y']+l['d']; t=N(l['t'])
        if not t: continue
        if l['bad'] or l['a']+l['d']<8: ign.update(t.split()); continue
        gw.update(t.split())
        ws=[(w[1],k) for k,w in enumerate(W) if l['x0']-6<=(w[1]+w[3])/2<=l['x1']+6 and y0-2<=(w[2]+w[4])/2<=y1+2]; ws.sort()
        o=N(' '.join(W[k][0] for _,k in ws)); used.update(k for _,k in ws)
        d=min(edit(t,o),len(t)); e+=d; n+=len(t); nl+=1; exact+=d==0
    for w in W: ow.update(N(w[0]).split())
    m=sum((gw&ow).values()); rest=ow-gw; ig=sum((rest&ign).values())
    return dict(e=e,n=n,m=m,g=sum(gw.values()),o=sum(ow.values())-ig,ex=exact,nl=nl)
def tesseract(scale=1,psm=3,lang='eng'):
    import subprocess,csv,io
    def f(path):
        p=path
        if scale!=1: im=cv2.imread(path); p='/tmp/_t.png'; cv2.imwrite(p,cv2.resize(im,None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC))
        o=subprocess.run(['tesseract',p,'-','--psm',str(psm),'-l',lang,'tsv'],capture_output=True,text=True).stdout.split('\n')[1:]; W=[]
        for r in o:
            c=r.split('\t')
            if len(c)==12 and c[11].strip() and float(c[10])>=0: x,y,w,h=[int(v)/scale for v in c[6:10]]; W.append((c[11],x,y,x+w,y+h))
        return W
    return f
def rapid(ver='tiny'):
    from rapidocr import RapidOCR,OCRVersion,ModelType
    e=RapidOCR(params={'Det.ocr_version':OCRVersion.PPOCRV6,'Rec.ocr_version':OCRVersion.PPOCRV6,'Det.model_type':getattr(ModelType,ver.upper()),'Rec.model_type':getattr(ModelType,ver.upper()),'Global.use_cls':False,'Global.max_side_len':4000,'Global.text_score':0.3})
    def f(path):
        r=e(path); W=[]
        if r.boxes is None: return W
        for b,t in zip(r.boxes,r.txts): W+=words_from_line(t,b[:,0].min(),b[:,1].min(),b[:,0].max(),b[:,1].max())
        return W
    return f
def indra():
    import indra_ocr
    c=indra_ocr.load(variant='tiny')
    def f(path):
        W=[]
        for _,p in c.convert(path,rotation=0):
            for l in p.lines: W+=words_from_line(l.text,*l.box)
        return W
    return f
def run(name,f,d,save=True,lim=None):
    T=Counter(); t0=time.time(); fs=sorted(glob.glob(f'data/{d}/*.json'))[:lim]; per=[]
    for p in fs:
        j=json.load(open(p)); W=f(p[:-4]+'png'); s=score_page(j['L'],W); T.update(s); per.append((p,s))
        if save: os.makedirs(f'out/{name}/{d}',exist_ok=True); json.dump(W,open(f'out/{name}/{d}/{os.path.basename(p)}','w'),ensure_ascii=False,default=float)
    r=dict(name=name,data=d,cer=T['e']/T['n'],lines=T['ex']/T['nl'],recall=T['m']/T['g'],precision=T['m']/max(1,T['o']),sec=(time.time()-t0)/len(fs),pages=len(fs)); r['f1']=2*r['recall']*r['precision']/(r['recall']+r['precision']+1e-9)
    print(f"{name:22s} {d:9s} CER {r['cer']*100:6.2f}%  lines exact {r['lines']*100:5.1f}%  words recall {r['recall']*100:5.1f}% precision {r['precision']*100:5.1f}% F1 {r['f1']*100:5.1f}  {r['sec']:.2f}s/page",flush=True); return r,per
if __name__=='__main__':
    for n in sys.argv[2:]: run(n,eval(n),sys.argv[1])
