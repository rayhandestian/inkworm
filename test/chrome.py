"""Every way a picture can reach Inkworm, in a real Chrome. Needs: pip install playwright"""
import subprocess,time,sys,os
from playwright.sync_api import sync_playwright
from urllib.parse import unquote
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT); A=[subprocess.Popen([sys.executable,'test/serve.py',p]) for p in ('8801','8803')]; time.sleep(.7)
src=unquote(open('bookmark.txt').read()[11:])
ST='()=>{const h=[...document.documentElement.children].find(e=>e.shadowRoot);return h?h.shadowRoot.querySelector(".b span").textContent:"gone"}'
TX="()=>{const h=[...document.documentElement.children].find(e=>e.shadowRoot);return [...h.shadowRoot.querySelectorAll('.l')].map(e=>e.textContent.trim())}"
def wait(pg):
    for _ in range(900):
        m=pg.evaluate(ST)
        if 'Select' in m or 'locks' in m or 'No text' in m or 'Not allowed' in m: return m
        pg.wait_for_timeout(100)
    return 'timeout '+m
try:
  with sync_playwright() as p:
    br=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--disable-gpu','--auto-select-tab-capture-source-by-title=inkworm-test','--auto-accept-this-tab-capture']); cx=br.new_context(viewport={'width':1040,'height':900},permissions=['clipboard-read','clipboard-write']); pg=cx.new_page(); pg.on('pageerror',lambda e:print('PAGEERROR',e))
    pg.goto('http://127.0.0.1:8801/test/all.html'); pg.evaluate('vid.currentTime=7.8'); pg.wait_for_timeout(500); pg.evaluate(src)
    btn=lambda t:pg.evaluate("t=>{const h=[...document.documentElement.children].find(e=>e.shadowRoot);const b=[...h.shadowRoot.querySelectorAll('button')].find(b=>b.textContent==t);const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2,r.width]}",t)
    for n,x,y in (('same',250,150),('cors',770,150),('vid',770,400),('bg',250,700),('svg',770,650),('cv',770,780),('lock',250,450)):
        pg.mouse.move(x,y); pg.mouse.click(x,y); m=wait(pg); t=pg.evaluate(TX); print('%-5s'%n,m,'|',len(t),t[:4])
        if n!='lock': bx=btn('Another'); pg.mouse.click(*bx[:2]); pg.wait_for_timeout(60)
    try:
        b=btn('Read it off the screen'); pg.mouse.click(*b[:2]); pg.wait_for_timeout(1500); m=wait(pg); print('screen',m,pg.evaluate(TX)[:4]); pg.screenshot(path='/tmp/w1.png')
        b=btn('Another'); pg.mouse.click(*b[:2]); b=btn('Whole tab'); pg.mouse.click(*b[:2]); pg.wait_for_timeout(1500); m=wait(pg); t=pg.evaluate(TX); print('tab',m,len(t),t[:5]); pg.screenshot(path='/tmp/w2.png')
    except Exception as e: print('capture',repr(e)[:300])
    # paste a picture
    pg.keyboard.press('Escape'); print('after escape:',pg.evaluate(ST)); pg.evaluate(src)
    pg.evaluate("""async()=>{const b=await(await fetch('/test/error.png')).blob();const d=new DataTransfer;d.items.add(new File([b],'a.png',{type:'image/png'}));dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true}))}"""); pg.wait_for_timeout(300); print('paste',wait(pg),pg.evaluate(TX)[:3]); pg.screenshot(path='/tmp/w3.png')
    b=btn('Copy all'); pg.mouse.click(*b[:2]); pg.wait_for_timeout(200); print('clipboard:',repr(pg.evaluate('navigator.clipboard.readText()'))[:400])
    pg.evaluate(src); print('second click closes:',pg.evaluate(ST))
    # a page that forbids nearly everything
    pg.goto('http://127.0.0.1:8801/test/csp.html'); same=pg.evaluate('s=>{const a=document.createElement("a");a.href=s;return a.href===s}',open('bookmark.txt').read()); print('address kept as it is:',same)
    pg.evaluate(src); pg.mouse.move(300,300); pg.mouse.click(300,300); print('strict',wait(pg),pg.evaluate(TX)[2:4])
finally: [a.kill() for a in A]
