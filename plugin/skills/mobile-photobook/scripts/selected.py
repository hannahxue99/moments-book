"""Private, attachment-only editions. Python 3.10+ and Pillow. No networking."""
import argparse, base64, datetime, hashlib, html, json, os, re, tempfile, warnings
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass
warnings.filterwarnings('error',category=Image.DecompressionBombWarning)
ROOT=Path(__file__).resolve().parents[1]
W,H=1200,1620
INK='#253f4b'
PAPER='#fbf8f1'
GOLD='#b27446'

def need(ok,msg):
    if not ok: raise ValueError(msg)

def save(p,x):
    with p.open('x',encoding='utf-8') as f:
        json.dump(x,f,ensure_ascii=False,indent=2)

def read(p):
    return json.loads(p.read_text(encoding='utf-8'))

def emit(x):
    print(json.dumps(x,ensure_ascii=False),flush=True)

def clean(s):
    need(isinstance(s,str),'标题须是文字')
    s=' '.join(s.split())
    need(0<len(s)<=40,'请使用 1 到 40 个字符的简短标题')
    return s

def inspect(path):
    with Image.open(path) as src:
        need(src.format in {'JPEG','PNG','WEBP','HEIF','AVIF','MPO','TIFF','BMP','GIF'},'unsupported')
        x=src.getexif()
        when=None
        try:
            value=x.get_ifd(0x8769).get(36867) or x.get(36867)
            when=datetime.datetime.strptime(str(value)[:19],'%Y:%m:%d %H:%M:%S')
        except (ValueError,TypeError,KeyError,OSError):pass
        img=ImageOps.exif_transpose(src)
        if 'A' in img.getbands() or 'transparency' in img.info:
            a=img.convert('RGBA')
            img=Image.new('RGB',img.size,'white')
            img.paste(a,mask=a.getchannel('A'))
        img=img.convert('RGB')
        img.info.clear()
        return img,when

def scan(work,paths):
    need(paths,'请在本次任务中附加照片')
    need(all(not p.is_symlink() and p.is_file() for p in paths),
         '只能指定本次附件的实际文件，不接受链接或整个目录')
    work.mkdir(mode=0o700,parents=True,exist_ok=False)
    cache=work/'private'
    cache.mkdir()
    unique={}; photos={}; errors=[]; duplicates=[]; total=0
    for n,p in enumerate(paths,1):
        pid=f'p{n:03d}'
        total+=p.stat().st_size
        try:
            im,dt=inspect(p)
        except (ValueError,TypeError,OverflowError,EOFError,OSError,SyntaxError,Image.DecompressionBombError,Image.DecompressionBombWarning) as ex:
            errors.append(dict(id=pid,reason=type(ex).__name__))
            continue
        digest=hashlib.sha256(str(im.size).encode())
        for y in range(0,im.height,128):
            digest.update(im.crop((0,y,im.width,min(y+128,im.height))).tobytes())
        key=digest.digest()
        if key in unique:
            duplicates.append([pid,unique[key]])
            continue
        unique[key]=pid
        w,h=im.size
        im.thumbnail((1750,1750),Image.Resampling.LANCZOS)
        im.save(cache/(pid+'.jpg'),'JPEG',quality=93,optimize=True)
        photos[pid]=dict(id=pid,width=w,height=h,when=dt)
    dated=[r['when'] for r in photos.values() if r['when'] is not None]
    rows=list(photos.values())
    if len(dated)==len(rows):
        rows.sort(key=lambda r:r['when'])
    for row in rows:
        dt=row.pop('when')
        row['relativeDay']=(dt.date()-min(dated).date()).days if dt else None
    report=dict(received=len(paths),bytes=total,unique=len(rows),duplicates=duplicates,
                failed=errors,order='capture' if rows and len(dated)==len(rows) else 'attachment',
                noCaptureTime=len(rows)-len(dated))
    save(work/'candidates.json',dict(report=report,photos=rows))
    emit(report)

def font(size):
    # A browser can render the original titles even on a host without CJK fonts.
    for f,i in [(os.environ.get('PHOTOBOOK_FONT'),0),('/System/Library/Fonts/Supplemental/Songti.ttc',1),
                ('/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc',2),
                ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',2),
                ('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',0),
                ('/usr/share/fonts/truetype/arphic/uming.ttc',0),
                ('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',0)]:
        if f and Path(f).is_file():
            try:return ImageFont.truetype(f,size,index=i)
            except OSError:continue
    try:return ImageFont.load_default(size=size)
    except TypeError:return ImageFont.load_default()

def fit(box,ratio):
    x,y,w,h=box
    sw=min(w,h*ratio);sh=sw/ratio
    return (round(x+(w-sw)/2),round(y+(h-sh)/2),max(1,round(sw)),max(1,round(sh)))

def divide(box,r1,r2,vertical):
    x,y,w,h=box
    gap=18
    if vertical:
        a=(h-gap)*r2/(r1+r2)
        return (x,y,w,a),(x,y+a+gap,w,h-a-gap)
    a=(w-gap)*r1/(r1+r2)
    return (x,y,a,h),(x+a+gap,y,w-a-gap,h)

def grid(rs,box):
    if len(rs)==1:return [fit(box,rs[0])]
    opts=[]
    for v in (False,True):
        if len(rs)==2:
            opts.append([fit(b,r) for b,r in zip(divide(box,*rs,v),rs)])
        else:
            for reverse in (False,True):
                r=rs[::-1] if reverse else rs
                sub=r[1]+r[2] if v else 1/(1/r[1]+1/r[2])
                a,b=divide(box,r[0],sub,v)
                c,d=divide(b,r[1],r[2],not v)
                if reverse:
                    x,y,w,h=box
                    def mirror(q):
                        l,t,u,z=q
                        return 2*x+w-l-u,2*y+h-t-z,u,z
                    boxes=[mirror(q) for q in (d,c,a)]
                else:boxes=[a,c,d]
                opts.append([fit(q,t) for q,t in zip(boxes,rs)])
    def score(q):
        areas=[w*h for _,_,w,h in q]
        return sum(areas)+.55*min(areas)
    return max(opts,key=score)

def plan_pages(groups,cap):
    pages=[]
    for g in groups:
        keys=g['ids'];heading=g['title']
        for j in range(0,len(keys),cap):pages.append((heading,keys[j:j+cap]))
    if len(pages)%2:
        j=max(range(len(pages)),key=lambda j:len(pages[j][1]))
        t,keys=pages[j]
        if len(keys)>1:pages[j:j+1]=[(t,keys[:-1]),(t,keys[-1:])]
        else:pages.append(('',[]))
    return pages

def make(work,version,plan,title,cap):
    data=read(work/'candidates.json')
    cards=data['photos'];ratios={r['id']:r['width']/r['height'] for r in cards}
    need(cards,'没有可读的图片，请检查附件格式及 HEIC 支持')
    recipe=read(plan) if plan else {}
    title=clean(recipe.get('title',title))
    groups=recipe.get('groups',[dict(title=title,ids=list(ratios))])
    for g in groups:
        g['title']=clean(g['title'])
        need(isinstance(g['ids'],list) and g['ids'],'章节不能为空')
    ids=[k for g in groups for k in g['ids']]
    excluded=recipe.get('exclude',[])
    need(len(ids)>0 and sorted(ids+excluded)==sorted(ratios),'每一张有效照片须在章节或排除清单中恰好出现一次')
    front=recipe.get('front',ids[0]);back=recipe.get('back',ids[-1])
    need(front in ids and back in ids,'封面和封底须选自入册照片')
    need(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}',version),'版本名不合法')
    output=work/version
    need(not output.exists(),'已有此版本，请另存')
    if cap is None:cap=1 if len(ids)<=4 else 2 if len(ids)<=24 else 3
    pages=[(title,[front])]+plan_pages(groups,cap)+[(clean(recipe.get('end','下一次，再见')),[back])]
    need(len(pages)%2==0,'页数应为偶数')
    with tempfile.TemporaryDirectory(dir=work) as td:
        tmp=Path(td);result=tmp/'fin';result.mkdir()
        images=[];texts=[];fallback=[];pdfimages=[]
        for j,(text,keys) in enumerate(pages):
            outer=j in (0,len(pages)-1)
            im=Image.new('RGB',(W,H),PAPER);d=ImageDraw.Draw(im)
            area=(66,250,1068,1270) if outer else (62,165,1076,1348)
            rects=grid([ratios[k] for k in keys],area) if keys else []
            for k,(x,y,w,h) in zip(keys,rects):
                with Image.open(work/'private'/(k+'.jpg')) as img:
                    im.paste(img.resize((w,h),Image.Resampling.LANCZOS),(x,y))
            d.line((66,211 if outer else 127,1134,211 if outer else 127),'#c5b59c',2)
            d.ellipse((588,1539,612,1563),GOLD)
            if not outer and keys:
                d.text((1134,1554),f'{j+1:02}',font=font(27),fill=INK,anchor='rm')
            if not keys:
                for a in range(3):d.ellipse((550+a*44,810,561+a*44,821),GOLD)
            size=76 if outer else 50
            f=font(size)
            if d.textlength(text,font=f)>1060:
                size=max(18,int(1050*size/d.textlength(text,font=f)));f=font(size)
            align=(600,119 if outer else 72)
            try:
                unsupported=any(ord(c)>127 and bytes(f.getmask(c))==bytes(f.getmask(chr(0x10FFFF))) for c in text)
            except Exception:unsupported=True
            texts.append([text,size,align[1]] if unsupported else None)
            if not unsupported:d.text(align,text,fill=INK,font=f,anchor='mm')
            else:fallback.append(j+1)
            from io import BytesIO
            buf=BytesIO()
            im.save(buf,'JPEG',quality=86,optimize=True)
            images.append('data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode())
            if unsupported:
                label='MOMENTS BOOK' if outer else 'MOMENTS BOOK   /   '+str(j+1).zfill(2)
                d.text(align,label,font=font(42),fill=INK,anchor='mm')
            if j==0:
                preview=im.copy()
                preview.thumbnail((540,729),Image.Resampling.LANCZOS)
                preview.save(result/'cover.jpg',quality=88)
            jpeg=tmp/(str(j)+'.jpg')
            im.save(jpeg,quality=89)
            pdfimages.append(jpeg)
        # Embed JPEG streams directly to keep memory bounded on long albums.
        pdf(result/'album.pdf',pdfimages)
        write_html(result,title,pages,images,texts)
        save(result/'edition.json',dict(title=title,front=front,back=back,groups=groups,exclude=excluded,pageNumbering='cover-1',pages=pages))
        result.rename(output)
    emit(dict(selected=len(ids),pages=len(pages),pdfFallbackHeadings=fallback,version=version))

def write_html(result,title,pages,images,texts):
    """Use identical page images for static mobile and interactive desktop readers."""
    need(len(images)==len(pages)==len(texts) and images,'书页与标题数量不匹配')
    write_mobile(result/'album-mobile.html',title,images,[item[0] for item in pages],texts)
    write_mac(result,title,images,texts)

def write_mobile(path,title,images,labels,texts):
    """Write a self-contained document that also works with JavaScript disabled."""
    need(len(labels)==len(images)==len(texts) and images,'书页与标题数量不匹配')
    mobile=(ROOT/'assets/mobile.html').read_text(encoding='utf-8')
    header,footer=mobile.split('__PAGES__')
    header=header.replace('__COUNT__',str(len(images))).replace('__TITLE__',html.escape(title))
    with path.open('x',encoding='utf-8') as out:
        out.write(header)
        for n,(label,src,missing) in enumerate(zip(labels,images,texts),1):
            caption=html.escape(label)
            alt=f'第 {n} 页'+(' · '+caption if label and not missing else '')
            out.write('<figure>')
            if missing:
                out.write(f'<figcaption>{caption}</figcaption>')
            out.write(f'<img width="100%" alt="{alt}" src="{src}"></figure>\n')
        out.write(footer)

def write_mac(result,title,images,texts):
    fallback=any(texts)
    tpl=(ROOT/'assets/flipbook.html').read_text(encoding='utf-8')
    if fallback:
        captions=json.dumps(texts,ensure_ascii=True).replace('<',r'\u003c')
        tpl=tpl.replace('const pages=', 'const headings='+captions+';const pages=')
        tpl=tpl.replace('s.append(image);', '''s.append(image);if(headings[n]){const [label,sz,y]=headings[n],h=document.createElement('span');h.textContent=label;h.style.cssText="position:absolute;top:"+(y/16.2)+"%;left:50%;transform:translate(-50%,-50%);white-space:nowrap;font:600 "+(w*sz/1200)+"px serif;color:#253f4b";s.append(h)}''')
    tpl=tpl.replace('__WIDTH__',str(W)).replace('__HEIGHT__',str(H)).replace('__COUNT__',str(len(images))).replace('__PAGES__',json.dumps(images)).replace('__TITLE__',html.escape(title))
    (result/'album-mac.html').write_text(tpl,encoding='utf-8')

def pdf(out,files):
    # Each page has one full-page RGB image. No original EXIF or filesystem paths.
    with out.open('xb') as f:
        offsets=[0]
        def block(text):f.write(text.encode('ascii'))
        def obj(body,binary=None):
            offsets.append(f.tell());block(f'{len(offsets)-1} 0 obj\n{body}')
            if binary is not None:
                block('\nstream\n');f.write(binary);block('\nendstream')
            block('\nendobj\n')
        block('%PDF-1.4\n')
        obj('<< /Type /Catalog /Pages 2 0 R >>')
        obj('<< /Type /Pages /Count %d /Kids [%s] >>'%(len(files),' '.join(f'{4+i*2} 0 R' for i in range(len(files)))))
        content=b'q 600 0 0 810 0 0 cm /Im Do Q'
        obj('<< /Length %d >>'%len(content),content)
        for i,p in enumerate(files):
            obj('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 810] /Contents 3 0 R /Resources << /XObject << /Im %d 0 R >> >> >>'%(5+i*2))
            obj('<< /Type /XObject /Subtype /Image /Width 1200 /Height 1620 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>'%p.stat().st_size,p.read_bytes())
        xref=f.tell()
        block(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n')
        for off in offsets[1:]:block(f'{off:010d} 00000 n \n')
        block(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n')

if __name__=='__main__':
    os.umask(0o077)
    parser=argparse.ArgumentParser(allow_abbrev=False)
    commands=parser.add_subparsers(dest='action',required=True)
    s=commands.add_parser('scan',allow_abbrev=False)
    s.add_argument('work',type=Path);s.add_argument('files',nargs='+',type=Path)
    m=commands.add_parser('make',allow_abbrev=False)
    m.add_argument('work',type=Path);m.add_argument('--title',default='时光成册');m.add_argument('--plan',type=Path)
    m.add_argument('--version',default='v1');m.add_argument('--cap',choices=[1,2,3],type=int)
    args=parser.parse_args()
    if args.action=='scan':scan(args.work,args.files)
    else:make(args.work,args.version,args.plan,args.title,args.cap)

