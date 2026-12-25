"""python3 site/make.py   build/ + bench/results.json -> docs/ and README.md"""
import json,sys,html,math,shutil,os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
b,out='build','docs'; url=open(b+'/bookmark.txt').read(); S=json.load(open(b+'/size.json')); R=json.load(open('bench/results.json'))
E=[('inkworm','Inkworm','65 KB','nothing'),('indra','Indra Tiny 1.3','412 KB','14.8 MB'),('ppocr','PP-OCRv6 tiny','6.3 MB','14.8 MB'),('tesseract','Tesseract 5.3','4.1 MB','2.9 MB'),('tesseract2x','Tesseract 5.3, picture doubled','4.1 MB','2.9 MB')]
H=['Engine','Size','Needs also','Characters wrong','Lines perfect','Words found','Words right','Seconds each']
def rows(d): return [[n,a,c,*('%.1f%%'%(100*R[f'{d}/{k}'][m]) if m!='cer' else '%.2f%%'%(100*R[f'{d}/{k}'][m]) for m in ('cer','lines','recall','precision')),'%.1f'%R[f'{d}/{k}']['sec']] for k,n,a,c in E]
def md(d): 
    r=rows(d); return '\n'.join(['| '+' | '.join(H)+' |','|---|---:|---:|---:|---:|---:|---:|---:|']+['| '+' | '.join(('**'+x+'**') if i==0 and j==0 else x for j,x in enumerate(l))+' |' for i,l in enumerate(r)])
def ht(d): return '<div class="wide"><table><thead><tr>'+''.join(f'<th scope="col">{h}</th>' for h in H)+'</tr></thead><tbody>'+''.join('<tr%s>'%(' class="us"' if i==0 else '')+''.join(f'<td>{"<mark>"+x+"</mark>" if i==0 and j==0 else x}</td>' for j,x in enumerate(l))+'</tr>' for i,l in enumerate(rows(d)))+'</tbody></table></div>'
RES='<p class="text">On 114 screens of 59 real web pages, from sites kept out of training, Inkworm gets as many characters right as two neural engines that weigh 6 and 97 times as much, and makes less than a third of Tesseract’s mistakes. The two are still better at getting a whole line perfect, and they make up fewer words.</p>'+ht('web_test')+'<p class="note">“Needs also” is the WebAssembly runtime each would load in a browser. “Words right” is the share of an engine’s words that are really in the page; text inside images counts against all of them. All ran on the same two processor cores. Of the difference between the first three in characters, chance could explain all; of the difference in lines, it could not. On old scanned office forms, which it was not made for, Inkworm falls behind: '+'%.0f%% of words found, against %.0f%% for Indra, %.0f%% for PP-OCRv6 and %.0f%% for Tesseract.'%tuple(100*R['funsd/'+k]['recall'] for k in ('inkworm','indra','ppocr','tesseract2x'))+'</p>'
page=open('site/index.src.html').read(); start=url.index('"'+open(b+'/model.txt').read()[:40])+1 if os.path.exists(b+'/model.txt') else 0
bits=S['model_bits']; per=S['model']/bits; cuts=[]; pos=start; names=[]
for n,*v in S['sizes']:
    k='kernel' if n=='wasm' else 'tables' if n.startswith('tables') else None; t=sum(v[:2]) if k is None else v[0]
    if k is None: i=int(''.join(c for c in n.split()[0] if c.isdigit())); k='finder' if i<S['split'] else 'reader'
    pos+=t*per
    if cuts and cuts[-1][0]==k: cuts[-1][1]=pos
    else: cuts.append([k,pos])
W={'kernel':('the WebAssembly that multiplies matrices',(226,120,40)),'tables':('network shapes, accents and the style sheet',(236,196,40)),'finder':('the network that finds lines',(44,128,196)),'reader':('the network that reads them',(28,143,78)),'code':('the program and its buttons',(92,84,120))}
P=[dict(name=W['code'][0],to=start,rgb=W['code'][1])]+[dict(name=W[k][0],to=round(p),rgb=W[k][1]) for k,p in cuts]+[dict(name=W['code'][0],to=len(url)+1,rgb=W['code'][1])]
P[-2]['to']=start+S['model']; cnt={}; a=0
for p in P: cnt[p['name']]=cnt.get(p['name'],0)+min(p['to'],len(url))-a; a=p['to']
key=''.join(f'<li><i style="background:rgb{rgb}"></i>{n[0].upper()+n[1:]}, {cnt[n]:,}</li>' for n,rgb in [W[k] for k in ('finder','reader','kernel','tables','code')])
f={'CHARS':f'{len(url):,}','HREF':html.escape(url),'ROW':'512','KEY':key,'PARTS':json.dumps(P),'DETW':f"{S['finder_weights']:,}",'RECW':f"{S['reader_weights']:,}",'BPW':f"{S['bits_per_weight']:.1f}",'LIBK':f"{S['lib']/1000:.0f}",'REPO':'https://github.com/rayhandestian/inkworm','RESULTS':RES}
for k,v in f.items(): page=page.replace('{{'+k+'}}',v)
os.makedirs(out,exist_ok=True); open(out+'/index.html','w').write(page); shutil.copytree('site/fonts',out+'/fonts',dirs_exist_ok=True); shutil.copytree('site/pictures',out+'/pictures',dirs_exist_ok=True); shutil.copy(b+'/inkworm.js',out+'/inkworm.js'); shutil.copy(b+'/inkworm.js','inkworm.js'); shutil.copy(b+'/bookmark.txt','bookmark.txt');
rd=open('site/README.src.md').read()
g={**f,'TABLE':md('web_test'),'TABLE2':md('funsd'),'SCREENS':'114','SITES':'59','NACC':'133','PARTS':'\n'.join(f'| {n[0].upper()+n[1:]} | {cnt[n]:,} |' for n,_ in [W[k] for k in ('finder','reader','kernel','tables','code')])+f'\n| **all of it** | **{len(url):,}** |'}
for k,v in g.items(): rd=rd.replace('{{'+k+'}}',v)
assert '{{' not in rd; open('README.md','w').write(rd)
print(cnt)
