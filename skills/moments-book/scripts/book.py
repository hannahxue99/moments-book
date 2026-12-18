"""Local, versioned photobook pipeline. No server or network dependencies."""
import argparse,json,os,datetime,tempfile,html
from pathlib import Path
from sources import scan,cloud
from curate import need,choose,process
from press import layout,prepare,proof,render,flip

def save(file,obj):
    with file.open('x') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
def load(file):return json.loads(file.read_text())
def say(obj):print(json.dumps(obj,ensure_ascii=False))
def check_new(work,roots):
    need(not work.exists(),'请为新相册使用新目录')
    for root in roots or []:
        need(root!=work and root not in work.parents and work not in root.parents,'输出必须放在源图库之外')

def analyze(w,args):
    db=load(w/'inventory.json')
    need(not (w/'catalog.json').exists(),'已分析，请沿用已保存的候选或另建新项目')
    cards,stories=process(w,db,args.plain or cloud())
    if db['event'] and stories:
        stories=[dict(title=db['event'],ids=[k for g in stories for k in g['ids']],weight=1)]
    draft=dict(book=db['book'],title=db['event'] or ('年度影集' if db['year'] else '光影拾录'),year=db['year'],
               closing='未完待续',stories=stories,target=None,lock=[],exclude=[],notes={},chosen=None)
    with tempfile.TemporaryDirectory(dir=w) as d:
        d=Path(d)
        (d/'cards.jsonl').write_text(''.join(json.dumps(c,ensure_ascii=False,separators=(',',':'))+'\n' for c in cards))
        save(d/'draft.json',draft)
        save(d/'catalog.json',db)
        for name in ('cards.jsonl','draft.json','catalog.json'):
            need(not (w/name).exists(),'已有同名记录');(d/name).rename(w/name)
    say(dict(candidates=len(cards),segments=len(stories),vision=db['vision'],vectors=db['vectors'],failed=len(db['failed'])))

def index_html(db,p,plan):
    positions={k:pg['num'] for pg in plan['pages'] if pg['type']=='page' for k in pg['ids']}
    labels={k:n for k,n in [(p.get('front'),'封面'),(p.get('back'),'封底')] if k}
    rows=['''<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';img-src 'self' file:;style-src 'unsafe-inline'">
<title>选片与页码</title><style>body{margin:4vw;color:#163f35;background:#faf8ef;font:15px system-ui}
div{display:grid;grid-template-columns:repeat(auto-fill,minmax(168px,1fr));gap:12px}figure{margin:0;padding:8px;background:white;border-radius:6px;overflow-wrap:anywhere}
img{width:100%;height:170px;object-fit:contain}b{display:block;font-size:13px;color:#846037}.pick{box-shadow:0 0 0 2px #387364}small{color:#50665c}</style><h1>选片与页码</h1>''']
    rows.append(f'<p>入册 {len(positions)} 张 · 可读候选 {db["available"]} 张 · 读取失败 {len(db["failed"])} 张</p>')
    for g in p['stories']:
        rows.append('<h2>'+html.escape(g['title'])+'</h2><div>')
        for k in g['ids']:
            n=positions.get(k)
            status='第 '+str(n)+' 页' if n else '已移出' if k in p['exclude'] else '备选'
            if k in p['lock']:status+=' · 锁定'
            if k in labels:status+=' · '+labels[k]
            name=html.escape(Path(db['assets'][k]['path']).name)
            rows.append(f'<figure class="{"pick" if n else ""}"><img loading="lazy" src="../thumb/{k}.jpg"><b>{status}</b>{name}<br><small>{k}</small></figure>')
        rows.append('</div>')
    return ''.join(rows)+'</html>'

def organize(w,args):
    # A compact, text-only edit recipe, relative to a scan or saved edition.
    base=load(args.base or w/'draft.json')
    db=load(w/'catalog.json')
    recipe=load(args.recipe)
    need(recipe['book']==base['book']==db['book'],'故事方案来自其他图库')
    cards=[json.loads(s) for s in (w/'cards.jsonl').read_text().splitlines()]
    ordered=[c['id'] for c in cards]
    segments={c['segment'] for c in cards}
    if 'stories' in recipe:
        groups=[];used=set()
        explicit=[k for g in recipe['stories'] for k in g.get('ids',[])]
        need(set(explicit)<=set(ordered) and len(explicit)==len(set(explicit)),'逐张指定的编号重复或无效')
        reserved=set(explicit)
        taken=set()
        for i,raw in enumerate(recipe['stories']):
            g=dict(raw);ss=set(g.pop('segments',[]))
            need(ss<=segments and not ss&taken,'指定的片段不存在或重复')
            taken.update(ss)
            ids=list(g.get('ids',[]))+[c['id'] for c in cards if c['segment'] in ss and c['id'] not in reserved]
            if g.pop('rest',False):
                need(i==len(recipe['stories'])-1,'剩余项必须放在最后')
                skip=used|reserved|set(ids)
                ids.extend(k for k in ordered if k not in skip)
            need(ids and not used.intersection(ids),'空故事或重复归组')
            g['ids']=ids;used.update(ids);groups.append(g)
        need(used==set(ordered),'还有未归组的候选')
        base['stories']=groups
    for key in ('title','year','closing','front','back','lock','exclude','chosen','target','pace','fit','swaps','pageText'):
        if key in recipe:base[key]=recipe[key]
    for k,fields in recipe.get('notes',{}).items():
        base['notes'].setdefault(k,{}).update(fields)
    pick=choose(db,base)
    save(args.out,base)
    say(dict(stories=len(base['stories']),selected=len(pick['photos'])))

def edition(w,args):
    db=load(w/'catalog.json')
    p=load(args.plan or w/'draft.json')
    payload=choose(db,p)
    ids=[k for g in payload['groups'] for k in g['ids']]
    if args.layout_only:
        old=load(args.layout_only)
        need(old['book']==p['book'] and set(old['chosen'])==set(ids) and
             all(old.get(k)==p.get(k) for k in ['front','back','lock','exclude']),'只改排版时选片、锁定或封面发生了变化')
    first=next(g['ids'][0] for g in payload['groups'])
    last=payload['groups'][-1]['ids'][-1]
    p['front']=p.get('front') or first
    p['back']=p.get('back') or last
    p['chosen']=ids
    for key in ['front','back']:payload['settings'][key]=p[key]
    dest=w/args.version
    need(not dest.exists() and args.version and Path(args.version).name==args.version and not args.version.startswith('.'),'请指定新的版本名')
    with tempfile.TemporaryDirectory(dir=w) as tmp:
        out=Path(tmp)/'result';out.mkdir()
        imgs,missing=prepare(w,Path(tmp),db,payload,args.full)
        plan=layout(payload)
        ready=proof(plan,payload,missing,args.full)
        report=dict(**plan['summary'],missing=len(missing),issues=len(plan['issues']),ready=ready,failed=len(db['failed']))
        if args.full and db['failed']:report['unreviewed']=len(db['failed'])
        audit=[]
        for g in p['stories']:
            for k in g['ids']:
                note=p['notes'].get(k,{})
                status=('封面' if k==p['front'] else '封底' if k==p['back'] else '锁定' if k in p['lock'] else '移出' if k in p['exclude'] else '入册' if k in payload['photos'] else '备选')
                audit.append(dict(id=k,status=status,story=g['title'],reason=note.get('why',''),edge=db['assets'][k]['edge']))
        save(out/'decisions.json',audit)
        save(out/'plan.json',p)
        save(out/'pages.json',plan)
        (out/'选片与页码.html').write_text(index_html(db,p,plan))
        pdf=render(out,plan,imgs)
        mobile=out/'手机阅读.html' if args.mobile else None
        (out/'翻阅.html').write_text(flip(pdf,p['title'],mobile))
        need(not dest.exists(),'版本目录已存在')
        out.rename(dest)
    say(report)

def main():
    os.umask(0o077)
    cli=argparse.ArgumentParser()
    sub=cli.add_subparsers(dest='action',required=True)
    inv=sub.add_parser('scan');a=sub.add_parser('analyze');b=sub.add_parser('make')
    edit=sub.add_parser('organize')
    for c in (inv,a,b,edit):c.add_argument('work',type=Path)
    edit.add_argument('recipe',type=Path);edit.add_argument('out',type=Path);edit.add_argument('--base',type=Path)
    source=inv.add_mutually_exclusive_group(required=True)
    source.add_argument('--source',nargs='+',type=Path)
    source.add_argument('--phone',action='store_true')
    inv.add_argument('--year',type=int);inv.add_argument('--event')
    inv.add_argument('--start',type=datetime.date.fromisoformat)
    inv.add_argument('--end',type=datetime.date.fromisoformat)
    inv.add_argument('--margin',type=int,default=0)
    a.add_argument('--plain',action='store_true')
    b.add_argument('--mobile',action='store_true',help='同时导出无需 JavaScript 的手机版 HTML')
    b.add_argument('--plan',type=Path);b.add_argument('--version',required=True)
    b.add_argument('--layout-only',type=Path);b.add_argument('--full',action='store_true')
    args=cli.parse_args();w=args.work.resolve()
    if args.action=='scan':
        if args.source:args.source=[r.expanduser().resolve(strict=True) for r in args.source]
        check_new(w,args.source)
        db=scan(args)
        w.mkdir(parents=True,exist_ok=False);save(w/'inventory.json',db);say(db['stats'])
    elif args.action=='analyze':analyze(w,args)
    elif args.action=='organize':organize(w,args)
    else:edition(w,args)
if __name__=='__main__':main()
