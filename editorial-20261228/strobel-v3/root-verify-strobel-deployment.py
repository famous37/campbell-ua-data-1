#!/usr/bin/env python3
"""Fail-closed exact scope verifier for owner-approved Strobel-only browser publication."""
import argparse, concurrent.futures, gzip, hashlib, json, os, pathlib, time, urllib.parse, urllib.request
P=pathlib.Path
SITE='https://famous37.github.io/campbell-ua-data-1/'
APPROVED='2ea4f79b9aed10560336f72685ad48b9ff43a3d035f93271e38ad05510887be2'
PRE_SOURCE='1f71f581087ef870a89c6bc4cd28a55a432cf39ac169cf207fc0f05ed9fe3d40'
PRE_FULL='1026030fe8dca1b3c9d4536d19c711f0300604f7f1217ffc985f05b8f382a2a3'
PRE_BOOK='8f4f2e0b7ba03dc3c6014b35d9b34e6073fb06b9619573c91c8654e9977089a9'
PRE_OUTSIDE='edefe05869e92e5dd61e6b1f3315ec493e751dd4c3622a1b0737300aeafc19be'
PRE_MEMBERS={'non-trauma-inventory-after.json':{'bytes':519451,'sha256':'a4f72e472b4d90633edeb646948e9a7725d437ba7c670c130b5f7d43be56b41d'},'trauma-live-expected.json':{'bytes':90479,'sha256':'52136b266cfb510b0815caeeb2c419a206a01cc6e8d3c7ad6cffa975e65f6a9e'}}
def digest(p):
 with p.open('rb') as f:return {'bytes':p.stat().st_size,'sha256':hashlib.file_digest(f,'sha256').hexdigest()}
def canon(z):return hashlib.sha256(json.dumps(z,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def load(p):
 data=p.read_bytes();return json.loads(gzip.decompress(data) if data[:2]==b"\x1f\x8b" else data)
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')))
def safe(rel):
 p=pathlib.PurePosixPath(rel);assert not p.is_absolute() and len(p.parts)>0 and all(q not in ('.','..') for q in p.parts) and p.as_posix()==rel,rel
 return rel
def inv(root):
 out={}
 for d,ds,fs in os.walk(root,followlinks=False):
  d=P(d)
  for n in ds:assert not (d/n).is_symlink(),d/n
  for n in fs:
   f=d/n;r=safe(f.relative_to(root).as_posix());assert f.is_file() and not f.is_symlink(),f
   out[r]=digest(f)
 assert out
 return out
def match(a,b):
 issues=[k for k in sorted(set(a)|set(b)) if a.get(k)!=b.get(k)]
 assert not issues,issues[:100]
def split(full):
 return ({k:v for k,v in full.items()if k.startswith('strobel/')},{k:v for k,v in full.items()if not k.startswith('strobel/')})
def check_prior(proof):
 for name,pin in PRE_MEMBERS.items():assert digest(proof/name)==pin,name
 a,b=load(proof/'non-trauma-inventory-after.json'),load(proof/'trauma-live-expected.json')
 assert len(a)==4146 and len(b)==732 and not(set(a)&set(b))
 assert all(not x.startswith('trauma/') for x in a) and all(x.startswith('trauma/') for x in b)
 full={**a,**b};book,outside=split(full)
 assert len(full)==4878 and canon(full)==PRE_FULL and sum(v['bytes']for v in full.values())==1002612401
 assert len(book)==2067 and canon(book)==PRE_BOOK and sum(v['bytes']for v in book.values())==96568708
 assert len(outside)==2811 and canon(outside)==PRE_OUTSIDE and sum(v['bytes']for v in outside.values())==906043693
 return full,book,outside
def anchor_samples(I):
 paths={x for x in I if x.endswith('/ao/manifest.json') or x=='ao/manifest.json'}
 for m in list(paths):
  book=m[:-len('ao/manifest.json')]
  paths.update(x for x in (book+'index.html',book+'ao/index.html',book+'ao/chunks.json',book+'assets-index.json',book+'ready.json',book+'ao/reader-native.js',book+'ao/chunk-engine.js',book+'ao/style.css')if x in I)
 paths.update(x for x in ('index.html','ready.json','robots.txt','_reader_pdfjs/build/pdf.mjs','_reader_pdfjs/build/pdf.min.mjs','_reader_pdfjs/build/pdf.worker.mjs','_reader_pdfjs/build/pdf.worker.min.mjs')if x in I)
 paths.update(k for k in ['_reader_pdfjs/build/pdf.min.mjs', '_reader_pdfjs/build/pdf.mjs', '_reader_pdfjs/build/pdf.worker.min.mjs', '_reader_pdfjs/build/pdf.worker.mjs', '_reader_pdfjs/wasm/openjpeg.wasm', '_reader_pdfjs/wasm/qcms_bg.wasm', 'burn/ao/chunk-engine.js', 'burn/ao/chunks.json', 'burn/ao/index.html', 'burn/ao/manifest.json', 'burn/ao/reader-native.js', 'burn/ao/style.css', 'burn/assets-index.json', 'burn/index.html', 'burn/ready.json', 'index.html', 'osteotomies/ao/chunk-engine.js', 'osteotomies/ao/chunks.json', 'osteotomies/ao/index.html', 'osteotomies/ao/manifest.json', 'osteotomies/ao/reader-native.js', 'osteotomies/ao/style.css', 'osteotomies/assets-index.json', 'osteotomies/index.html', 'ready.json', 'robots.txt', 'trauma/ao/chunk-engine.js', 'trauma/ao/chunks.json', 'trauma/ao/index.html', 'trauma/ao/manifest.json', 'trauma/ao/reader-native.js', 'trauma/ao/reader-v16/layout.json', 'trauma/ao/reader-v16/lookup.js', 'trauma/ao/reader-v16/reader-native.js', 'trauma/ao/style.css', 'trauma/assets-index.json', 'trauma/index.html', 'trauma/ready.json'] if k in I)
 return {k:I[k]for k in sorted(paths)}
def live(I,attempts=6):
 nonce=str(time.time_ns())
 def one(item):
  rel,expect=item;url=SITE+urllib.parse.quote(safe(rel),safe='/')+'?strobel_verify='+nonce;error=None
  for n in range(attempts):
   try:
    req=urllib.request.Request(url,headers={'User-Agent':'Strobel-release-verifier/1','Cache-Control':'no-cache','Accept-Encoding':'identity'})
    with urllib.request.urlopen(req,timeout=45) as r:
     assert r.geturl().startswith(SITE),r.geturl();h=hashlib.sha256();size=0
     for c in iter(lambda:r.read(1024*1024),b''):h.update(c);size+=len(c)
    if {'bytes':size,'sha256':h.hexdigest()}==expect:return rel,None
    error=f'{size}/{h.hexdigest()} expected {expect}'
   except Exception as e:error=type(e).__name__+' '+str(e)
   time.sleep(min(25,2*(n+1)))
  return rel,error
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as e:bad={k:v for k,v in e.map(one,I.items()) if v}
 assert not bad,json.dumps(bad,ensure_ascii=False)[:5000]
 print('PASS actual public bytes',len(I),flush=True)
def main():
 a=argparse.ArgumentParser();a.add_argument('stage',choices=['pre','post-build','post-live']);a.add_argument('--dist',type=P,default=P('dist'));a.add_argument('--audit',type=P,default=P('audit'));a.add_argument('--prior-proof',type=P);a.add_argument('--new-book-map',type=P);a.add_argument('--new-book-sha');a.add_argument('--new-book-size',type=int);n=a.parse_args()
 dist=n.dist.resolve();audit=n.audit.resolve()
 if n.stage=='pre':
  full,book,outside=check_prior(n.prior_proof);match(inv(dist),full)
  m=load(dist/'strobel/ao/manifest.json');idx=load(dist/'strobel/assets-index.json');assert m['source_sha256']==idx['source_sha256']==PRE_SOURCE and len(m['pages'])==idx['pages']==1079
  samples=anchor_samples(outside);bookpins={k:book[k]for k in ('strobel/ao/manifest.json','strobel/ao/index.html','strobel/ao/chunks.json','strobel/assets-index.json')if k in book}
  dump(audit/'prior-scope-exact.json',{'full_files':len(full),'full_sha256':canon(full),'full_bytes':sum(v['bytes']for v in full.values()),'book_files':len(book),'book_sha256':canon(book),'outside_files':len(outside),'outside_sha256':canon(outside),'prior_run':52277534829,'prior_head':'b47c7b407f345ba0d47468c3351babdb257e9561','prior_artifact':18041944908,'prior_scope':18042926526})
  dump(audit/'non-strobel-inventory-before.json',outside);dump(audit/'strobel-inventory-before.json',book);dump(audit/'sibling-live-baseline.json',samples)
  live({**samples,**bookpins})
  print('PASS full exact prior site',len(full),flush=True)
 elif n.stage=='post-build':
  baseline=load(audit/'non-strobel-inventory-before.json');full=inv(dist);book,outside=split(full)
  assert len(outside)==2811 and canon(outside)==PRE_OUTSIDE;match(baseline,outside)
  wanted=load(n.new_book_map);assert canon(wanted)==n.new_book_sha;match(book,wanted)
  assert all(k.startswith('strobel/') for k in wanted)
  m=load(dist/'strobel/ao/manifest.json');c=load(dist/'strobel/ao/chunks.json');idx=load(dist/'strobel/assets-index.json');r=load(dist/'strobel/ready.json')
  assert m['source_sha256']==idx['source_sha256']==r['source_sha256']==APPROVED
  assert len(m['pages'])==idx['pages']==r['pages']==c['pages']==1085
  assert len(m['toc'])==idx['bookmarks']==r['bookmarks']==582
  assert sum(x['links']for x in m['pages'])==idx['links']==r['links']==11630
  assert len(c['chunks'])==46 and [i for x in c['chunks']for i in range(x['first'],x['last']+1)]==list(range(1,1086))
  assert all(urllib.parse.parse_qs(urllib.parse.urlsplit(x['url']).query).get('rev')==[APPROVED[:12]] for x in c['chunks'])
  total=sum(v['bytes']for v in full.values());bb=sum(v['bytes']for v in book.values())
  assert bb==n.new_book_size and total<1_000_000_000,(bb,total)
  dump(audit/'strobel-live-expected.json',book);dump(audit/'non-strobel-inventory-after.json',outside)
  dump(audit/'size-after.json',{'book':bb,'outside':sum(v['bytes']for v in outside.values()),'total':total,'files':len(full),'full_sha256':canon(full),'book_sha256':canon(book)})
  print('PASS exact book',len(book),bb,'all 2811 siblings exact, site',total,flush=True)
 else:
  expected=load(audit/'strobel-live-expected.json');size=load(audit/'size-after.json');samples=load(audit/'sibling-live-baseline.json')
  assert canon(expected)==size['book_sha256'] and size['total']<1_000_000_000
  assert not(set(expected)&set(samples))
  live({**samples,**expected},attempts=8)
  print('PASS published exact all',len(expected),'Strobel assets and',len(samples),'sibling anchors; prior/post sibling inventory exact',flush=True)
if __name__=='__main__':main()
