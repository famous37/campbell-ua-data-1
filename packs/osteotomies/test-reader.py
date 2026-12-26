from playwright.sync_api import sync_playwright
import sys,json
base=sys.argv[1].rstrip('/')+'/osteotomies/ao/'
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium' if __import__('os').path.exists('/usr/bin/chromium') else None,args=['--no-sandbox'])
 for w in (390,1280):
  p=browser.new_page(viewport={'width':w,'height':860},has_touch=w<600,is_mobile=w<600)
  p.set_default_timeout(45000); errors=[]; badresponses=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.on('response',lambda r:badresponses.append((r.status,r.url)) if r.status>=400 and 'osteotomies' in r.url else None)
  def check(n):
   p.wait_for_selector(f'#paper.surface-ready #pageSurface[data-pdf-page="{n}"]')
   p.wait_for_function(f'document.querySelector("#page").value==="{n}"&&!document.querySelector("#viewport").hasAttribute("aria-busy")')
   assert '722' in p.inner_text('#total')
  def goto(n):
   p.locator('#page').fill(str(n));p.locator('#page').press('Enter');check(n)
  p.goto(base+'#p=1');check(1);p.locator('#next').click();check(2)
  goto(6);assert 'Копірайт' in p.inner_text('#printed')
  goto(60);p.locator('#mark').click();assert p.get_attribute('#mark','aria-pressed')=='true'
  p.reload();check(60);assert p.get_attribute('#mark','aria-pressed')=='true'
  p.locator('#toc').click();p.locator('#panel[open]').wait_for()
  p.locator('#tabToc').click();p.locator('#search').fill('Від перекладача')
  hit=p.locator('#entries button:visible').filter(has_text='Від перекладача').first
  hit.wait_for();hit.click();check(2)
  p.locator('#toc').click();p.locator('#tabSearch').click();p.locator('#search').fill('медіялізація');p.locator('#search').press('Enter')
  p.wait_for_function("document.querySelector('#note').textContent.includes('Знайдено сторінок:')")
  assert p.locator('#entries button:visible').count()>0
  p.locator('#close').click();goto(60)
  p.locator('#viewSettingsOpen').click()
  if w<600:
   old=float(p.get_attribute('#pageSurface','data-pdf-scale'));p.locator('#plus').click();p.locator('#viewSettingsClose').click()
  else:
   p.locator('#viewSettingsClose').click();old=float(p.get_attribute('#pageSurface','data-pdf-scale'));p.locator('#plus').click()
  p.wait_for_function(f'Number(document.querySelector("#pageSurface").dataset.pdfScale)>{old}')
  p.locator('#full').click();p.wait_for_selector('body.reading');p.locator('#exitRead').click();p.wait_for_selector('body:not(.reading)')
  # Verify internal TOC hyperlink opens its exact target. Reset view to avoid an unreachable scroll position.
  p.goto(base+'#p=14');check(14)
  if p.locator('#links a').count()==0:
   manifest=p.evaluate("fetch('manifest.json').then(r=>r.json())")
   n=next(i+1 for i,x in enumerate(manifest['pages']) if x['links']>0)
   p.goto(base+'#p='+str(n));check(n)
  ln=p.locator('#links a[href^="#p="]').first;ln.wait_for(state='visible');target=int(ln.get_attribute('href').split('=')[-1])
  ln.click();check(target)
  for n in (47,63,68,381,572,690):
   p.goto(base+'#p='+str(n));check(n)
  p.goto(base+'#p=722');check(722);p.keyboard.press('Escape');p.locator('#prev').click();check(721)
  assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
  assert not errors,errors
  assert not badresponses,badresponses[:3]
  print('READER PASS',w,722,'TOC, active-link, search, bookmark persistence, zoom, fullscreen, navigation',flush=True)
  if len(sys.argv)>2:p.screenshot(path=sys.argv[2]+'/reader-'+str(w)+'.png')
  p.close()
 browser.close()

