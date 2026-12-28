#!/usr/bin/env python3
"""Fail-closed verification of Emergency Trauma-only Pages release (v18). Never changes dist."""
import argparse, concurrent.futures, hashlib, json, os, pathlib, sys, time, urllib.parse, urllib.request
OLD='c53673f3490aec63b0873704c29db69187e3420bee55b39aff782b045dd79bc5'
NEW='aef19cd69130ce98fd498e297545873ccf6327bbb97161109a5cb6a736552b32'
NEW_INDEX_SHA='de65eb14e313a84058f8d4ca15d8851b87536880061274cb45afe14828b46b8e'
NEW_BOOK_INVENTORY_SHA='52136b266cfb510b0815caeeb2c419a206a01cc6e8d3c7ad6cffa975e65f6a9e'
NEW_BOOK_BYTES=83047983
SITE='https://famous37.github.io/campbell-ua-data-1/'
PRIOR_RUN_ID=52261213960
PRIOR_HEAD='b64b8f2e585cdd6b7869d1cca4e204a8a847b95b'
PRIOR_ARTIFACT_ID=18036595574
PRIOR_ARTIFACT_SHA='1482cb124660ec86571dc974266902268885385aa7263b0f9dcd29110fa671d6'
PRIOR_PROOF_ID=18036611137
PRIOR_PROOF_SHA='76d0e971039b3e87a04c0617425abceba788804f95f6fe666fed1caf51642294'
PRIOR_INVENTORY_SHA='853a425c5b4fe6e8065a07fcff3a1ad878522290ff7c11620d1adfc8d1450b9d'
PRIOR_TRAUMA_SHA='d3bf86313948293827901228358e8f0c00122986e2090e5135a265eaae77ec8f'
PRIOR_NON_TRAUMA_SHA='a4f72e472b4d90633edeb646948e9a7725d437ba7c670c130b5f7d43be56b41d'
PRIOR_PROOF_MEMBERS={
 'non-burn-inventory-after.json':{'bytes':513423,'sha256':'8bfb70b14c09f5fe2e51ab12b7980c745f3843c4b160acc89853eb9321af5a67'},
 'burn-live-expected.json':{'bytes':94669,'sha256':'a882111ad9ec7ca44c699930e6d506c4bc4b3a5bff32409638271c4da41dc9e0'},
}
def inventory_sha(z):return hashlib.sha256(json.dumps(z,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')))
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return {'bytes':p.stat().st_size,'sha256':h.hexdigest()}
def safe_rel(rel):
 q=pathlib.PurePosixPath(rel)
 assert not q.is_absolute() and len(q.parts)>0 and all(p not in ('.','..') for p in q.parts) and q.as_posix()==rel,rel
 return rel
def inside(base,rel):
 p=base/safe_rel(rel)
 assert p.resolve().is_relative_to(base.resolve()) and not p.is_symlink() and p.is_file(),rel
 return p
def inventory(dist):
 output={}
 for root,dirs,files in os.walk(dist,followlinks=False):
  root=pathlib.Path(root)
  for d in dirs:assert not (root/d).is_symlink(),str(root/d)
  for name in files:
   p=root/name;rel=p.relative_to(dist).as_posix();safe_rel(rel)
   assert not p.is_symlink() and p.is_file(),rel
   output[rel]=digest(p)
 assert output,'missing dist inventory'
 return output
def prior_scope(proof):
 # Compare actual prior build's independently recorded post-build scope inventory against the restored archive.
 # The CI workflow pins both API artifact IDs/digests, sizes, names, run and head SHA, and these proof-member byte streams.
 for member,wanted in PRIOR_PROOF_MEMBERS.items():
  assert digest(inside(proof,member))==wanted,member
 nonburn=load(proof/'non-burn-inventory-after.json');burn=load(proof/'burn-live-expected.json')
 assert len(nonburn)==4089 and len(burn)==774
 assert not (set(nonburn)&set(burn))
 assert all(not k.startswith('burn/') for k in nonburn) and all(k.startswith('burn/') for k in burn)
 full={**nonburn,**burn}
 assert len(full)==4863 and inventory_sha(full)==PRIOR_INVENTORY_SHA
 trauma={k:v for k,v in full.items() if k.startswith('trauma/')}
 other={k:v for k,v in full.items() if not k.startswith('trauma/')}
 assert len(trauma)==717 and inventory_sha(trauma)==PRIOR_TRAUMA_SHA
 assert len(other)==4146 and inventory_sha(other)==PRIOR_NON_TRAUMA_SHA
 return full,trauma,other
def baseline_samples(I):
 # All sibling reader entry manifests, HTML, chunk config, optional index / ready, renderer and style.
 # Also exact root landing / ready / robots and the core public PDF.js vendor assets where present.
 paths={r for r in I if r.endswith('/ao/manifest.json') or r=='ao/manifest.json'}
 assert paths, 'missing sibling readers in preceding artifact'
 for m in list(paths):
  book=m[:-len('ao/manifest.json')]
  paths.update(r for r in (book+'index.html',book+'ao/index.html',book+'ao/chunks.json',book+'assets-index.json',book+'ready.json',book+'ao/reader-native.js',book+'ao/chunk-engine.js',book+'ao/style.css') if r in I)
 paths.update(r for r in ('index.html','ready.json','robots.txt','_reader_pdfjs/build/pdf.mjs','_reader_pdfjs/build/pdf.min.mjs','_reader_pdfjs/build/pdf.worker.mjs','_reader_pdfjs/build/pdf.worker.min.mjs') if r in I)
 return {r:I[r] for r in sorted(paths)}
def check_local(dist,expected):
 for rel,wanted in expected.items():assert digest(inside(dist,rel))==wanted,rel
def check_live(expected,attempts=5):
 # Cache-bust every verification batch; reject any redirect away from designated HTTPS Pages origin.
 nonce=str(time.time_ns())
 def one(item):
  rel,wanted=item;url=SITE+urllib.parse.quote(safe_rel(rel),safe='/')+'?trauma_verify='+nonce;error=None
  for n in range(attempts):
   try:
    request=urllib.request.Request(url,headers={'User-Agent':'Emergency-Trauma-release-verifier/1','Cache-Control':'no-cache','Accept-Encoding':'identity'})
    with urllib.request.urlopen(request,timeout=45) as r:
     assert r.geturl().startswith(SITE),r.geturl();h=hashlib.sha256();size=0
     for part in iter(lambda:r.read(1024*1024),b''):h.update(part);size+=len(part)
    if {'bytes':size,'sha256':h.hexdigest()}==wanted:return rel,None
    error=f'Digest or size mismatch {size}/{h.hexdigest()}'
   except Exception as e:error=type(e).__name__+' '+str(e)
   time.sleep(min(25,2*(n+1)))
  return rel,error
 with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:bad={p:e for p,e in ex.map(one,expected.items()) if e}
 assert not bad,json.dumps(bad,ensure_ascii=False)
 print('PASS live exact',len(expected),'resources',flush=True)
def main():
 a=argparse.ArgumentParser();a.add_argument('stage',choices=['pre','post-build','post-live']);a.add_argument('--dist',type=pathlib.Path,default=pathlib.Path('dist'));a.add_argument('--audit',type=pathlib.Path,default=pathlib.Path('audit'));a.add_argument('--baseline',type=pathlib.Path);a.add_argument('--prior-proof',type=pathlib.Path);n=a.parse_args()
 dist=n.dist.resolve();audit=n.audit.resolve()
 if n.stage=='pre':
  assert n.baseline and n.prior_proof,'required pinned prior live hashes and actual preceding scope proof'
  prior=load(n.baseline);pins={x['path']:{k:x[k]for k in ('bytes','sha256')}for x in prior}
  assert len(pins)==len(prior)==8
  prior_full,book_before,I=prior_scope(n.prior_proof.resolve())
  assert all(prior_full.get(k)==v for k,v in pins.items()),'pinned live trauma baseline mismatch'
  check_local(dist,pins)
  old=load(dist/'trauma/ao/manifest.json');old_index=load(dist/'trauma/assets-index.json');old_chunks=load(dist/'trauma/ao/chunks.json')
  assert old['source_sha256']==old_index['source_sha256']==OLD and len(old['pages'])==old_index['pages']==old_chunks['pages']==386
  assert len(old['toc'])==old_index['bookmarks']==38 and old_index['links']==sum(p['links'] for p in old['pages'])==2178 and old_index['internal_links']==2168
  assert len(old_chunks['chunks'])==17 and len(old_index['files'])==716
  assert not (dist/'trauma/ready.json').exists() and not (dist/'trauma/manifest.json').exists()
  old_expected={'trauma/'+safe_rel(x['path']):{k:x[k]for k in ('bytes','sha256')}for x in old_index['files']}
  assert len(old_expected)==716
  old_expected['trauma/assets-index.json']=digest(dist/'trauma/assets-index.json')
  assert old_expected==book_before,'old trauma index != exact preceding live proof'
  full=inventory(dist)
  changed=[r for r in sorted(set(full)|set(prior_full)) if full.get(r)!=prior_full.get(r)]
  assert not changed,changed[:100]
  samples=baseline_samples(I)
  dump(audit/'previous-scope-proof-match.json',{'all_files':len(full),'all_sha256':inventory_sha(full),'non_trauma_files':len(I),'non_trauma_sha256':inventory_sha(I),'trauma_files':len(book_before),'trauma_sha256':inventory_sha(book_before),'source_artifact':PRIOR_ARTIFACT_ID,'run_id':PRIOR_RUN_ID,'source_artifact_sha256':PRIOR_ARTIFACT_SHA,'source_head':PRIOR_HEAD,'scope_artifact':PRIOR_PROOF_ID,'scope_artifact_sha256':PRIOR_PROOF_SHA,'scope_members':PRIOR_PROOF_MEMBERS})
  dump(audit/'trauma-inventory-before.json',book_before)
  dump(audit/'non-trauma-inventory-before.json',I);dump(audit/'sibling-live-baseline.json',samples)
  dump(audit/'size-before.json',{'non_trauma':sum(x['bytes'] for x in I.values()),'trauma':sum(x['bytes'] for x in book_before.values())})
  check_live({**samples,**pins})
  print('PASS pre: archived Pages entire exact prior scope proof',len(full),'files;',len(I),'non-Trauma byte paths pinned,',len(book_before),'Trauma files',flush=True)
 elif n.stage=='post-build':
  I=load(audit/'non-trauma-inventory-before.json');full=inventory(dist);now={k:v for k,v in full.items() if not k.startswith('trauma/')}
  changed=[r for r in sorted(set(I)|set(now)) if I.get(r)!=now.get(r)]
  assert len(I)==len(now)==4146 and inventory_sha(now)==PRIOR_NON_TRAUMA_SHA and not changed,changed
  book=dist/'trauma';index=load(book/'assets-index.json');m=load(book/'ao/manifest.json');c=load(book/'ao/chunks.json');ready=load(book/'ready.json')
  assert index['source_sha256']==m['source_sha256']==ready['source_sha256']==NEW and ready['pages']==index['pages']==len(m['pages'])==c['pages']==391
  assert ready['bookmarks']==index['bookmarks']==len(m['toc'])==41 and ready['links']==index['links']==sum(p['links'] for p in m['pages'])==2199 and index['internal_links']==2176
  assert len(c['chunks'])==len(ready['chunks'])==17 and [k for x in c['chunks'] for k in range(x['first'],x['last']+1)]==list(range(1,392))
  assert all(all(x[k]==z[k] for k in ('first','last','bytes')) for x,z in zip(c['chunks'],ready['chunks']))
  rev=NEW[:12]
  assert all(urllib.parse.parse_qs(urllib.parse.urlsplit(x['url']).query).get('rev')==[rev]for x in c['chunks'])
  assert all(urllib.parse.parse_qs(urllib.parse.urlsplit(x['src']).query).get('rev')==[rev]for x in m['searchChunks'])
  assert len(index['files'])==731 and len(m['searchChunks'])==17
  assert digest(book/'assets-index.json')=={'bytes':90515,'sha256':NEW_INDEX_SHA}
  expected={}
  for x in index['files']:
   rel='trauma/'+safe_rel(x['path']);assert rel not in expected and rel!='trauma/assets-index.json'
   expected[rel]={k:x[k]for k in ('bytes','sha256')}
  expected['trauma/assets-index.json']=digest(book/'assets-index.json')
  check_local(dist,expected)
  # Every old ancillary path not in runtime index must remain byte-identical; no unknown added files are allowed.
  old_book=load(audit/'trauma-inventory-before.json')
  for rel,old in old_book.items():
   if rel not in expected:assert digest(inside(dist,rel))==old,rel;expected[rel]=old
  assert len(expected)==732 and inventory_sha(expected)==NEW_BOOK_INVENTORY_SHA
  assert {k:v for k,v in full.items() if k.startswith('trauma/')}==expected
  dump(audit/'trauma-live-expected.json',expected);dump(audit/'non-trauma-inventory-after.json',now)
  size_before=load(audit/'size-before.json')
  size_after={'non_trauma':sum(x['bytes'] for x in now.values()),'trauma':sum(x['bytes'] for x in expected.values())}
  assert size_before['non_trauma']==size_after['non_trauma']
  assert size_after['trauma']==NEW_BOOK_BYTES
  assert sum(p.stat().st_size for p in book.rglob('*') if p.is_file())==size_after['trauma']
  dump(audit/'size-after.json',size_after)
  print('Site byte delta confined to Trauma:',size_after['trauma']-size_before['trauma'],flush=True)
  print('PASS post-build: all',len(now),'non-Trauma byte paths unchanged;',len(expected),'exact Trauma files',flush=True)
 else:
  samples=load(audit/'sibling-live-baseline.json');expected=load(audit/'trauma-live-expected.json')
  assert samples and len(expected)==732 and inventory_sha(expected)==NEW_BOOK_INVENTORY_SHA and all(k.startswith('trauma/') for k in expected)
  assert not (set(samples)&set(expected))
  check_live({**samples,**expected},attempts=8)
  print('PASS published all',len(expected),'Trauma files and',len(samples),'unchanged sibling resources, on data-1',flush=True)
if __name__=='__main__':main()
