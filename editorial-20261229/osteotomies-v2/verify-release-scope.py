#!/usr/bin/env python3
"""Fail-closed isolated Osteotomies release verification. Local draft, no deploy invoked."""
import argparse,json,hashlib,pathlib,os,urllib.request,urllib.parse,concurrent.futures,time
P=pathlib.Path
SOURCE='4fafcd72e348026f2a31ff5d9aa121e1789228bab482c88cd016f2357e1d6d50';REV=SOURCE[:12]
PRE_SOURCE='5680bfaad7e2d5969b94d7878a13ed07c1afe0c9ac0d590c7b74663a04732ed5'
FULL='b539d1525b1023a7ec26fe199693d57135ac36b50c9ff29b67f339661f678bc6';BOOK='09e1ad6d83dbe6b6abb7d95ec186ea584ce1ff25a07eb8256b3621757f71ee90';OUT='2b3c10280bd122680c01e642d43b568688833de62d6bf93b06bfed08d4449ce1'
PRE_MEMBERS={'non-strobel-inventory-after.json':{'bytes':352260,'sha256':'edefe05869e92e5dd61e6b1f3315ec493e751dd4c3622a1b0737300aeafc19be'},'strobel-live-expected.json':{'bytes':263932,'sha256':'ca603e6dfe4b9b1b9a73bd90ce924fd0de49973850953bce1669768eb2797f69'}}
SITE='https://famous37.github.io/campbell-ua-data-1/'
def sha(p):
 with p.open('rb')as f:return {'bytes':p.stat().st_size,'sha256':hashlib.file_digest(f,'sha256').hexdigest()}
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def canon(x):return hashlib.sha256(enc(x)).hexdigest()
def dump(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(enc(x))
def load(p):return json.loads(p.read_bytes())
def total(x):return sum(v['bytes']for v in x.values())
def safe(s):
 p=pathlib.PurePosixPath(s);assert not p.is_absolute() and p.as_posix()==s and all(x not in ('.','..')for x in p.parts),s;return s
def inventory(root):
 result={}
 for dirpath,dirs,files in os.walk(root,followlinks=False):
  b=P(dirpath)
  assert all(not (b/d).is_symlink()for d in dirs)
  for f in files:
   p=b/f;assert p.is_file()and not p.is_symlink()
   result[safe(p.relative_to(root).as_posix())]=sha(p)
 return result
def split(z):return ({k:v for k,v in z.items()if k.startswith('osteotomies/')},{k:v for k,v in z.items()if not k.startswith('osteotomies/')})
def equal(a,b):
 err=[k for k in sorted(set(a)|set(b))if a.get(k)!=b.get(k)];assert not err,err[:100]
def prior(p):
 for n,v in PRE_MEMBERS.items():assert sha(p/n)==v,n
 a=load(p/'non-strobel-inventory-after.json');b=load(p/'strobel-live-expected.json');assert not set(a)&set(b)
 z={**a,**b};book,outside=split(z)
 assert (len(z),total(z),canon(z))==(4930,996549235,FULL)
 assert (len(book),total(book),canon(book))==(925,59771101,BOOK)
 assert (len(outside),total(outside),canon(outside))==(4005,936778134,OUT)
 return z,book,outside
def anchors(outside):
 paths={k for k in outside if k.endswith('/ao/manifest.json')or k=='ao/manifest.json'}
 for m in list(paths):
  prefix=m[:-len('ao/manifest.json')]
  paths.update(x for x in (prefix+'index.html',prefix+'ao/index.html',prefix+'ao/chunks.json',prefix+'assets-index.json',prefix+'ready.json',prefix+'ao/reader-native.js',prefix+'ao/chunk-engine.js',prefix+'ao/style.css',prefix+'ao/reader-v16/reader-native.js',prefix+'ao/reader-v16/chunk-engine.js',prefix+'ao/reader-v16/style.css',prefix+'ao/reader-v16/lookup.js',prefix+'ao/reader-v16/layout.json')if x in outside)
 paths.update(k for k in ('index.html','ready.json','robots.txt','_reader_pdfjs/build/pdf.mjs','_reader_pdfjs/build/pdf.worker.mjs')if k in outside)
 return {k:outside[k]for k in sorted(paths)}
def live(mapping):
 nonce=str(time.time_ns())
 def one(kv):
  rel,want=kv;u=SITE+urllib.parse.quote(safe(rel),safe='/')+'?osteotomy_check='+nonce;error=None
  for i in range(7):
   try:
    req=urllib.request.Request(u,headers={'Cache-Control':'no-cache','Accept-Encoding':'identity'})
    with urllib.request.urlopen(req,timeout=60)as r:
     assert r.geturl().startswith(SITE);digest=hashlib.sha256();n=0
     for b in iter(lambda:r.read(1024*1024),b''):digest.update(b);n+=len(b)
    got={'sha256':digest.hexdigest(),'bytes':n}
    if got==want:return rel,None
    error=str((got,want))
   except Exception as ex:error=repr(ex)
   time.sleep(min(25,2*(i+1)))
  return rel,error
 with concurrent.futures.ThreadPoolExecutor(max_workers=8)as e:bad={k:v for k,v in e.map(one,mapping.items())if v}
 assert not bad,bad
 print('PASS live exact bytes',len(mapping),flush=True)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['pre','post-build','post-live']);ap.add_argument('--dist',type=P,default=P('dist'));ap.add_argument('--audit',type=P,default=P('audit'));ap.add_argument('--prior-proof',type=P);ap.add_argument('--new-map',type=P);ap.add_argument('--new-map-sha');ap.add_argument('--new-size',type=int);ap.add_argument('--check-live',action='store_true');a=ap.parse_args()
 if a.stage=='pre':
  full,book,outside=prior(a.prior_proof);equal(inventory(a.dist),full)
  m=load(a.dist/'osteotomies/ao/manifest.json');i=load(a.dist/'osteotomies/assets-index.json')
  assert m['source_sha256']==i['source_sha256']==PRE_SOURCE and len(m['pages'])==i['pages']==722
  dump(a.audit/'outside-before.json',outside);dump(a.audit/'prior-book.json',book);samples=anchors(outside);dump(a.audit/'sibling-live-baseline.json',samples)
  if a.check_live:live({**samples,**{k:v for k,v in book.items()if k.endswith(('/ao/manifest.json','/ao/chunks.json','/assets-index.json'))}})
  print('PASS exact full prior site',len(full),total(full),flush=True)
 elif a.stage=='post-build':
  full=inventory(a.dist);book,outside=split(full);baseline=load(a.audit/'outside-before.json');equal(outside,baseline);assert len(outside)==4005 and total(outside)==936778134 and canon(outside)==OUT
  want=load(a.new_map);assert canon(want)==a.new_map_sha and total(want)==a.new_size;equal(book,want)
  r=a.dist/'osteotomies';m=load(r/'ao/manifest.json');c=load(r/'ao/chunks.json');i=load(r/'assets-index.json');ready=load(r/'ready.json')
  assert m['source_sha256']==c['source_sha256']==i['source_sha256']==ready['source_sha256']==SOURCE
  assert len(m['pages'])==c['pages']==i['pages']==ready['pages']==723 and len(m['toc'])==i['bookmarks']==ready['bookmarks']==144
  assert sum(x['links']for x in m['pages'])==i['internal_links']==i['links']==ready['links']==618
  assert len(c['chunks'])==23 and [n for x in c['chunks']for n in range(x['first'],x['last']+1)]==list(range(1,724))
  for q in c['chunks']:
   url=urllib.parse.urlsplit(q['url']);assert urllib.parse.parse_qs(url.query).get('rev')==[REV]
   expected=book['osteotomies/chunks/'+str(q['first']).zfill(5)+'.pdf'];assert expected=={'bytes':q['bytes'],'sha256':q['sha256']}
  assert total(full)<1_000_000_000
  dump(a.audit/'osteotomies-live-expected.json',book);dump(a.audit/'outside-after.json',outside);dump(a.audit/'size-after.json',{'files':len(full),'total':total(full),'book':total(book),'outside':total(outside),'full_sha256':canon(full),'book_sha256':canon(book)})
  print('PASS isolated exact replacement',len(book),total(book),'outside',len(outside),total(full),flush=True)
 else:
  want=load(a.audit/'osteotomies-live-expected.json');samples=load(a.audit/'sibling-live-baseline.json');report=load(a.audit/'size-after.json');assert canon(want)==report['book_sha256']and report['total']<1_000_000_000
  assert not set(want)&set(samples);live({**want,**samples})
if __name__=='__main__':main()
