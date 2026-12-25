import json,glob,os,cv2
"""python funsd.py folder   turns the test half of FUNSD (guillaumejaume.github.io/FUNSD) into data/funsd"""
import sys
R=sys.argv[1]; os.makedirs('data/funsd',exist_ok=True); n=0
for f in sorted(glob.glob(R+'/annotations/*.json')):
    j=json.load(open(f,encoding='utf-8')); b=os.path.basename(f)[:-5]; im=cv2.imread(R+'/images/'+b+'.png'); L=[]
    for s in j['form']:
        for w in s['words']:
            t=w['text'].strip(); x0,y0,x1,y1=w['box']
            if t: L.append(dict(t=t,x0=x0,x1=x1,y=y1,a=y1-y0,d=0,x=0,bad=0))
    cv2.imwrite(f'data/funsd/{b}.png',im); json.dump(dict(url='funsd',L=L),open(f'data/funsd/{b}.json','w')); n+=len(L)
print(n,im.shape)
