"""Local-only film assembly. Use a fresh directory for each export."""
import argparse,datetime as dt,json,os,sys,subprocess as sp,re,io,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import sources,checks
from PIL import Image
from runtime_info import cloud
F=os.environ.get('FF','ffmpeg')
os.umask(0o077)
def read(p):return json.loads(Path(p).read_text())
def write(p,d):
 with Path(p).open('x') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def need(ok,why):
 if not ok:raise ValueError(why)
def scan(a):
 # No photo-day or photo-story filter is applied to the video inventory.
 sources.EXT={'.mov','.mp4','.m4v','.avi','.mts','.mkv','.webm'}
 rows={};seen=set()
 if a.phone:
  it=sources.assets(a)
 else:
  it=(dict(path=str(f),**sources.stat(f)) for p in a.source for f in sources.walk(p.resolve()))
 need(a.start<=a.end,'日期范围不合法')
 if a.source:need(all(p.exists() for p in a.source),'视频来源不存在')
 missing=0
 for r in it:
  p=r['path']
  if p in seen:continue
  seen.add(p)
  when=dt.datetime.fromtimestamp(r['mtime']/1e9)
  r['dateSource']='mtime'
  if not a.phone:
   info=probe(p)
   m=re.search(r'(?:creation_time|com.apple.quicktime.creationdate)\s*:\s*(\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d[.\dZ+:~-]*)',info)
   if m:
    try:when=dt.datetime.fromisoformat(m[1].replace('Z','+00:00')).astimezone();r['dateSource']='container'
    except ValueError:pass
   if 'Video:' not in info:missing+=1
  if a.start<=when.date()<=a.end:
   r['day']=(when.date()-a.start).days+1
   rows['v%05d'%(len(rows)+1)]=r
 write(a.inventory,dict(phone=a.phone,assets=rows))
 print(json.dumps(dict(videos=len(rows),bytes=sum(r['size'] for r in rows.values()),mtime=sum(r['dateSource']=='mtime' for r in rows.values()),unreadableScanned=missing)))
def probe(p):
 return sp.run([F,'-nostdin','-hide_banner','-i',str(p)],capture_output=True).stderr.decode(errors='replace')
def cards(a):
 db=read(a.inventory);a.folder.mkdir(mode=0o700)
 failures=[];rows=[]
 with sources.reader() as reader,sources.resolve(db['phone'],a.folder) as take:
  for k,r in db['assets'].items():
   try:
    with take(r,False) as p:
     times=[0]
     if not db['phone']:
      m=re.search(r'Duration: (\d+):(\d+):([\d.]+)',probe(p))
      if m:
       total=int(m[1])*3600+int(m[2])*60+float(m[3]);times=[total*x for x in (.14,.51,.82)]
     for j,t in enumerate(times):
      im=p
      if not db['phone']:
       im=a.folder/(k+'-'+str(j)+'.jpg')
       sp.run([F,'-v','error','-nostdin','-ss',str(t),'-i',str(p),'-frames:v','1','-vf','scale=640:640:force_original_aspect_ratio=decrease',str(im)],capture_output=True,check=True)
      f=reader(im.resolve(),(a.folder/(k+'_%s.jpg'%j)).resolve(),'vision')
      if cloud():
       need('error' not in f,'读帧失败')
       rows.append(dict(id=k,day=r['day'],frame=j,vision=False,labels=[],people=None))
       continue
      need(f.get('vision') or f.get('visual'),'Vision')
      rows.append(dict(id=k,day=r['day'],frame=j,labels=f.get('labels',[])[:12],people=max(len(f.get('faces',[])),f.get('pose',{}).get('people',0))))
   except (OSError,ValueError,EOFError,sp.CalledProcessError):failures.append(k)
 write(a.folder/'cards.json',dict(frames=rows,failed=failures))
 print('frames',len(rows),'incomplete',len(failures))
def audit(plan,db,story):
 chosen=set(plan['chosen']);clips=set(db['assets'])
 ps={};vs={};included=set();groups={}
 for g in story['groups']:
  name=g['id'];need(name not in groups and name,'重复组号')
  need(g.get('why','').strip(),'每组写明依据')
  pp=g.get('photos',[]);vv=g.get('videos',[])
  need(pp or vv,'空组')
  for k in pp:
   need(k in chosen and k not in ps,'照片未入选或重复');ps[k]=name
  for k in vv:
   need(k in clips and k not in vs,'视频未盘点或重复');vs[k]=name
  groups[name]='both' if pp and vv else 'photos' if pp else 'videos'
  if 'skip' in g:need(isinstance(g['skip'],str) and g['skip'].strip(),'缺少具体排除理由')
  else:included.add(name)
 need(set(ps)==chosen and set(vs)==clips,'请归组全部入选照片和视频候选，未采用的组注明 skip 理由')
 for e in story['shots']:
  for word in story.get('avoidCopy',[]):
   need(word and all(word not in e.get(k,'') for k in ('title','text','line','scene')),'镜头中仍有本项目已弃用的文案')
 used=set();usedvideo=set();usedphoto=set();ranges={}
 for e in story['shots']:
  name=e['group'];p=e.get('photos',[]);v=e.get('clip')
  if 'albumPage' in e:
   from album_page import palette
   need(v and 1<=len(p)<=2 and not e.get('sideFrames') and e.get('kind')=='tag' and not e.get('line') and 1<=len(e.get('text','').strip())<=9 and e['albumPage'] in palette,'浅色相册页需竖视频、同场配照、图案和短标题')
  if 'sideFrames' in e:
   f=e['sideFrames']
   need(v and not p and isinstance(f,list) and len(f)==2 and all(type(x) in (float,int) and 0<=x<1e7 for x in f) and abs(f[0]-f[1])>=.3,'侧图需指定本条录像两个不同的秒数，且不能另加照片')
   need(str(e.get('pairWhy','')).strip(),'请说明侧图的场景及动作区别')
   need(e.get('kind')!='chapter' or (len(e.get('text',''))<=9 and not e.get('line')),'双侧图标题限一行短句')
  need(name in included and (p or v) and len(p)<=3 and e['title'].strip(),'镜头缺少素材或使用了已排除组')
  need(all(ps.get(k)==name for k in p) and (not v or vs.get(v)==name),'镜头跨组或未知素材')
  need(e['duration']>=1 and abs(e['duration']*24-round(e['duration']*24))<.00001,'时长需落在帧边界')
  if len(p)+bool(v)>1:
   need(str(e.get('pairWhy','')).strip(),'同屏需写明同一场景的依据，不确定就拆成独立镜头')
  if v and e.get('whole'):
   need(e.get('at',0)==0,'完整视频须从头开始')
  if v and story.get('continuity') and not e.get('whole'):
   need(str(e.get('cutWhy','')).strip(),'请标记 whole 或说明起承与结束的证据')
  need(0<=e.get('fade',0)<=1 and 0<=e.get('sound',.38)<=1,'音量或转场越界')
  kind=e.get('kind','')
  need(kind in ('','opening','closing','chapter','tag','solo'),'未知标题样式')
  if kind in ('opening','closing','chapter'):
   need((not v and len(p)==1) or (v and not p and kind=='chapter'),'标题镜头仅用一张照片或一条竖视频')
  if v:
   a=e.get('at',0);b=a+e['duration']
   need(a>=0,'视频起点无效')
   prev=ranges.setdefault(v,{})
   need(all(b<=s+1e-6 or a>=t-1e-6 for s,t in prev),'同一原视频的节选有重叠')
   need(not prev or (not e.get('whole') and not any(x['whole'] for x in prev.values())),'完整视频不能再重复节选')
   if prev:need(all(x['why'] for x in prev.values()) and str(e.get('cutWhy','')).strip(),'同一原视频的每段节选都需说明内容和起止')
   prev[(a,b)]=dict(whole=e.get('whole',False),why=str(e.get('cutWhy','')).strip())
   for interval in story.get('protected',{}).get(v,[]):
    start,end=interval
    need(0<=start<end,'检查语句或动作的保护区间')
    need(not(start<a<end or start<b<end),'剪点位于未结束的语句、问答或动作内')
   usedvideo.add(v)
  used.add(name);usedphoto.update(p)
 need(used and used==included,'有故事在剪辑中消失，请补镜头或记录排除理由')
 if any(v in included for v in vs.values()):need(usedvideo,'没有视频入片')
 if any(v in included for v in ps.values()):need(usedphoto,'没有照片入片')
 duration=sum(e['duration'] for e in story['shots']);end=0
 for a,b,key,kind in story.get('music',[]):
  need(end<=a<b<=duration and isinstance(key,int) and -12<=key<=12 and kind in (0,1,2,3),'检查配乐的起止、移调和风格')
  end=b
 return dict(groups={t:sum(groups[k]==t for k in included) for t in ('photos','videos','both')},skipped=len(groups)-len(used),photos=len(usedphoto),videos=len(usedvideo),videoCuts=sum(map(len,ranges.values())))
def extract(p,e):
 k=e['clip'];need(re.fullmatch(r'v[0-9]+',k),'视频编号不合法')
 info=probe(p);n=round(e['duration']*24)
 if e.get('whole'):
  m=re.search(r'Duration: (\d+):(\d+):([\d.]+)',info)
  need(m,'无法核对原视频时长')
  sec=int(m[1])*3600+int(m[2])*60+float(m[3])
  need(-.0051<=n/24-sec<=1/24+.0051,'完整视频请按原时长向上取整至下一帧')
 vf='fps=24,scale=-2:1080:flags=bicubic,setsar=1,'
 if 'arib-std-b67' in info or 'smpte2084' in info:
  vf+='zscale=transfer=linear:npl=170,format=gbrpf32le,zscale=p=709,tonemap=tonemap=mobius:param=0.32:desat=1.3,zscale=t=709:m=709:r=tv,'
 vf+='format=yuv420p,tpad=stop_mode=clone:stop_duration=0.12'
 raw=Path('raw')/(k+'.yuv');pcm=raw.with_suffix('.pcm')
 cmd=[F,'-v','error','-nostdin','-ss',str(e.get('at',0)),'-t',str(e['duration']+.15),'-i',str(p),'-map','0:v:0','-vf',vf,'-frames:v',str(n),'-an','-f','rawvideo',str(raw)]
 if 'Audio:' in info:
  sp.run([F,'-v','error','-nostdin','-ss',str(e.get('at',0)),'-i',str(p),'-map','0:a:0','-t',str(e['duration']),'-ac','2','-ar','48000','-f','f32le',str(pcm)],check=True)
 else:
  pcm.write_bytes(bytes(n*16000));e['sound']=0
 sp.run(cmd,check=True)
 with Image.open(io.BytesIO(sp.check_output([F,'-nostdin','-v','error','-i',str(p),'-frames:v','1','-vf','scale=-2:1080','-c:v','png','-f','image2pipe','pipe:1']))) as im:w=im.width
 need(w<=1920 and raw.stat().st_size==w*1620*n,'画幅过宽或片段长度不足，另选起点或按原比例加边')
 need(not e['photos'] or (w<=800 and len(e['photos'])<=2),'横视频请单独成镜')
 need(e['kind']!='chapter' or (w<=1000 and not e['photos']),'章节需单独竖视频')
 if e.get('sideFrames'):
  need(w<1080,'侧图截帧只用于竖视频')
  for j,t in enumerate(e['sideFrames']):
   dest=Path('raw')/f'{k}-side{j}.png'
   filters=vf.split('format=yuv420p')[0].replace('fps=24,','')+'format=rgb24'
   sp.run([F,'-nostdin','-v','error','-ss',str(t),'-i',str(p),'-map','0:v:0','-frames:v','1','-vf',filters,'-an',str(dest)],check=True)
   need(dest.is_file(),'侧图时间超出原视频范围')
def panel_plan(shots):
 # A new event never silently borrows an earlier event's photograph.
 out=[]
 for index,original in enumerate(shots):
  e=original.copy()
  e.pop('panelStart',None);e.pop('panelSwap',None)
  prev=out[-1] if out else {}
  key=e.get('panelRun') or e.get('clip')
  same=(e.get('clip') and prev.get('clip') and prev['group']==e['group']
        and key==(prev.get('panelRun') or prev['clip']) and not e.get('panelChangeWhy'))
  if same:
   e['panelStart']=prev['panelStart']
   if e.get('sideFrames') or (e.get('photos') and e.get('photos')!=prev.get('photos')):
    e['panelSwap']=True
   if prev.get('photos') and not e.get('photos') and not e.get('sideFrames') and e.get('kind')!='chapter':
    e['photos']=list(prev['photos'])
    e['pairWhy']='延续上一镜侧图。'+prev.get('pairWhy','')
  elif e.get('clip'):e['panelStart']=index
  out.append(e)
 return out

def build(a,story,db):
 events=panel_plan(story['shots'])
 issues=checks.claims(story,events)+checks.transitions(events)
 need(not issues,'；'.join(f'第 {i} 镜 {msg}' for i,msg in issues))
 target=a.folder.resolve();images=read(a.images)
 need(all(Path(p).is_absolute() and Path(p).is_file() for p in images.values()),'高清图路径需为本机绝对路径')
 target.mkdir(mode=0o700);os.chdir(target);Path('raw').mkdir()
 widths={}
 for e in events:
  for key,val in dict(text='',line='',kind='',photos=[],fade=0).items():e.setdefault(key,val)
  need(all(k in images for k in e['photos']),'找不到已选照片')
  need(not e['text'] or e['kind'] in ('opening','chapter','closing','tag'),'标题需指定样式')
 need(max((e['duration'] for e in events if e.get('clip')),default=0)*75000000+sum(e['duration'] for e in events)*2500000<shutil.disk_usage('.').free,'请预留解码空间')
 env=dict(os.environ)
 if Path('/Library/Developer/CommandLineTools').is_dir() and sys.platform=='darwin':env['DEVELOPER_DIR']='/Library/Developer/CommandLineTools'
 if sys.platform!='darwin':
  sp.run(['cc','-O3','-std=c11',str(HERE/'motion.c'),'-o','motion','-lm'],check=True,env=env)
 else:
  sdk=sp.check_output(['xcrun','--show-sdk-path'],env=env,text=True).strip()
  inc=sp.check_output(['clang','-print-resource-dir'],env=env,text=True).strip()
  sp.run(['clang','-O3','-ffast-math','-isysroot',sdk,'-nostdinc','-isystem',inc+'/include','-isystem',sdk+'/usr/include',str(HERE/'motion.c'),'-o','motion'],check=True,env=env)
 # Keep one source ID in the inventory and a distinct media cache for each cut.
 for i,e in enumerate(events):
  if e.get('clip'):
   e['sourceClip']=e['clip'];e['clip']=f'v{i+1:06d}'
 write('photos.json',images);write('cuts.json',events)
 import render
 with sources.resolve(bool(db['phone'] and any(e.get('clip') for e in events)),target) as take:
  for index,e in enumerate(events):
   if e.get('clip'):
    with take(db['assets'][e['sourceClip']],True) as src:extract(src,e)
    widths[index]=(Path('raw')/(e['clip']+'.yuv')).stat().st_size//(round(e['duration']*24)*1620)
   render.render(index)
   if e.get('clip'):(Path('raw')/(e['clip']+'.yuv')).unlink()
 from finish import finish
 dur=sum(e['duration'] for e in events)
 finish(events,list(range(len(events))),story.get('music',[[0,dur,0,0]]),'mix','影片.mp4')
 sp.run([F,'-v','error','-xerror','-nostdin','-i','影片.mp4','-map','0:v:0','-map','0:a:0','-f','null','-'],check=True)
 checks.check_output(events,widths,'影片.mp4')
 for p in Path('raw').iterdir():
  if re.fullmatch(r'v[0-9]+\.(yuv|pcm)',p.name):p.unlink()
def main():
 parser=argparse.ArgumentParser();c=parser.add_subparsers(dest='cmd',required=True)
 for name in ['scan','cards','audit','make']:
  q=c.add_parser(name);q.add_argument('inventory',type=Path)
  if name=='scan':
   g=q.add_mutually_exclusive_group(required=True)
   g.add_argument('--phone',action='store_true');g.add_argument('--source',nargs='+',type=Path)
   for key in ('start','end'):q.add_argument('--'+key,required=True,type=dt.date.fromisoformat)
  if name in ('audit','make'):
   q.add_argument('plan',type=Path);q.add_argument('story',type=Path)
  if name=='make':q.add_argument('images',type=Path)
  if name in ('cards','make'):q.add_argument('folder',type=Path)
 a=parser.parse_args()
 if a.cmd=='scan':scan(a);return
 if a.cmd=='cards':cards(a);return
 plan=read(a.plan);db=read(a.inventory);story=read(a.story)
 stats=audit(plan,db,story)
 events=panel_plan(story['shots'])
 issues=checks.claims(story,events)+checks.transitions(events)
 print(json.dumps(dict(stats,review=issues),ensure_ascii=False),flush=True)
 need(not issues,'请先修正人物或连续镜头问题，或使用 board.py 查看分镜详情')
 if a.cmd=='make':build(a,story,db)
if __name__=='__main__':main()

