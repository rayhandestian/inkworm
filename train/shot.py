import os,sys,random,json,time,base64,io
import numpy as np, cv2
from playwright.sync_api import sync_playwright
from pages import G
GT=open('gt.js').read()
def launch(p,rng):
    h=rng.choice(['none','none','slight','medium','full'])
    return p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=[f'--font-render-hinting={h}','--allow-file-access-from-files','--disable-gpu','--force-color-profile=srgb']+(['--disable-lcd-text'] if rng.random()<.6 else ['--enable-lcd-text']))
def render(br,rng,scan=False,testfonts=False,dpr=None):
    dpr=dpr or rng.choices([1,1.25,1.5,2,3],[.62,.08,.1,.17,.03])[0]
    h,W=G(rng,testfonts).page(scan)
    open(f'/tmp/pg{rng.id}.html','w').write(h)
    cx=br.new_context(viewport={'width':W,'height':900},device_scale_factor=dpr); pg=cx.new_page()
    try:
        pg.goto(f'file:///tmp/pg{rng.id}.html',wait_until='load',timeout=60000); pg.evaluate('document.fonts.ready'); pg.evaluate(GT)
        L=pg.evaluate('__gt()'); H=min(int(pg.evaluate('document.documentElement.scrollHeight')),int(16000/dpr),int(9e6/dpr/dpr/W)) 
        pg.set_viewport_size({'width':W,'height':H}); cd=cx.new_cdp_session(pg)
        s=cd.send('Page.captureScreenshot',{'format':'png','optimizeForSpeed':True,})
        im=cv2.imdecode(np.frombuffer(base64.b64decode(s['data']),np.uint8),1)
    finally: cx.close()
    dpr=im.shape[1]/W; out=[]
    for l in L:
        if l['y']+l['d']>H-2: continue
        out.append(dict(t=l['t'],x0=l['x0']*dpr,x1=l['x1']*dpr,y=l['y']*dpr,a=l['a']*dpr,d=l['d']*dpr,x=l['x']*dpr,bad=l['bad'],c=l['c'],w=[(p*dpr,q*dpr,t) for p,q,t in l['w']]))
    return im,out
if __name__=='__main__':
    rng=random.Random(int(sys.argv[1])); rng.id=sys.argv[1]
    with sync_playwright() as p:
        br=launch(p,rng)
        for k in range(3):
            t=time.time(); im,L=render(br,rng); print(im.shape,len(L),time.time()-t)
            v=im.copy()
            for l in L: cv2.rectangle(v,(int(l['x0']),int(l['y']-l['a'])),(int(l['x1']),int(l['y']+l['d'])),(0,0,255) if l['bad'] else (0,180,0),1)
            cv2.imwrite(f'/tmp/v{k}.png',v[:1400]); print([l['t'] for l in L[:12]])
