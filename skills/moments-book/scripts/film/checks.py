"""Check planned claims against project-local evidence. No face identification."""
from pathlib import Path
import os, re, subprocess, json

RELATIONS=('爸爸','妈妈','爷爷','奶奶','叔叔','阿姨','外公','外婆','姥姥','姥爷','哥哥','姐姐','妹妹','弟弟','儿子','女儿','父亲','母亲','老爸','老妈','小朋友','孩子们','小男孩','小女孩','Dad','Mom','Daddy','Mommy')
def claims(story,events):
    terms=set(RELATIONS)|set(story.get('identityTerms',[]))
    errors=[]
    for i,e in enumerate(events):
        # A title names the whole chapter. A lead-in photo can introduce the next video.
        repeated=i>0 and e['title']==events[i-1]['title']
        fields=[e.get(k,'') for k in ('text','line','scene')]
        if not repeated:fields.append(e['title'])
        text=' '.join(fields)
        names={s for s in terms if s and s in text}
        names.update(m.group() for m in re.finditer(r'([一-鿿])\1(?=说|上台|发言|演奏|登场|的声音|的表演)',text))
        for who in sorted(names):
            targets=[i]
            if not repeated and who in e['title']:
                j=i+1
                while j<len(events) and events[j]['title']==e['title']:
                    targets.append(j);j+=1
            if not e.get('clip') and i+1<len(events) and events[i+1].get('clip') and any(who in f for f in fields[:3]):
                targets.append(i+1)
            for j in sorted(set(targets)):
                target=events[j]
                ids=list(target.get('photos',[]))
                if target.get('clip'):ids.append(target['clip'])
                if target.get('identityScope')=='context' and j!=i and not target.get('clip') and target.get('contextWhy','').strip():
                    continue
                for media in ids:
                    record=target.get('confirmed',{}).get(media,{}).get(who,{})
                    if not isinstance(record,dict) or record.get('by') not in ('user','verified-label') or not str(record.get('why') or '').strip():
                        errors.append((i+1,f'第 {j+1} 镜 {media} 缺少“{who}”的直接依据，改用活动描述或补充确认记录'))
                        continue
                    if media==target.get('clip'):
                        span=record.get('span',[])
                        start=target.get('at',0)
                        if len(span)!=2 or not (span[0]<=min([start]+target.get('sideFrames',[])) and span[1]>=max([start+target['duration']-1e-5]+target.get('sideFrames',[]))):
                            errors.append((i+1,f'第 {j+1} 镜 {media} 人物证据没有覆盖当前节选'))
    return errors

def transitions(events):
    issues=[]
    for i,e in enumerate(events):
        if i and e.get('clip') and e['panelStart']<i:
            prev=events[i-1]
            def panels(shot):
                if shot.get('sideFrames'):return [(shot['clip'],t) for t in shot['sideFrames']]
                return shot.get('photos',[])
            before,after=panels(prev),panels(e)
            if before and sorted(map(str,before))==sorted(map(str,after)) and not e.get('holdWhy','').strip():
                issues.append((i+1,'相邻侧图重复，请换用另一组同场照片或本条视频两帧'))
            if prev.get('albumPage') or e.get('albumPage'):
                if not (prev.get('albumPage') and e.get('albumPage')):
                    issues.append((i+1,'连续镜头切换相册页需标注版式变化'))
                elif prev.get('text')!=e.get('text') and not e.get('panelSwap'):
                    issues.append((i+1,'更换标题时需同步更换配图或另起一镜'))
                continue
            if e.get('panelSwap') and len(after)>=2 and len(before)>=2:
                continue
            if before!=after or (prev.get('kind')=='chapter')!=(e.get('kind')=='chapter'):
                issues.append((i+1,'连续镜头侧图缺失或数量变化，需检查布局'))
    return issues

def frame_at(src,t):
    cmd=[os.environ.get('FF','ffmpeg'),'-nostdin','-v','error','-ss',f'{max(0,t):.6f}','-i',str(src),'-map','0:v:0','-frames:v','1','-vf','scale=320:180:flags=area','-pix_fmt','gray','-f','rawvideo','pipe:1']
    raw=subprocess.check_output(cmd)
    if len(raw)!=320*180:raise ValueError('切点附近抽帧失败')
    return raw

def check_output(events,widths,path):
    import numpy as np
    at=0
    report=[]
    for i,e in enumerate(events):
        w=widths.get(i,0)
        if 0<w<1080:
            end=(1920-w)//12-6
            def sides(t):
                image=np.frombuffer(frame_at(path,t),dtype=np.uint8).reshape(180,320).astype(float)
                if e.get('albumPage'):
                    from album_page import layout
                    _,cx=layout(w)
                    x=cx//6
                    return image[25:125,x-48:x+48][None,:,:]
                return np.stack([image[5:150,6:end],image[5:150,320-end:314]])
            def diff(x,y):return [round(float(z),2) for z in abs(x-y).mean(axis=(1,2))]
            middle=sides(at+e['duration']*.58)
            # Small stills occupy only a fraction of each side. Measure their
            # centers, keeping the full side samples for transition checks.
            count=2 if e.get('sideFrames') else len(e.get('photos',[]))
            focus=middle[:,52:102,middle.shape[2]//4:3*middle.shape[2]//4] if count else middle
            texture=[round(float(abs(np.diff(img,axis=1)).mean()),2) for img in focus]
            row=dict(shot=i+1,texture=texture,issue='')
            if e.get('albumPage'):
                if texture[0]<1.1:row['issue']='相册页配照区域过于平坦'
            elif not e.get('sideFallbackWhy','').strip():
                if not e.get('sideFrames') and not e.get('photos'):
                    row['issue']='独立竖视频缺少侧图'
                elif (texture[1]<1.1 or (count==1 and not e.get("text") and middle[0].std()<1.1) or (count==2 and (texture[0]<1.1 or abs(focus[0]-focus[1]).mean()<3))):
                    row['issue']='侧栏过于平坦或左右雷同'
            if i and e['panelStart']<i:
                if widths.get(i-1)!=w:row['issue']='主画幅宽度变化'
                else:
                    before=sides(at-.12);early=sides(at+.045);after=sides(at+min(2,e['duration']*.82))
                    row.update(cutMAE=diff(before,early),settledMAE=diff(before,after))
                    if max(row['cutMAE'])>10:row['issue']='切点侧栏突变'
                    elif e.get('panelSwap') and min(row['settledMAE'])<4:row['issue']='换图后仍有一侧近似重复'
                    elif not e.get('panelSwap') and max(row['settledMAE'])>10:row['issue']='未计划的侧图切换'
            report.append(row)
        at+=e['duration']
    Path('panel-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    if any(r['issue'] for r in report):
        raise ValueError('成片有待复核的竖屏镜头，见 panel-checks.json。请检查后另存新版。')

