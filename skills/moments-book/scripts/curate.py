from collections import Counter,defaultdict
from datetime import datetime
import base64,hashlib,math
from PIL import Image,ImageFilter,ImageStat
import numpy as np
from sources import reader,resolve

def features(path):
    with Image.open(path) as im:
        gray=im.convert('L')
        gray.thumbnail((320,320))
        edges=gray.filter(ImageFilter.FIND_EDGES)
        sharp=ImageStat.Stat(edges.crop((2,2,edges.width-2,edges.height-2))).mean[0] if min(gray.size)>5 else 0
        a=np.array(gray.resize((9,8)))
        dh=np.packbits(a[:,1:]>a[:,:-1]).tobytes().hex()
        small=np.array(im.convert('RGB').resize((4,4))).ravel().astype(float)
    return dh,sharp,small

def people(r):
    return max(len(r.get('faces',[])),r.get('pose',{}).get('people',0))
def moment(r):return datetime.fromisoformat(r['stamp'])
def process(work,db,plain):
    rows=db['assets']
    t=work/'thumb'
    t.mkdir(exist_ok=True)
    vectors={};colors={};bad={};ok={}
    with reader() as read,resolve(db['phone'],work) as take:
        for k,r in rows.items():
            dest=t/(k+'.jpg')
            try:
                with take(r,False) as src:
                    out=read(src,dest,'plain' if plain else 'vision')
            except (OSError,EOFError) as e:
                bad[k]=type(e).__name__;continue
            if 'error' in out:
                bad[k]=out['error'];continue
            if not plain and not ok and not out.get('vision') and not out.get('visual'):
                raise RuntimeError('本机 Vision 未返回结果。请检查沙盒和权限后重试，或明确用 --plain 降级。')
            vec=out.pop('visual',None)
            if vec:
                v=np.frombuffer(base64.b64decode(vec),dtype=np.float32)
                if np.linalg.norm(v)>0:vectors[k]=v/np.linalg.norm(v)
            for key in ('source','capture'):out.pop(key,None)
            r.update(out)
            if db['phone']:r['unknownSize']=True
            dh,sharp,colors[k]=features(dest)
            pose=r.get('pose',{})
            r.update(dh=dh,sharp=round(sharp,1),fingerprint=hashlib.sha256(dest.read_bytes()).hexdigest(),
                     people=people(r),motion=pose.get('motion',''),interaction=bool(pose.get('interact')))
            r['score']=round(.24*min(sharp/18,1)+.2*min(max(r['w'],r['h'])/2700,1)+.26*min(people(r),2)/2+
                             .15*r.get('faceQuality',0)+.15*r['interaction'],3)
            ok[k]=r
    db.update(failed=bad,available=len(ok),vision=sum(bool(r.get('vision')) for r in ok.values()),vectors=len(vectors))
    ids=sorted(ok,key=lambda k:(ok[k]['stamp'],ok[k]['path']))
    # Limit pairwise memory. All candidates, including the date margin, take part.
    if vectors:
        keys=list(vectors)
        A=np.stack(list(vectors.values()))
        for i in range(0,len(keys),96):
            scores=A[i:i+96]@A.T
            for j,s in enumerate(scores):
                k=keys[i+j];s[i+j]=-2
                idx=np.argpartition(-s,min(7,len(keys)-1))[:7]
                ok[k]['near']=[[keys[l],round(float(s[l]),3)] for l in sorted(idx,key=lambda l:-s[l]) if s[l]>=.68]
    if not ids:return [],[]
    exact={};cards=[];segments=[];prev=None
    for i,k in enumerate(ids):
        r=ok[k];when=moment(r)
        gap=(when-prev).total_seconds() if prev else 0
        near={pair[0] for pair in r.get('near',[])}
        if not segments or gap>4*3600 or (gap>90*60 and not near.intersection(ids[max(0,i-6):i])):
            segments.append(dict(title='片段 '+str(len(segments)+1),ids=[],weight=1))
        segments[-1]['ids'].append(k)
        prev=when
        if r['fingerprint'] in exact:r['samePreview']=exact[r['fingerprint']]
        else:exact[r['fingerprint']]=k
        for j in dict.fromkeys(ids[max(0,i-10):i]+list(sorted(near))):
            q=ok[j]
            if (int(q['dh'],16)^int(r['dh'],16)).bit_count()<=5 and np.mean(abs(colors[k]-colors[j]))<12:
                r.setdefault('similar',[]).append(j)
        card={f:r.get(f) for f in ('edge','source','vision','labels','people','motion','interaction','sharp','faceQuality','near','similar','samePreview') if r.get(f)!=None}
        card.update(id=k,segment=len(segments),day=(when.date()-moment(ok[ids[0]]).date()).days,
                    gapMinutes=round(gap/60),aspect=round(r['w']/max(1,r['h']),2),quality=r['score'])
        cards.append(card)
    return cards,segments

def need(test,msg):
    if not test:raise ValueError(msg)

def choose(db,p):
    need(db['book']==p['book'],'选片与图库不匹配')
    rows=db['assets']
    stories=p['stories']
    ids=[k for g in stories for k in g['ids']]
    allids=set(rows)-set(db['failed'])
    need(len(ids)==len(set(ids)) and set(ids)==allids,'需逐项覆盖候选，每张只分配一次，缺失或重复的编号请核对')
    need(all(g['title'].strip() and 1<=g.get('cap',5)<=9 and g.get('weight',1)>0 for g in stories),'检查故事名、权重和页容量')
    locks=set(p.get('lock',[]))|{p[x] for x in ('front','back') if p.get(x)}
    ban=set(p.get('exclude',[]))
    notes=p.get('notes',{})
    need((locks|ban|set(notes))<=allids and not locks&ban,'出现未知编号或锁定和移出冲突')
    target=p.get('target')
    need(target is None or type(target)==int and target>0,'张数应为正整数或 null')
    need(p.get('fit','smart') in ('smart','all'),'取景方式须为 smart 或 all')
    if p.get('chosen') is not None:
        picks=set(p['chosen'])
        need(len(picks)==len(p['chosen']) and locks<=picks<=allids-ban,'逐张选择有重复、遗漏锁定片或包含移出片')
    else:
        picks=set(locks)
        owner={k:i for i,g in enumerate(stories) for k in g['ids']}
        used={rows[k]['fingerprint'] for k in locks}
        pools=[[] for _ in stories]
        for k in sorted(ids,key=lambda k:(rows[k]['edge'], -rows[k]['score'])):
            r=rows[k]
            if k in ban or k in locks or r['edge'] or r['fingerprint'] in used:continue
            pools[owner[k]].append(k);used.add(r['fingerprint'])
        counts=Counter(owner[k] for k in picks)
        capacity=[len(a)+counts[i] for i,a in enumerate(pools)]
        limits=[g.get('take',capacity[i]) for i,g in enumerate(stories)]
        need(all(type(n)==int and counts[i]<=n<=capacity[i] for i,n in enumerate(limits)),'故事名额与可选数或锁定数冲突，请逐张决策')
        total=target or sum(n if 'take' in g else min(n,max(counts[i],math.ceil(math.sqrt(n)))) for i,(g,n) in enumerate(zip(stories,limits)))
        need(len(picks)<=total<=sum(limits),'目标与可选张数不匹配，不能静默增减')
        def trait(k):
            r=rows[k]
            return (notes.get(k,{}).get('part',''),r['people'],r['motion'],r['interaction'],r['w']>r['h'],tuple(r.get('labels',[])[:2]))
        similar=defaultdict(set)
        for k in ids:
            for j in rows[k].get('similar',[]):
                similar[k].add(j);similar[j].add(k)
        traits=Counter((owner[k],trait(k)) for k in picks)
        while len(picks)<total:
            def priority(i):
                g=stories[i]
                return ('take' in g,counts[i]==0,g.get('weight',1)*math.sqrt(capacity[i])/(counts[i]+1),-i)
            i=max((i for i,n in enumerate(limits) if counts[i]<n),key=priority)
            def rank(k):
                r=rows[k]
                repeat=any(j in picks and trait(j)==trait(k) for j in similar[k])
                return r['score']-.65*repeat-.2*min(2,traits[i,trait(k)])
            k=max(pools[i],key=rank)
            pools[i].remove(k);picks.add(k);counts[i]+=1;traits[i,trait(k)]+=1
    need(picks and (not target or len(picks)==target),'实选数与目标不符或选片为空')
    groups=[];photos={}
    for g in stories:
        selected=[k for k in g['ids'] if k in picks]
        if not selected:need(not g.get('take'),'故事名额未达成');continue
        need(len(selected)==g.get('take',len(selected)),'故事名额未达成')
        for k in selected:
            r=rows[k];q=notes.get(k,{})
            photos[k]={key:r[key] for key in ('w','h','faces','pose','unknownSize') if key in r}
            photos[k].update({key:q[key] for key in ('part','hero','fit','start','dining') if key in q},key=k)
        selected.sort(key=lambda k:bool(photos[k].get('dining')))
        groups.append({**{key:g[key] for key in ('title','sub','series','cap','left') if key in g},'ids':selected})
    settings={key:p[key] for key in ('year','title','closing','front','back','pace','swaps','pageText','fit') if key in p}
    if not db.get('vision'):settings['fit']='all'
    return dict(settings=settings,groups=groups,photos=photos)

