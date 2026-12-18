"""Local integration test. Creates only synthetic geometric samples in a new folder."""
import json,sys,os,subprocess,datetime,hashlib,shutil
from pathlib import Path
from PIL import Image,ImageDraw
from pypdf import PdfReader
from press import layout
from curate import choose

root=Path(sys.argv[1]).resolve()
root.mkdir(mode=0o700,parents=True,exist_ok=False)
year=int(sys.argv[2])
a,b=root/'A',root/'B'
a.mkdir();b.mkdir()
annual=root/'annual';event=root/'event'
def sample(folder,n,date,name=None,small=False):
    w,h=(2640,3120) if n%2 else (3200,2640)
    if small:w,h=360,240
    im=Image.new('RGB',(w,h),(35+n*7,90+n*4,117))
    dr=ImageDraw.Draw(im)
    dr.ellipse((w*.16,h*.18,w*(.6+n/60),h*.7),fill=(236,193-n*6,112))
    dr.polygon([(0,h),(w*(.21+n*.035),h*.35),(w,h)],fill=(30,62,68+n*7))
    x=Image.Exif()
    if date:x[0x8769]={0x9003:date}
    if n==3:x[274]=6
    target=folder/(name or f'photo{n}.jpg')
    im.save(target,exif=x)
    t=datetime.datetime(year+1,1,4).timestamp()
    os.utime(target,(t,t))
    return target

for i in range(1,10):sample(a,i,f'{year}:03:12 09:{i:02}:00')
sample(b,10,f'{year}:12:31 23:56:00','photo1.jpg')
sample(b,11,f'{year+1}:01:01 00:03:00')
sample(b,12,None)
sample(b,13,f'{year+1}:01:01 01:00:00',small=True)
shutil.copy2(a/'photo2.jpg',b/'copy.jpg')
(b/'broken.jpg').write_bytes(b'bad-file')
broken=datetime.datetime(year+1,1,4).timestamp()
os.utime(b/'broken.jpg',(broken,broken))
def hashes():return {f:hashlib.sha256(f.read_bytes()).digest() for p in (a,b) for f in p.iterdir()}
before=hashes()
def run(*args,reject=None):
    r=subprocess.run([sys.executable,str(Path(__file__).with_name('book.py')),*map(str,args)],text=True,capture_output=True)
    if reject:
        assert r.returncode and reject in r.stderr,r.stderr
        return
    assert r.returncode==0,r.stderr
    data=json.loads(r.stdout);print(args[0],data,flush=True);return data
def read(p):return json.loads(p.read_text())

# Treat both endpoints as full calendar days. The file timestamps differ from EXIF.
day=f'{year}-03-12'
one=run('scan',root/'one','--source',a,b,'--start',day,'--end',day)
assert one['count']==10 and one['nearby']==0
span=run('scan',root/'span','--source',a,b,'--start',day,'--end',f'{year}-12-31')
assert span['count']==11
run('scan',root/'bad','--source',a,'--start',f'{year}-12-31','--end',day,reject='日期范围')
run('analyze',root/'one','--plain')
draft=read(root/'one'/'draft.json')
assert not draft['year'] and '年' not in draft['title']
s=run('scan',annual,'--source',a,b,'--year',year)
assert s['count']==11 and s['scanned']==15 and s['bytes']==sum(f.stat().st_size for f in [*a.iterdir(),b/'photo1.jpg',b/'copy.jpg'])
res=run('analyze',annual,*sys.argv[3:])
assert res['candidates']==11 and res['segments']==2
db=read(annual/'catalog.json')
cards=[json.loads(l) for l in (annual/'cards.jsonl').read_text().splitlines()]
assert len(cards)==11 and sum('samePreview' in r for r in cards)==1
assert all('path' not in r and 'stamp' not in r and 'name' not in r for r in cards)
ids={Path(r['path']):k for k,r in db['assets'].items()}
first,last=ids[a/'photo1.jpg'],ids[b/'photo1.jpg']
assert first!=last and db['assets'][ids[a/'photo3.jpg']]['w']==3120
recipe=dict(book=db['book'],title='四季拾光',target=10,front=first,back=last,lock=[first],exclude=[ids[b/'copy.jpg']],
            stories=[dict(segments=[1],title='湖畔的春天',series=True,cap=9,take=9,left=True),dict(rest=True,title='一起守岁',take=1)])
(annual/'r.json').write_text(json.dumps(recipe))
run('organize',annual,annual/'r.json',annual/'p.json')
out=annual/'v1'
report=run('make',annual,'--version','v1','--plan',annual/'p.json','--full')
assert report['ready'] and report['photos']==10 and report['pages']==4
assert len(PdfReader(out/'印刷版.pdf').pages)==4
def check_viewer(folder,n):
    viewer=(folder/'翻阅.html').read_text()
    assert 'rotateY(' in viewer and 'stage.onpointermove' in viewer
    assert f'max="{n}"' in viewer and viewer.count('data:image/jpeg;base64,')==n
    assert '__PAGES__' not in viewer and '__TITLE__' not in viewer
    assert sorted(f.name for f in folder.glob('*.html'))==['翻阅.html','选片与页码.html']
check_viewer(out,4)
pages=read(out/'pages.json')['pages']
assert len(pages[1]['ids'])==9 and pages[1]['num']%2==0 and pages[0]['ids']==[first] and pages[-1]['ids']==[last]
p=read(out/'plan.json');p['swaps']={pages[1]['key']:1}
(annual/'edit.json').write_text(json.dumps(p))
run('make',annual,'--version','v2','--layout-only',out/'plan.json','--plan',annual/'edit.json')
assert read(annual/'v2/plan.json')['chosen']==read(out/'plan.json')['chosen']
run('make',annual,'--version','v1','--plan',annual/'edit.json',reject='版本名')
run('scan',event,'--source',b,'--event','跨年之夜','--start',f'{year}-12-31','--end',f'{year+1}-01-01','--margin',4)
e=run('analyze',event,'--plain')
assert e['failed']==1 and e['candidates']==4
run('make',event,'--version','wrong','--plan',out/'plan.json',reject='图库不匹配')
d=read(event/'draft.json')
assert d['title']=='跨年之夜' and len(d['stories'])==1 and d['year']=='' and not set(d['stories'][0]['ids'])&set(ids.values())
db2=read(event/'catalog.json')
d['target']=3;d['lock']=[k for k,r in db2['assets'].items() if r.get('w')==360]
assert len(d['lock'])==1
(event/'p.json').write_text(json.dumps(d))
e=run('make',event,'--version','test','--plan',event/'p.json','--full')
assert not e['ready'] and (event/'test/校样.pdf').exists() and not (event/'test/印刷版.pdf').exists()
assert all(not db2['assets'][k]['edge'] for k in read(event/'test/plan.json')['chosen'])
check_viewer(event/'test',e['pages'])
assert hashes()==before
print('OK')
