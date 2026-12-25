"""python bench/spread.py   how much the scores depend on which sites were picked: 95% intervals, resampling whole sites"""
import json,glob,os,sys,random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from score import *
random.seed(1); names=('inkworm','indra','ppocr','tesseract'); P={}
for f in sorted(glob.glob('data/web_test/*.json')):
    j=json.load(open(f)); b=os.path.basename(f)
    for n in names:
        d=f'out/{n}/web_test/{b}'
        P.setdefault(j['url'],{}).setdefault(n,Counter()).update(score_page(j['L'],[w[:5] for w in json.load(open(d))]))
S=list(P); R={}
def stat(s,n):
    T=Counter(); [T.update(P[u][n]) for u in s]; return 100*T['e']/T['n'],100*T['ex']/T['nl'],100*T['m']/T['g']
B=[[random.choice(S) for _ in S] for _ in range(2000)]
for n in names:
    v=[stat(b,n) for b in B]; q=lambda k:[round(sorted(x[k] for x in v)[i],2) for i in (50,1949)]; R[n]=dict(point=[round(x,2) for x in stat(S,n)],cer=q(0),exact=q(1),recall=q(2)); print(n,R[n])
for n in ('indra','ppocr','tesseract'):
    for k,what in enumerate(('characters wrong','lines perfect','words found')):
        d=sorted(stat(b,'inkworm')[k]-stat(b,n)[k] for b in B); print('inkworm minus',n,what,round(d[50],2),'to',round(d[1949],2))
