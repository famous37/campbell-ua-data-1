#!/usr/bin/env python3
"""Fail-closed verification of Burn-only Pages release; never writes into dist."""
import argparse, concurrent.futures, hashlib, json, os, pathlib, sys, time, urllib.parse, urllib.request
OLD='c07d06d7daf929e2fc84991e42e962d84cc790d2779e326d687a5c3ae23b6e2c'
NEW='6b5718fa8780112d207bcf81c040bb3634122c89878799cbb8e84ad8c9b5b86b'
SITE='https://famous37.github.io/campbell-ua-data-1/'
PRIOR_ARTIFACT_ID=17962704018
PRIOR_RUN_ID=52077643106
PRIOR_ARTIFACT_SHA='9cd93fa595b234967917269685ce4e450619f1120459f63ab63b62f77e232dfb'
PRIOR_HEAD='1ddbb77d74a4e5c85809e128a0fcdb603defdf76'
def inventory_sha(z):return hashlib.sha256(json.dumps(z,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def load(p):return json.loads(p.read_bytes())
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')))
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return {'bytes':p.stat().st_size,'sha256':h.hexdigest()}
def inside(base,rel):
 p=base/rel
 assert p.resolve().is_relative_to(base.resolve()) and not p.is_symlink() and p.is_file(),rel
 return p
def inventory(dist,include='other'):
 output={}
 for root,dirs,files in os.walk(dist,followlinks=False):
  root=pathlib.Path(root)
  for d in dirs:assert not (root/d).is_symlink(),str(root/d)
  for name in files:
   p=root/name;rel=p.relative_to(dist).as_posix()
   assert not p.is_symlink() and p.is_file(),rel
   if include=='all' or (include=='other' and not rel.startswith('burn/')) or (include=='book' and rel.startswith('burn/')):output[rel]=digest(p)
 assert output, 'missing dist inventory'
 return output
def baseline_samples(dist,inventory):
 # Every sibling manifest, associated entry HTML, chunk config, asset index, ready document.
 paths={r for r in inventory if r.endswith('/ao/manifest.json') or r=='ao/manifest.json'}
 assert paths, 'missing sibling readers in preceding artifact'
 for m in list(paths):
  book=m[:-len('ao/manifest.json')]
  paths.update(r for r in [book+'index.html',book+'ao/index.html',book+'ao/chunks.json',book+'assets-index.json',book+'ready.json'] if r in inventory)
 return {r:inventory[r] for r in sorted(paths)}
def check_local(dist,expected):
 for rel,wanted in expected.items():assert digest(inside(dist,rel))==wanted,rel
def check_live(expected,attempts=5):
 # Cache bust every verification batch. Reject redirects away from designated HTTPS Pages origin.
 nonce=str(time.time_ns())
 def one(item):
  rel,wanted=item;url=SITE+urllib.parse.quote(rel,safe='/')+'?burn_verify='+nonce
  error=None
  for n in range(attempts):
   try:
    request=urllib.request.Request(url,headers={'User-Agent':'Burn-release-verifier/1','Cache-Control':'no-cache','Accept-Encoding':'identity'})
    with urllib.request.urlopen(request,timeout=45) as r:
     assert r.geturl().startswith(SITE),r.geturl()
     h=hashlib.sha256();size=0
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
 a=argparse.ArgumentParser();a.add_argument('stage',choices=['pre','post-build','post-live']);a.add_argument('--dist',type=pathlib.Path,default=pathlib.Path('dist'));a.add_argument('--audit',type=pathlib.Path,default=pathlib.Path('audit'));a.add_argument('--baseline',type=pathlib.Path);n=a.parse_args()
 dist=n.dist.resolve();audit=n.audit.resolve()
 if n.stage=='pre':
  assert n.baseline,'required pinned previous live hashes'
  prior=load(n.baseline);pins={x['path']:{k:x[k]for k in ('bytes','sha256')}for x in prior}
  check_local(dist,pins)
  old=load(dist/'burn/ao/manifest.json');old_index=load(dist/'burn/assets-index.json');old_chunks=load(dist/'burn/ao/chunks.json')
  assert old['source_sha256']==old_index['source_sha256']==OLD and len(old['pages'])==old_index['pages']==old_chunks['pages']==491
  assert len(old['toc'])==old_index['bookmarks']==71 and old_index['links']==sum(p['links'] for p in old['pages'])==2420 and old_index['internal_links']==2419
  assert len(old_chunks['chunks'])==21 and len(old_index['files'])==767
  assert not (dist/'burn/ready.json').exists() and not (dist/'burn/manifest.json').exists()
  old_expected={'burn/'+x['path']:{k:x[k]for k in ('bytes','sha256')}for x in old_index['files']}
  assert len(old_expected)==767
  old_expected['burn/assets-index.json']=digest(dist/'burn/assets-index.json')
  check_local(dist,old_expected)
  full=inventory(dist,include='all');I={k:v for k,v in full.items() if not k.startswith('burn/')};book_before={k:v for k,v in full.items() if k.startswith('burn/')}
  assert len(full)==len(I)+len(book_before) and len(I)>0 and len(book_before)>=768
  assert all(book_before.get(k)==v for k,v in old_expected.items())
  samples=baseline_samples(dist,I)
  # The workflow obtains precisely the immutable artifact above, verified by API metadata.
  # No independent prior scope proof exists. Pin the complete inventory of the extracted actual artifact now.
  dump(audit/'previous-scope-proof-match.json',{'all_files':len(full),'all_sha256':inventory_sha(full),'non_burn_files':len(I),'non_burn_sha256':inventory_sha(I),'burn_files':len(book_before),'burn_sha256':inventory_sha(book_before),'source_artifact':PRIOR_ARTIFACT_ID,'run_id':PRIOR_RUN_ID,'source_artifact_sha256':PRIOR_ARTIFACT_SHA,'source_head':PRIOR_HEAD})
  dump(audit/'burn-inventory-before.json',book_before)
  dump(audit/'non-burn-inventory-before.json',I);dump(audit/'sibling-live-baseline.json',samples)
  old_burn=sum(p.stat().st_size for p in (dist/'burn').rglob('*') if p.is_file())
  dump(audit/'size-before.json',{'non_burn':sum(x['bytes'] for x in I.values()),'burn':old_burn})
  check_live({**samples,**pins})
  print('PASS pre: all pinned live baseline,',len(I),'non-Burn files snapshotted',flush=True)
 elif n.stage=='post-build':
  I=load(audit/'non-burn-inventory-before.json');now=inventory(dist)
  changed=[r for r in sorted(set(I)|set(now)) if I.get(r)!=now.get(r)]
  assert not changed,changed
  book=dist/'burn';index=load(book/'assets-index.json');m=load(book/'ao/manifest.json');c=load(book/'ao/chunks.json');ready=load(book/'ready.json')
  assert index['source_sha256']==m['source_sha256']==ready['source_sha256']==NEW and ready['pages']==index['pages']==len(m['pages'])==c['pages']==495
  assert ready['bookmarks']==index['bookmarks']==len(m['toc'])==73 and ready['links']==index['links']==sum(p['links'] for p in m['pages'])==2474 and index['internal_links']==2473
  assert len(c['chunks'])==len(ready['chunks'])==21 and [k for x in c['chunks'] for k in range(x['first'],x['last']+1)]==list(range(1,496))
  assert all(all(x[k]==z[k] for k in ('first','last','bytes')) for x,z in zip(c['chunks'],ready['chunks']))
  rev=NEW[:12]
  assert all(urllib.parse.parse_qs(urllib.parse.urlsplit(x['url']).query).get('rev')==[rev]for x in c['chunks'])
  assert all(urllib.parse.parse_qs(urllib.parse.urlsplit(x['src']).query).get('rev')==[rev]for x in m['searchChunks'])
  assert len(index['files'])==773 and len(m['searchChunks'])==21
  expected={}
  for x in index['files']:
   rel='burn/'+x['path'];assert rel not in expected
   expected[rel]={k:x[k]for k in ('bytes','sha256')}
  expected['burn/assets-index.json']=digest(book/'assets-index.json')
  check_local(dist,expected)
  # Preserve and verify all earlier ancillary paths not covered by the runtime index.
  old_book=load(audit/'burn-inventory-before.json')
  for rel,old in old_book.items():
   if rel not in expected:assert digest(inside(dist,rel))==old,rel
  for p in book.rglob('*'):
   if p.is_file():
    rel=p.relative_to(dist).as_posix()
    if rel not in expected:expected[rel]=digest(p)
  dump(audit/'burn-live-expected.json',expected)
  dump(audit/'non-burn-inventory-after.json',now)
  size_before=load(audit/'size-before.json')
  size_after={'non_burn':sum(x['bytes'] for x in now.values()),'burn':sum(x['bytes'] for x in expected.values())}
  assert size_before['non_burn']==size_after['non_burn']
  actual_burn=sum(p.stat().st_size for p in book.rglob('*') if p.is_file())
  assert actual_burn==size_after['burn']
  # Relative guard: no growth outside the explicitly verified Burn tree.
  dump(audit/'size-after.json',size_after)
  print('Site byte delta confined to Burn:',size_after['burn']-size_before['burn'],flush=True)
  print('PASS post-build: all',len(now),'non-Burn files pixel-byte unchanged; exact Burn files',len(expected),flush=True)
 else:
  samples=load(audit/'sibling-live-baseline.json');expected=load(audit/'burn-live-expected.json')
  assert samples and len(expected)>=774 and all(k.startswith('burn/') for k in expected)
  assert not set(samples)&set(expected)
  check_live({**samples,**expected},attempts=8)
  print('PASS published all Burn files and',len(samples),'unchanged sibling resources, in data-1',flush=True)
if __name__=='__main__':main()
