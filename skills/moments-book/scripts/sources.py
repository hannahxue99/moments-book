import os, sys, subprocess, json, hashlib, tempfile, datetime as dt
from pathlib import Path
from contextlib import contextmanager

from runtime_info import cloud
HERE=Path(__file__).resolve().parent
EXT={'.jpg','.jpeg','.heic','.heif','.avif','.png','.webp','.tif','.tiff','.bmp'}

def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()

def build():
    files=['main.swift','Observations.swift','compile.sh']
    # Prefer a per-user temp directory so the skill can run in workspace sandboxes.
    cache=Path(tempfile.gettempdir())/('photobook-'+str(os.getuid()))
    cache.mkdir(mode=0o700,exist_ok=True)
    if cache.is_symlink() or cache.stat().st_uid!=os.getuid() or cache.stat().st_mode&0o077:
        raise ValueError('不安全的编译缓存')
    dest=cache/digest(''.join((HERE/f).read_text() for f in files)+os.uname().release)
    if not dest.exists():
        env=dict(os.environ,D=str(cache))
        if Path('/Library/Developer/CommandLineTools').is_dir():
            env['DEVELOPER_DIR']='/Library/Developer/CommandLineTools'
        tmp=dest.with_suffix('.'+str(os.getpid()))
        subprocess.run(['sh','compile.sh',*files[:2],'-o',str(tmp)],cwd=HERE,env=env,check=True)
        tmp.replace(dest)
    return dest

@contextmanager
def reader():
    if cloud():
        from attachment_reader import read
        yield read
        return
    with subprocess.Popen([build()],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
        def request(path,dest=None,mode=''):
            data={'path':str(path),'mode':mode}
            if dest:data['dest']=str(dest)
            proc.stdin.write(json.dumps(data)+'\n')
            proc.stdin.flush()
            line=proc.stdout.readline()
            if not line:raise RuntimeError('本机图像读取服务退出，检查系统权限或关闭 Vision 重试')
            return json.loads(line)
        try:yield request
        finally:proc.stdin.close()

def meta(size,mtime):
    return dict(size=int(size),mtime=int(mtime))
def stat(path):
    a=Path(path).stat()
    return meta(a.st_size,a.st_mtime_ns)
def remote(u,path):
    st=u.entries(path,True)
    return meta(st['st_size'],st['st_mtime'])

def walk(root):
    if root.is_file():
        if root.suffix.lower() in EXT:yield root
        return
    if not root.is_dir():raise ValueError('来源目录不可用')
    if root.suffix.lower() in ('.photoslibrary','.photolibrary'):
        raise ValueError('图库包需要明确指定本地 originals 目录，不能把整个包作为来源')
    def fail(e):raise e
    for base,dirs,files in os.walk(root,onerror=fail):
        dirs[:]=sorted(x for x in dirs if not x.startswith('.') and not x.lower().endswith(('.app','.photoslibrary','.photolibrary','.bundle')) and not (Path(base)/x).is_symlink())
        for f in sorted(files):
            p=Path(base)/f
            if not f.startswith('.') and p.suffix.lower() in EXT and not p.is_symlink() and p.is_file():
                yield p

def assets(args):
    if args.phone:
        if cloud():raise ValueError('云端不支持 USB，请使用已附加的任务文件')
        from usb import USB
        u=USB()
        try:
            for d in sorted(u.entries('/DCIM')):
                if d.startswith('.') or not d[:3].isdigit():continue
                for name in sorted(u.entries('/DCIM/'+d)):
                    if Path(name).suffix.lower() not in EXT:continue
                    p='/DCIM/'+d+'/'+name
                    yield dict(path=p,device=u.device,source='device-mtime',**remote(u,p))
        finally:u.close()
    else:
        seen=set()
        with reader() as read:
            for root in args.source:
                for p in walk(root):
                    if p in seen:continue
                    seen.add(p)
                    yield dict(path=str(p),**stat(p),**read(p))

def scan(args):
    a,b=args.start,args.end
    if args.year:
        if a or b:raise ValueError('年份和起止日期请分别使用')
        a,b=dt.date(args.year,1,1),dt.date(args.year,12,31)
    if a and b and b<a or args.margin<0:raise ValueError('日期范围不合法')
    book=os.urandom(8).hex()
    rows={}
    total=0
    for r in assets(args):
        total+=1
        try:when=dt.datetime.fromisoformat(r.get('capture',''))
        except ValueError:when=dt.datetime.fromtimestamp(r['mtime']/1e9)
        gap=max((a-when.date()).days if a else 0,(when.date()-b).days if b else 0,0)
        if gap>args.margin:continue
        k='p'+digest(book+r.get('device','')+r['path'])[:12]
        if k in rows:raise ValueError('照片编号冲突')
        r.update(stamp=when.isoformat(),edge=gap>0)
        r.setdefault('source','mtime')
        rows[k]=r
    main=[r for r in rows.values() if not r['edge']]
    s=dict(scanned=total,count=len(main),bytes=sum(r['size'] for r in main),
           uncertainDates=sum(r['source']!='EXIF' for r in main),nearby=len(rows)-len(main),
           nearbyBytes=sum(r['size'] for r in rows.values() if r['edge']),unreadable=sum('error'in r for r in rows.values()))
    return dict(book=book,stats=s,assets=rows,year=str(args.year or ''),event=args.event or '',phone=args.phone)

@contextmanager
def resolve(phone,work):
    usb=None
    if phone:
        if cloud():raise ValueError('云端不支持 USB，请使用已附加的任务文件')
        from usb import USB
        usb=USB()
    @contextmanager
    def take(r,full):
        path=r['path']
        expected=meta(r['size'],r['mtime'])
        if not phone:
            if stat(path)!=expected:raise ValueError('原片有变动，重新盘点')
            yield Path(path)
            if stat(path)!=expected:raise ValueError('读取期间原片有变动')
        else:
            if usb.device!=r['device'] or remote(usb,path)!=expected:raise ValueError('手机或原片不匹配')
            src=path if full else '/PhotoData/Thumbnails/V2'+path+'/5005.JPG'
            with tempfile.TemporaryDirectory(dir=work) as t:
                file=Path(t)/('input'+(Path(path).suffix if full else '.jpg'))
                file.write_bytes(usb.read(src))
                if full and (file.stat().st_size!=r['size'] or remote(usb,path)!=expected):raise ValueError('传输不完整')
                yield file
    try:yield take
    finally:
        if usb:usb.close()

