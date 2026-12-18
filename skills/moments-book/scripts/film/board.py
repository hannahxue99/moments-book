"""Review a local shot list and render selected story groups before making the full film."""
import argparse,collections,html,itertools,json
from pathlib import Path
import movie,checks

def layout(e):
    n=len(e.get('photos',[]))
    if e.get('clip'):
        if e.get('albumPage'):return '浅色相册页'
        if e.get('sideFrames'):return '视频与原片静帧'
        if n: return '视频与照片'
        return '视频与标题' if e.get('text') else '独立视频'
    return '图文页' if e.get('text') else ['','主图','双图','三图'][n]

def review(story):
    groups={g['id']:g for g in story['groups']}
    last=None
    seen=set()
    warnings=[]
    rows=[]
    frames=0
    events=movie.panel_plan(story['shots'])
    warnings.extend(checks.claims(story,events)+checks.transitions(events))
    for i,e in enumerate(events,1):
        group=groups[e['group']]
        theme=group.get('theme') or group['id']
        if theme!=last and theme in seen and not e.get('returnWhy'):
            warnings.append((i,'同主题在另一段之后再次出现，请检查是否应集中'))
        seen.add(theme)
        last=theme
        n=round(e['duration']*24)
        source=' · '.join(e.get('photos',[]))
        if e.get('sideFrames'):source='两侧静帧 '+ ' / '.join(str(x)+' 秒' for x in e['sideFrames'])
        if e.get('clip'):
            start=e.get('at',0)
            source=f"{e['clip']}　{start:.2f}–{start+n/24:.2f} 秒  "+source
        why=' / '.join(str(e.get(k)) for k in ('pairWhy','cutWhy','returnWhy','panelChangeWhy') if e.get(k))
        copy=' · '.join(e[k] for k in ('text','line') if e.get(k))
        rows.append(dict(copy=copy,index=i,start=frames/24,duration=n/24,group=e['group'],title=e['title'],
                         scene=e.get('scene') or e.get('text') or group['why'],source=source,
                         sound=('原声' if e.get('clip') and e.get('sound',.42)>0 else '配乐或静音'),layout=layout(e),reason=why or group['why']))
        frames+=n
    return rows,warnings

def report(rows,warnings,file):
    esc=lambda s:html.escape(str(s))
    def when(s): return f'{int(s)//60:02}:{int(s)%60:02}'
    total=sum(r['duration'] for r in rows)
    body=['<!doctype html><html lang=zh-CN><meta charset=utf-8><title>故事大纲与分镜</title>',
          '<style>body{font:16px/1.6 system-ui;background:#faf8f2;color:#193334;margin:5vw auto;padding:0 4vw;max-width:1120px}h1,h2{font-family:serif}table{border-collapse:collapse;width:100%}td,th{padding:9px;border-bottom:1px solid #ddd;text-align:left}small{display:block;color:#49645e}aside{color:#85461c}</style>',
          f'<h1>故事大纲与分镜</h1><p>{len(rows)} 镜　·　{when(total)}　·　点击各章展开</p>']
    for i,s in warnings:body.append(f'<aside>第 {i} 镜　{esc(s)}</aside>')
    for title,part in itertools.groupby(rows,key=lambda r:r['title']):
        part=list(part)
        body.append(f'<details open><summary>{when(part[0]["start"])}　{esc(title)}</summary><table><tr><th>起点</th><th>镜头</th><th>布局与时长</th><th>依据</th></tr>')
        for r in part:
            body.append(f'<tr><td>{when(r["start"])}</td><td>{esc(r["scene"])}<small>{esc(r["copy"])}</small><small>{esc(r["source"])}</small></td><td>{esc(r["layout"])}<small>{r["duration"]:.2f} 秒 · {r["sound"]}</small></td><td>{esc(r["reason"])}</td></tr>')
        body.append('</table></details>')
    with Path(file).open('x',encoding='utf8') as dest:dest.write(''.join(body)+'</html>')

def subset(story,groups):
    ids=set(groups)
    chosen=[i for i,e in enumerate(story['shots']) if e['group'] in ids]
    movie.need(chosen and {story['shots'][i]['group'] for i in chosen}==ids,'样片组号缺失')
    movie.need(chosen==list(range(chosen[0],chosen[-1]+1)),'样片应为连续的故事单元，请检查主题顺序或分别制作')
    t=sum(e['duration'] for e in story['shots'][:chosen[0]])
    shots=[story['shots'][i].copy() for i in chosen]
    end=t+sum(e['duration'] for e in shots)
    sample=dict(story,shots=shots)
    if 'music' in story:
        sample['music']=[[max(0,a-t),min(b,end)-t,key,style] for a,b,key,style in story['music'] if a<end and b>t]
    return sample

def main():
    p=argparse.ArgumentParser()
    p.add_argument('inventory',type=Path);p.add_argument('plan',type=Path);p.add_argument('story',type=Path)
    p.add_argument('folder',type=Path)
    p.add_argument('--groups',nargs='+')
    p.add_argument('--images',type=Path)
    args=p.parse_args()
    db=movie.read(args.inventory);story=movie.read(args.story)
    stats=movie.audit(movie.read(args.plan),db,story)
    rows,warnings=review(story)
    if args.groups:
        movie.need(not (checks.claims(story,movie.panel_plan(story['shots']))+checks.transitions(movie.panel_plan(story['shots']))),'请先检查完整分镜中的人物和连续镜头')
        movie.need(args.images,'样片需要本机照片路径表')
        movie.build(args,subset(story,args.groups),db)
    else:
        args.folder.mkdir(mode=0o700)
        report(rows,warnings,args.folder/'故事大纲与分镜.html')
        movie.write(args.folder/'board.json',dict(rows=rows,warnings=warnings))
    print(json.dumps(dict(stats,layouts=dict(collections.Counter(r['layout'] for r in rows)),review=len(warnings)),ensure_ascii=False))

if __name__=='__main__':main()
