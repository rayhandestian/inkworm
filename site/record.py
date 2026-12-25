"""python3 site/record.py   films the page being used -> docs/inkworm.gif, docs/card.png"""
import os,subprocess,sys,shutil
from playwright.sync_api import sync_playwright
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); D='/tmp/film'; shutil.rmtree(D,ignore_errors=True); os.makedirs(D); W,H=1120,700; n=0
ST='()=>{const h=[...document.documentElement.children].find(e=>e.shadowRoot);return h?h.shadowRoot.querySelector(".b span").textContent:"gone"}'
srv=subprocess.Popen([sys.executable,'-m','http.server','8811','--bind','127.0.0.1','-d','docs'],stderr=subprocess.DEVNULL)
try:
  with sync_playwright() as p:
    br=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--disable-gpu','--hide-scrollbars']); cx=br.new_context(viewport={'width':W,'height':H},permissions=['clipboard-read','clipboard-write']); pg=cx.new_page()
    pg.goto('http://127.0.0.1:8811/index.html'); pg.wait_for_timeout(900); pg.screenshot(path='docs/card.png')
    # a pointer for the film only
    pg.evaluate("""()=>{const c=document.createElement('div');c.id='ptr';c.style.cssText='position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;width:26px;height:32px;filter:drop-shadow(0 1px 2px #0006)';c.innerHTML='<svg width=26 height=32 viewBox="0 0 26 32"><path d="M3 2v23l6-5 4 9 4-2-4-9h8z" fill="#fff" stroke="#111" stroke-width="2"/></svg>';document.body.append(c);const f=e=>{c.style.transform=`translate(${e.clientX-3}px,${e.clientY-2}px)`};addEventListener('mousemove',f,true);addEventListener('mouseup',f,true)}""")
    x,y=560,600; pg.mouse.move(x,y)
    def shot(k=1):
        global n
        f=f'{D}/{n:04d}.png'; pg.screenshot(path=f); n+=1
        for _ in range(k-1): shutil.copy(f,f'{D}/{n:04d}.png'); n+=1
    def go(X,Y,k=9):
        global x,y
        for i in range(1,k+1): t=i/k; t=t*t*(3-2*t); pg.mouse.move(x+(X-x)*t,y+(Y-y)*t); shot()
        x,y=X,Y
    def ready():
        for _ in range(400):
            shot()
            if 'Select' in pg.evaluate(ST): return
    shot(8); r=pg.evaluate("(()=>{const r=ribbon.getBoundingClientRect();return [r.x+r.width/2,r.y+250]})()"); go(*r); shot(3); pg.mouse.click(*r); pg.wait_for_timeout(300); shot(5)
    s=pg.evaluate("(()=>{const r=say.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()"); go(s[0]+330,s[1]+90); shot(4); pg.mouse.click(x,y); ready(); pg.wait_for_timeout(500); shot(5)
    L=pg.evaluate("(()=>{const h=[...document.documentElement.children].find(e=>e.shadowRoot);return [...h.shadowRoot.querySelectorAll('.l')].map(e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})})()"); L.sort(key=lambda q:q[1])
    a,b=L[0],L[-1]; go(a[0]+3,a[1]+a[3]*.6); pg.mouse.down(); go(b[0]+b[2]-3,b[1]+b[3]*.6,12); pg.mouse.up(); shot(14)
    pg.keyboard.press('Escape'); pg.evaluate("getSelection().removeAllRanges()")
    pg.evaluate("document.documentElement.style.scrollBehavior='auto'"); top=pg.evaluate("document.getElementById('film').getBoundingClientRect().top+scrollY-60")
    for i in range(1,11): t=i/10; t=t*t*(3-2*t); pg.evaluate(f'scrollTo(0,{top*t})'); shot()
    pg.wait_for_timeout(2600); shot(3); pg.evaluate("location.href=ribbon.href"); pg.wait_for_timeout(700); shot(4)
    v=pg.evaluate("(()=>{const r=film.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()"); go(v[0]+430,v[1]+200); shot(3); pg.mouse.click(x,y); ready(); pg.wait_for_timeout(500); shot(6)
    b=pg.evaluate("(()=>{const h=[...document.documentElement.children].find(e=>e.shadowRoot),r=[...h.shadowRoot.querySelectorAll('button')].find(b=>b.textContent=='Copy all').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()"); go(*b); shot(2); pg.mouse.click(*b); pg.wait_for_timeout(120); shot(8)
    t=pg.evaluate('navigator.clipboard.readText()')
    pg.evaluate("""t=>{const d=document.createElement('div');d.style.cssText='position:fixed;right:28px;top:40px;width:560px;height:560px;z-index:2147483646;background:#fff;border:1px solid #c9d3c7;box-shadow:0 18px 50px #0005;border-radius:6px;font:15px/1.5 Literata';d.innerHTML='<div style="padding:10px 16px;border-bottom:1px solid #c9d3c7">Pasted into a text editor</div>';const p=document.createElement('pre');p.style.cssText='background:none;margin:0;padding:12px 16px;font:13px/1.55 JBM;white-space:pre;overflow:hidden';p.textContent=t;d.append(p);document.body.append(d)}""",t); shot(30); print(t)
    br.close()
finally: srv.kill()
subprocess.run(f'ffmpeg -y -loglevel error -framerate 10 -i {D}/%04d.png -vf "scale=900:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" docs/inkworm.gif',shell=True,check=True); print(n,'frames',os.path.getsize('docs/inkworm.gif')/1e6,'MB')
