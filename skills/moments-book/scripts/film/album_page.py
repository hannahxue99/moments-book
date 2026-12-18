"""Local 1920x1080 canvas for a video with one or two companion photos."""
from PIL import Image, ImageDraw, ImageFont, ImageOps
import math
palette={'snow':('#f5f4ef','#334c62','#7894a9','#c17850'),'pool':('#f2f7f5','#224948','#519b9d','#df9557'),'medal':('#fcf7ee','#583d30','#97643f','#d09b3b'),'hill':('#f5f5eb','#3d5242','#789177','#ce894f'),'lake':('#fcf5ef','#6c403b','#b27465','#ce9060'),'night':('#f7f3ec','#373956','#6b7696','#dca84a')}
def stamp(style): 
 bg,ink,line,accent=palette[style]
 im=Image.new('RGBA',(900,390));d=ImageDraw.Draw(im)
 def path(*pairs,color=line,w=2.3):d.line([(int(x*3),int(y*3))for x,y in pairs],fill=color,width=int(w*3),joint='curve')
 def dot(x,y,r,color=accent,fill=True):
  d.ellipse(tuple(int(n*3) for n in (x-r,y-r,x+r,y+r)),fill=color if fill else None,outline=color,width=6)
 def star(x,y,r,c):
  p=[(x+math.cos(a*.2*math.pi-math.pi/2)*r*(1 if a%2==0 else .45),y+math.sin(a*.2*math.pi-math.pi/2)*r*(1 if a%2==0 else .45))for a in range(11)]
  path(*p,color=c)
 if style in ('snow','hill'):
  dot(203,33,13);path((20,99),(72,81),(106,49),(128,69),(163,24),(216,79),(246,84),(282,99))
  path((84,99),(128,69));path((143,51),(161,44),(168,55),(181,44));path((101,58),(108,65),(116,60))
  path((50,106),(112,104),(193,89),(253,97),w=1.6)
 elif style=='medal':
  path((115,15),(132,15),(157,53),(140,55),(115,15));path((150,39),(166,15),(184,15),(159,56))
  dot(150,79,32,line,False);dot(150,79,26,accent,False);star(150,80,18,accent)
  for s in (-1,1):
   for j in [-1,0,1]:path((150+s*46,75+j*13),(150+s*58,75+j*19),color=accent)
 elif style in ('lake','pool'):
  dot(192,38,14)
  if style=='lake':
   path((44,74),(87,56),(117,62),(161,41),(226,69),(259,72),w=1.8)
   path((124,76),(134,85),(171,85),(181,76),(124,76),color=ink)
   path((146,48),(146,72),(164,72),(146,48),color=ink)
  for j in range(3):
   path(*[(x,80+j*13+4*math.sin(x/16+j)) for x in range(28+j*24,272-24*j) if style=='pool' or j>0 or x<120],w=1.9)
 else:
  dot(143,57,34,accent);dot(157,48,33,bg);star(181,53,12,line);star(210,78,7,line);star(88,33,9,line)
 return im.resize((180,78),Image.Resampling.LANCZOS)

def layout(vw):
 if not 360<=vw<=1180 or vw%2:raise ValueError('主画面宽度需为 360 到 1180 之间的偶数')
 left=max(0,(1920-vw-806)//4*2) if vw<=1000 else 0
 cx=left+vw+min(420,(1920-left-vw)//2)
 return left,cx

def compose(photos,vw,title,style='hill'):
 if style not in palette or len(photos) not in (1,2) or not 1<=len(title.strip())<=9 or any(c in title for c in ('\r','\n')):
  raise ValueError('请提供一到两张同场配照、已知图案和一行短标题')
 left,cx=layout(vw)
 bg,ink,line,accent=palette[style]
 canvas=Image.new('RGB',(1920,1080),bg)
 originals=[ImageOps.exif_transpose(m).convert('RGB') for m in photos]
 ratios=[m.width/m.height for m in originals]
 gap=14
 avail=2*min(cx-left-vw,1920-cx)-116
 height=int(min(730,(avail-gap*(len(ratios)-1))/sum(ratios),math.sqrt(vw*1080*.26/sum(ratios))))
 widths=[int(r*height) for r in ratios]
 if min(height,*widths)<120:raise ValueError('配照过窄，请拆分镜头')
 total=sum(widths)+gap*(len(widths)-1)
 top=(1080-height-177)//2
 x=cx-total//2
 boxes=[]
 for im,w in zip(originals,widths):
  canvas.paste(im.resize((w,height),Image.Resampling.LANCZOS),(x,top))
  boxes.append((x,top,w,height))
  x+=w+gap
 cy=top+height+72
 mark=stamp(style)
 d=ImageDraw.Draw(canvas)
 for sign in (-1,1):
  if total>240:d.line((cx+sign*98,cy,cx+sign*min(202,total//2-14),cy),fill=line,width=1)
 canvas.paste(mark,(cx-90,cy-39),mark)
 from runtime_info import font_spec
 path,idx=font_spec(True)
 font=ImageFont.truetype(path,57,index=idx)
 for j,c in enumerate(title):d.text((cx+(j-(len(title)-1)/2)*65,cy+79),c,anchor='mm',font=font,fill=ink)
 return canvas,left,boxes
