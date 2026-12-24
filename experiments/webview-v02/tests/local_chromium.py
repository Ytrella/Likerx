"""Desktop Chromium only, inert HTTPS fixture served by interception. NEVER opens TikTok."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
html=(base/'assets'/'selftest.html').read_text(); url='https://connect-probe.invalid/'
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN','/usr/bin/chromium'),headless=True)
 for js,storage_allowed in [(True,True),(True,False),(False,True)]:
  context=browser.new_context(java_script_enabled=js,has_touch=True,is_mobile=True,viewport={'width':390,'height':650})
  urls=[]
  def route(r):
   if r.request.url==url:r.fulfill(status=200,content_type='text/html',body=html)
   else:urls.append(r.request.url);r.abort()
  context.route('**/*',route)
  page=context.new_page()
  if not storage_allowed:page.add_init_script("Object.defineProperty(window,'localStorage',{get:()=>{throw new Error('test fixture blocked storage')}})")
  page.goto(url); btn=page.locator('#tap')
  if js:
   assert page.title()==('LXR2-1-0' if storage_allowed else 'LXR2-0-0')
   btn.tap();assert page.title()==('LXR2-1-1' if storage_allowed else 'LXR2-0-1');assert btn.get_attribute("class")=="ok"
  else:
   btn.tap();assert page.title()=="Контроль";assert 'пока не выполнен' in page.locator('#out').inner_text()
  assert not urls,urls
  print(f'PASS local HTML: JS={js} storage_allowed={storage_allowed}; tap tested; external requests=0')
  context.close()
 print('Desktop Chromium',browser.version);browser.close()
