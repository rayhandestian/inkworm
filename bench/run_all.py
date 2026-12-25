"""python bench/run_all.py   every engine over the same pictures; writes bench/results.json and the tables"""
import json,os,sys,subprocess,glob,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from score import *
MODEL=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../model/model.json'); RUN=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../src/run.js')
def inkworm(d,nowasm=False):
    fs=sorted(glob.glob(f'data/{d}/*.png')); o=f'out/inkworm/{d}'; t=time.time()
    r=subprocess.run(['node','--max-old-space-size=6000',RUN,MODEL,o,*fs],capture_output=True,text=True,env={**os.environ,**({'NOWASM':'1'} if nowasm else {})}); print(r.stdout.strip(),r.stderr[-300:])
    ms=[float(x) for x in re.findall(r'([\d.]+) ms',r.stdout)]
    return (lambda p:[w[:5] for w in json.load(open(o+'/'+os.path.basename(p)[:-3]+'json'))]),sum(ms)/1000
if __name__=='__main__':
    R=json.load(open('bench/results.json')) if os.path.exists('bench/results.json') else {}
    for d in sys.argv[1].split(','):
        for n in sys.argv[2].split(','):
            if n=='inkworm': f,sec=inkworm(d); r,_=run(n,f,d,save=False); r['sec']=sec
            else: r,_=run(n,{'indra':indra,'ppocr':lambda:rapid('tiny'),'tesseract':tesseract,'tesseract2x':lambda:tesseract(2)}[n](),d)
            R[f'{d}/{n}']=r; os.makedirs('bench',exist_ok=True); json.dump(R,open('bench/results.json','w'),indent=1)
