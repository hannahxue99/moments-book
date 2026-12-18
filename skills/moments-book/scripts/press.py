import os, subprocess, io, json, html, shutil, base64
from pathlib import Path
from PIL import Image
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from pypdf import PdfReader
import pypdfium2 as pdfium
from sources import reader,resolve,HERE
from curate import need

def layout(payload):
    r=subprocess.run(['node',str(HERE/'layout.cjs')],input=json.dumps(payload),text=True,stdout=subprocess.PIPE,check=True)
    return json.loads(r.stdout)

def prepare(work,tmp,db,payload,full):
    imgs={};missing=[]
    for k in payload['photos']:imgs[k]=work/'thumb'/(k+'.jpg')
    if full:
        with reader() as read,resolve(db['phone'],work) as take:
            for k,p in payload['photos'].items():
                dest=tmp/(k+'.jpg')
                try:
                    with take(db['assets'][k],True) as src:
                        out=read(src,dest,'full')
                except (OSError,EOFError):
                    missing.append(k);continue
                if 'error' in out:missing.append(k);continue
                with Image.open(dest) as im:
                    w,h=im.size
                need(abs((w/h)/(p['w']/p['h'])-1)<.025,'原片和缩略图比例不符，需检查方向或编辑版本 '+k)
                p.update(w=w,h=h,unknownSize=False)
                imgs[k]=dest
    return imgs,missing

def proof(plan,payload,missing,full):
    issues=[]
    for pg in plan['pages']:
        for k,box in zip(pg['ids'],pg['boxes']):
            p=payload['photos'][k];x,y,w,h=box['rect'];u,v,a,b=box['crop']
            need(abs(w/h/(p['w']/p['h']*a/b)-1)<.025,'照片变形')
            for X,Y,W,H in p.get('faces',[]):
                need(X>=u-.001 and X+W<=u+a+.001 and Y>=v-.001 and Y+H<=v+b+.001,'人脸超出画框 '+k)
            ppi=None if p.get('unknownSize') else int(min(p['w']*a/w,p['h']*b/h)*25.4)
            box['ppi']=ppi
            if k in missing or ppi is None or ppi<300:
                issues.append(dict(page=pg['num'],id=k,ppi=ppi,missing=k in missing))
    plan.update(issues=issues,ready=full and not issues)
    return plan['ready']

def render(out,plan,imgs):
    ready=plan['ready']
    name='印刷版.pdf' if ready else '校样.pdf'
    dest=out/name
    from runtime_info import font_spec
    for family in ('F','B'):
        font,index=font_spec(family=='B')
        pdfmetrics.registerFont(TTFont(family,font,subfontIndex=index))
    c=Canvas(str(dest),pagesize=(206*mm,276*mm),trimBox=tuple(i*mm for i in (3,3,203,273)),
             bleedBox=(0,0,206*mm,276*mm),pageCompression=1)
    c.setTitle(plan['pages'][0]['title'])
    ink='#123d35'
    gold='#deb980';cream='#f9f6ee'
    def line(x,y,end,color):
        c.setStrokeColor(HexColor(color));c.setLineWidth(.55);c.line(x*mm,(270-y)*mm,end*mm,(270-y)*mm)
    def text(s,x,y,sz,width,color,align='left',f='F'):
        s=' '.join((s or '').split())
        if not s:return
        need(all(ord(ch) in pdfmetrics.getFont(f).face.charWidths for ch in s),'标题含字体不支持的字符，请换字')
        sz=min(sz,width*mm*sz/max(1,pdfmetrics.stringWidth(s,f,sz)))
        need(sz>=8,'标题过长，请精简')
        c.setFillColor(HexColor(color));c.setFont(f,sz)
        {'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align](x*mm,(270-y)*mm,s)
    for pg in plan['pages']:
        c.saveState();c.translate(3*mm,3*mm)
        n=pg['num'];kind=pg['type'];inside=kind=='page'
        c.setFillColor(HexColor(cream if inside else ink))
        c.rect(-3*mm,-3*mm,206*mm,276*mm,fill=1,stroke=0)
        if inside:
            x=10.5 if n%2 else 7.5
            text(pg['title'],x,12.5,17,94,ink,f='B')
            if pg.get('sub')!=pg['title']:text(pg.get('sub'),x+182,12.4,11,84,'#775437','right')
            line(x,15.7,x+182,'#c9bfa9')
            text(str(n).zfill(2),x+182 if n%2 else x,264,10,24,ink,'right' if n%2 else 'left')
        elif kind in ('front','back'):
            top=kind=='front'
            text(pg.get('sub'),100,18 if top else 240,13,158,gold,'center')
            text(pg['title'],100,37 if top else 253,32 if top else 20,174,cream,'center','B')
        else:
            line(89,108,111,gold)
            text(pg['title'],100,132,26,170,cream,'center','B')
            text(pg.get('sub'),100,149,13,165,gold,'center')
        for k,box in zip(pg['ids'],pg['boxes']):
            x,y,w,h=box['rect'];u,v,a,b=box['crop']
            c.saveState();clip=c.beginPath();clip.rect(x*mm,(270-y-h)*mm,w*mm,h*mm)
            c.clipPath(clip,stroke=0)
            c.drawImage(str(imgs[k]),(x-u*w/a)*mm,(270-y-(1-v)*h/b)*mm,w/a*mm,h/b*mm)
            c.restoreState()
        if not ready:text('校样 · 请勿送印',100,264,9,80,'#975437' if inside else gold,'center')
        c.restoreState();c.showPage()
    c.save()
    doc=PdfReader(dest)
    need(len(doc.pages)==len(plan['pages']),'PDF 页数有误')
    for pg in doc.pages:
        for key,bounds in [('/TrimBox',(3,3,203,273)),('/BleedBox',(0,0,206,276)),('/MediaBox',(0,0,206,276))]:
            need(all(abs(float(x)/mm-y)<.01 for x,y in zip(pg[key],bounds)),'印刷尺寸不匹配')
    return dest

def flip(pdf,title,mobile_path=None):
    doc=pdfium.PdfDocument(str(pdf));pages=[]
    for i in range(len(doc)):
        page=doc[i];img=page.render(scale=1.55,crop=(3*mm,)*4).to_pil().convert('RGB')
        need(any(b-a>10 for a,b in img.getextrema()),'有空白页')
        buf=io.BytesIO();img.save(buf,'JPEG',quality=86,optimize=True)
        pages.append('data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode())
        page.close()
    doc.close()
    if mobile_path is not None:
        from selected import write_mobile
        write_mobile(mobile_path,title,pages,['']*len(pages),[None]*len(pages))
    return flip_html(pages,title)

def flip_html(pages,title):
    """Embed every page in one independent offline book."""
    need(len(pages)>=2 and len(pages)%2==0,'请核对封面、内页和封底的页数')
    need(all(p.startswith('data:image/jpeg;base64,') for p in pages),'书页须内嵌本机 JPEG')
    with Image.open(io.BytesIO(base64.b64decode(pages[0].split(',',1)[1],validate=True))) as image:
        width,height=image.size
    template=(HERE.parent/'assets'/'flipbook.html').read_text(encoding='utf-8')
    return (template.replace('__COUNT__',str(len(pages)))
            .replace('__WIDTH__',str(width)).replace('__HEIGHT__',str(height))
            .replace('__PAGES__',json.dumps(pages,separators=(',',':')).replace('<', r'\u003c'))
            .replace('__TITLE__',html.escape(title)))
