import json, hashlib, zipfile, shutil, html
from pathlib import Path
root=Path('dist')
target=root/'strobel'
assert not target.exists()
with zipfile.ZipFile('strobel-native.zip') as z:
    for n in z.namelist():
        p=Path(n)
        assert p.parts[0]=='strobel' and not p.is_absolute() and '..' not in p.parts
    z.extractall(root)
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
idx=json.loads((target/'assets-index.json').read_text())
assert (idx['source_sha256'],idx['pages'],idx['bookmarks'],idx['internal_links'])==('5814ecb4e014774bf9999a6ccb7df23265adbacad9f433a283b2a80310150c67',1079,576,4238)
for f in idx['files']:
    p=target/f['path']; assert p.stat().st_size==f['bytes'] and digest(p)==f['sha256'],p
template=root/'burn'/'ao'; ao=target/'ao'
chunks=json.loads((ao/'chunks.json').read_text())
chunks['assets']=json.loads((template/'chunks.json').read_text())['assets']
assert chunks['pages']==1079 and chunks['chunks'][0]['first']==1 and chunks['chunks'][-1]['last']==1079
dump(ao/'chunks.json',chunks)
title='Посібник з артроскопічної хірургії'
old='Кольоровий атлас реконструктивної хірургії опіків'
h=(template/'index.html').read_text().replace(old,title).replace('max="491"','max="1079"').replace('burn-722-20261224','strobel-722-20261225').replace('burn-','strobel-')
assert title in h and old not in h and 'max="1079"' in h
(ao/'index.html').write_text(h)
core=(template/'reader-native.js').read_text().replace('burn-','strobel-').replace('m.pages.length!==491','m.pages.length!==1079').replace(old,title)
assert 'length!==491' not in core and 'burn-ao-reader' not in core
(ao/'reader-native.js').write_text(core)
for f in ['chunk-engine.js','style.css']: shutil.copy2(template/f,ao/f)
(target/'index.html').write_text('<!doctype html><html lang="uk"><meta charset="utf-8"><meta name="robots" content="noindex,nofollow"><title>'+title+'</title><script>const u=new URL("ao/",location.href);u.search=location.search;u.hash=location.hash;location.replace(u.href)</script><a href="ao/">Відкрити читалку</a></html>')
(target/'robots.txt').write_text('User-agent: *\nDisallow: /\n')
idx['files']=[dict(path=str(p.relative_to(target)),bytes=p.stat().st_size,sha256=digest(p)) for p in sorted(target.rglob('*')) if p.is_file() and p.name!='assets-index.json']
dump(target/'assets-index.json',idx)
print('STROBEL PASS',idx['pages'],idx['bookmarks'],idx['internal_links'],len(chunks['chunks']),sum(f['bytes'] for f in idx['files']),flush=True)
