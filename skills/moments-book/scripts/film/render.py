from pathlib import Path
from PIL import Image,ImageOps,ImageFont,ImageDraw,ImageFilter
import concurrent.futures as cf,subprocess as sp,os,json,sys
F=os.environ.get('FF','ffmpeg')
def read(p):return json.loads(Path(p).read_text())
events=read('cuts.json'); paths=read('photos.json');seg=Path('seg');seg.mkdir(exist_ok=True)
size=(1920,1080);dark=(21,40,43);cream=(248,240,222);gold=(213,174,114)
def convert(im):
 return sp.run([F,'-nostdin','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-i','pipe:0','-filter_threads','1','-vf','scale=out_color_matrix=bt709:out_range=tv','-threads','1','-pix_fmt','yuv420p','-f','rawvideo','pipe:1'],input=im.tobytes(),stdout=sp.PIPE,check=True).stdout
def font(s,b=6):
 from runtime_info import font_spec
 path,idx=font_spec(b==1)
 return ImageFont.truetype(path,s,index=idx)
def photo(k):
 with Image.open(paths[k]) as im:
  im.draft('RGB',(900,900))
  return ImageOps.exif_transpose(im).convert('RGB')
def bg(im):
 small=ImageOps.fit(im,(120,68),method=Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(8))
 return Image.blend(small,Image.new('RGB',small.size,(12,24,27)),.69).resize(size,Image.Resampling.BICUBIC)
def put(canvas,im,rect):
 x,y,w,h=rect;item=ImageOps.contain(im,(round(w),round(h)),method=Image.Resampling.LANCZOS)
 left=round(x+(w-item.width)/2);top=round(y+(h-item.height)/2)
 assert left>=0 and top>=0 and left+item.width<=1920 and top+item.height<=1080
 canvas.paste(item,(left,top))
def put_support(canvas,im,rect,vw,count):
 # One area budget for every still visible alongside the active video.
 from math import sqrt
 x,y,w,h=rect
 if count not in (1,2) or not 0<vw<1080:raise ValueError('配照数量或录像宽度无效')
 scale=min(w/im.width,h/im.height,sqrt(vw*1080*.28/(count*im.width*im.height)))
 sw,sh=max(1,int(im.width*scale)),max(1,int(im.height*scale))
 if 3*sw*sh*count>vw*1080:raise ValueError('配照面积超限')
 put(canvas,im,(x+(w-sw)/2,y+(h-sh)/2,sw,sh))
def row(canvas,ims,x,w,h):
 asp=[i.width/i.height for i in ims];gap=16
 ht=min(h,(w-gap*(len(ims)-1))/sum(asp))
 x+=(w-ht*sum(asp)-gap*(len(ims)-1))/2
 for im,a in zip(ims,asp):
  put(canvas,im,(x,(1080-ht)/2,a*ht,ht));x+=a*ht+gap
def overlay(e,cx):
 layer=Image.new('RGBA',size);d=ImageDraw.Draw(layer);s=e['text']
 if e['kind']=='tag':
  for i in range(360):
   d.line((0,720+i,1919,720+i),fill=(4,15,18,round(155*(i/360)**1.6)))
  d.rectangle((96,926,101,984),fill=gold)
  d.text((130,956),s,font=font(56,1),anchor='lm',fill=cream)
 else:
  scale=min(102,int((2*cx-120)/len(s)))
  cy=555 if e['line'] else 520
  if e['line']:
   line=e['line']
   sub=ImageFont.truetype('/System/Library/Fonts/Supplemental/Baskerville.ttc',78) if line.isdigit() and Path('/System/Library/Fonts/Supplemental/Baskerville.ttc').is_file() and os.environ.get('PHOTOBOOK_RUNTIME')!='cloud' else font(45)
   d.text((cx,cy-125),line,font=sub,anchor='mm',fill=gold)
  d.text((cx,cy),s,font=font(scale,1),anchor='mm',fill=cream)
  d.line((cx-62,cy+114,cx+62,cy+114),fill=gold,width=3)
 alpha=layer.getchannel('A')
 return convert(layer.convert('RGB'))+alpha.tobytes()+alpha.resize((960,540),Image.Resampling.BOX).tobytes()*2
def portrait_bg(e,raw,w,n):
 # Freeze a reduced frame for the side areas to avoid peripheral motion.
 cache=seg/('ambient-%06d-%04d.png'%(e['panelStart'],w))
 if cache.exists():
  with Image.open(cache) as f:small=f.convert('RGB')
 else:
  with raw.open('rb') as f:
   f.seek((n*2//5)*w*1620)
   planes=[Image.frombytes('L',(w//k,1080//k),f.read(w*1080//(k*k))).resize((320,480),Image.Resampling.BILINEAR) for k in [1,2,2]]
  im=Image.merge('YCbCr',planes).convert('RGB')
  small=im.crop((0,68,320,412)).resize((320,180),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(4.7))
  small=Image.blend(small,Image.new('RGB',small.size,(8,27,31)),.56)
  small.save(cache)
 return small.resize(size,Image.Resampling.BICUBIC)

def render(j):
 e=events[j];n=round(e['duration']*24)
 out=seg/f'{j:03}.mp4'
 if out.exists():return
 tmp=out.with_suffix('.part.mp4')
 ims=list(map(photo,e['photos']));key=e.get('clip','');raw=Path('raw')/(key+'.yuv')
 vw=raw.stat().st_size//(n*1620) if key else 0
 assert 0<=vw<=1920 and vw%2==0 and n>=24
 left=0;cx=540
 chapter=e['kind'] in ('opening','closing','chapter')
 zoom=0 if vw else (.032 if j%2==0 else -.031)
 if e.get('albumPage'):
  from album_page import compose
  canvas,left,boxes=compose(ims,vw,e['text'],e['albumPage'])
  e=dict(e,text='')
 elif e.get('sideFrames'):
  canvas=Image.new('RGB',size,dark);left=(1920-vw)//4*2;cx=left//2
  for side in (0,1):
   with Image.open(Path('raw')/f'{key}-side{side}.png') as im:
    put_support(canvas,im,(22 if side==0 else left+vw+22,18,left-44,900 if chapter else 1044),vw,2)
  if chapter and e['text']:
   draw=ImageDraw.Draw(canvas)
   draw.text((cx,991),e['text'],font=font(min(50,(left-50)//len(e['text'])),1),anchor='mm',fill=cream)
   e=dict(e,text='')
 elif chapter:
  canvas=Image.new('RGB',size,dark)
  if vw:
   assert 0<vw<=1000 and not ims
   left=(1920-vw)//4*2;cx=left//2
   canvas=portrait_bg(e,raw,vw,n)
   canvas.paste(Image.blend(canvas.crop((0,0,left,1080)),Image.new('RGB',(left,1080),dark),.60),(0,0))
   assert not e['line'] or (len(e['line'])*45<left-30 if not e['line'].isdigit() else len(e['line'])*55<left-30), '竖片副标题过长，请缩短' 
  else:
   assert len(ims)==1
   box=(865,90,990,900) if ims[0].width>ims[0].height else (1010,48,812,984)
   cx=box[0]//2+16;put(canvas,ims[0],box)
 elif vw==1920:
  assert not ims
  canvas=Image.new('RGB',size,dark)
 elif vw:
  left=(1920-vw)//4*2
  canvas=Image.new('RGB',size,dark) if len(ims)==2 else portrait_bg(e,raw,vw,n)
  if ims:
   if len(ims)==2:put_support(canvas,ims[0],(22,18,left-44,1044),vw,len(ims))
   put_support(canvas,ims[-1],(left+vw+22,18,1920-left-vw-44,1044),vw,len(ims))
 else:
  canvas=bg(ims[0]);assert 1<=len(ims)<=3
  if len(ims)==3 and sum(i.width/i.height for i in ims)>3.1:
   ims.sort(key=lambda i:i.width/i.height,reverse=True)
   w=min(740,max(514,round(490*max(i.width/i.height for i in ims[1:]))))
   put(canvas,ims[0],(44,32,1814-w,1016))
   for a,i in enumerate(ims[1:]):put(canvas,i,(1876-w,32+516*a,w,500))
  else:row(canvas,ims,40,1840,1020)
 b=seg/f'{j}.bg';o=seg/f'{j}.ov';b.write_bytes(convert(canvas))
 if e['text']:o.write_bytes(overlay(e,cx))
 fi=round(e['fade']*24) if j==0 else round(e['fade']*13)
 fo=min(32,n//3) if j==len(events)-1 else round(events[j+1]['fade']*12)
 if e.get('whole'):fi=fo=0
 cmd=['./motion',n,vw,left,zoom,.5,.5,fi,fo,b,raw,int(bool(e['text'])),o,int(e['kind']=='closing')]
 if e.get('panelSwap'):
  cmd.append(seg/f'{j-1}.bg')
 with sp.Popen(list(map(str,cmd)),stdout=sp.PIPE) as p:
  enc=sp.Popen([F,'-nostdin','-y','-v','error','-f','rawvideo','-pix_fmt','yuv420p','-s','1920x1080','-r','24','-i','pipe:0','-an','-c:v','libx264','-threads','3','-preset','veryfast','-crf','19','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-video_track_timescale','24000','-pix_fmt','yuv420p',str(tmp)],stdin=p.stdout)
  p.stdout.close()
  if enc.wait() or p.wait():raise RuntimeError(j)
 tmp.replace(out)
 if j+1==len(events) or not events[j+1].get('panelSwap'):b.unlink()
 if e.get('panelSwap'):(seg/f'{j-1}.bg').unlink(missing_ok=True)
 o.unlink(missing_ok=True)
if __name__=='__main__':
 for j in range(len(events)):render(j)
 print('done')
