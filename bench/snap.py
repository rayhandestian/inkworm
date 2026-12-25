import json,os,sys,base64,random,time,re
from playwright.sync_api import sync_playwright
from sites import DEV,TEST
GT=open(os.path.dirname(os.path.abspath(__file__))+'/../train/gt.js').read()
def snap(name,urls,seed):
    os.makedirs(f'data/web_{name}',exist_ok=True); rng=random.Random(seed); done=0
    with sync_playwright() as p:
        br=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),proxy=dict(server=os.environ['HTTPS_PROXY']) if os.environ.get('HTTPS_PROXY') else None,args=['--disable-gpu','--force-color-profile=srgb'])
        for i,u in enumerate(urls):
            dpr=[1,1,2,1,1.25][i%5]; dark=i%4==3; w,h=[(1366,768),(1280,900),(1440,900),(1024,768)][i%4]
            cx=br.new_context(viewport={'width':w,'height':h},device_scale_factor=dpr,color_scheme='dark' if dark else 'light',locale='en-US'); pg=cx.new_page()
            try:
                r=pg.goto(u,wait_until='domcontentloaded',timeout=30000)
                if r.status>=400: print('HTTP',r.status,u); continue
                try: pg.wait_for_load_state('networkidle',timeout=6000)
                except Exception: pass
                pg.evaluate(GT); H=pg.evaluate('document.documentElement.scrollHeight')
                for k,sy in enumerate([0,min(max(0,H-h),int(h*rng.uniform(1,3)))]):
                    if k and sy<h*.5: continue
                    pg.evaluate(f'scrollTo(0,{sy})'); pg.wait_for_timeout(500)
                    L=pg.evaluate('__gt({check:true})'); sX,sY=pg.evaluate('[scrollX,scrollY]')
                    L=[l for l in L if l['y']-sY-l['a']>=0 and l['y']-sY+l['d']<=h and l['x0']>=0 and l['x1']<=w]
                    png=pg.screenshot(); f=f'data/web_{name}/{i:03d}_{k}'
                    open(f+'.png','wb').write(png)
                    json.dump(dict(url=u,dpr=dpr,w=w,h=h,L=[dict(t=l['t'],x0=l['x0']*dpr,x1=l['x1']*dpr,y=(l['y']-sY)*dpr,a=l['a']*dpr,d=l['d']*dpr,x=l['x']*dpr,bad=l['bad'],w=[[a*dpr,b*dpr,t] for a,b,t in l['w']]) for l in L]),open(f+'.json','w'),ensure_ascii=False); done+=1
            except Exception as e: print('ERR',u,repr(e)[:100].replace('\n',' '))
            finally: cx.close()
        br.close()
    print(name,done)
snap('dev',DEV,1); snap('test',TEST,2)
