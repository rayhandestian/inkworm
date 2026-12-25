"""Saves the bookmark in a real Firefox, reads it back and runs it. Needs: pip install marionette_driver"""
import sys,time,os,subprocess,json,html
from marionette_driver.marionette import Marionette
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B=os.environ.get('FIREFOX','/usr/bin/firefox'); url=open(ROOT+'/bookmark.txt').read(); prof='/tmp/ffprof'; subprocess.run(['rm','-rf',prof]); os.makedirs(prof)
srv=subprocess.Popen([sys.executable,'test/serve.py','8805'],cwd=ROOT)
def start():
    m=Marionette(bin=B,headless=True,profile=prof,app_args=['--headless'],port=2828,startup_timeout=120); m.start_session(); m.timeout.script=200; return m
m=start(); print(m.session_capabilities.get('browserVersion'))
INS="""const [u,resolve]=arguments;const {PlacesUtils}=ChromeUtils.importESModule('resource://gre/modules/PlacesUtils.sys.mjs');(async()=>{try{const b=await PlacesUtils.bookmarks.insert({parentGuid:PlacesUtils.bookmarks.toolbarGuid,title:'inkworm',url:u});const f=await PlacesUtils.bookmarks.fetch(b.guid);resolve([b.guid,f.url.href.length,f.url.href===u])}catch(e){resolve('ERR '+String(e).slice(0,60))}})()"""
with m.using_context('chrome'):
    print('saved, read back:',m.execute_async_script(INS,script_args=[url],sandbox='system'),'sent',len(url))
    for n in (65535,65536,65537): print(n,'characters:',m.execute_async_script(INS,script_args=[url+' '*(n-len(url)-1)+';'],sandbox='system'))
m.navigate('http://127.0.0.1:8805/test/%s'%(sys.argv[1] if len(sys.argv)>1 else 'all.html'))
# run it the way a bookmark does: load the address in the page with the user's authority
with m.using_context('chrome'):
    print('run:',m.execute_script("""const u=arguments[0];const w=Services.wm.getMostRecentWindow('navigator:browser');try{w.openTrustedLinkIn(u,'current',{allowInheritPrincipal:true,allowPopups:true});return 'ok'}catch(e){return 'ERR '+String(e).slice(0,80)}""",script_args=[url],sandbox='system'))
ST='''const h=[...document.documentElement.children].find(e=>e.shadowRoot);return h?h.shadowRoot.querySelector(".b span").textContent:"gone"'''
time.sleep(4); print(m.execute_script(ST))
m.execute_script('''const i=document.querySelector('img'),r=i.getBoundingClientRect(),o={bubbles:true,cancelable:true,composed:true,clientX:r.x+200,clientY:r.y+100};i.dispatchEvent(new MouseEvent('mousemove',o));i.dispatchEvent(new MouseEvent('click',o))'''); t=time.time()
for _ in range(400):
    s=m.execute_script(ST)
    if 'Select' in s or 'locks' in s or 'No text' in s: break
    time.sleep(.25)
print(s,round(time.time()-t,1),'s',m.execute_script('''const h=[...document.documentElement.children].find(e=>e.shadowRoot);return [...h.shadowRoot.querySelectorAll('.l')].map(e=>e.textContent.trim()).slice(0,8)'''))
open('/tmp/ff.png','wb').write(m.screenshot(format='binary',full=False)); m.quit(); srv.kill()
