import os,subprocess as sp,json
from pathlib import Path
from score import mix
def finish(events,ids,sections,name,path,chapters=True):
 es=[events[i] for i in ids]
 print(name,'shots',len(ids),'photos',sum(len(e['photos']) for e in es),'video',sum('clip'in e for e in es),flush=True)
 aud=Path(name+'.wav')
 mix(es,sections,aud)
 lst=Path(name+'.lst');meta=Path(name+'.meta')
 lst.write_text(''.join("file 'seg/%03d.mp4'\n"%i for i in ids))
 title=None;chap=[];t=0
 for e in es:
  if title!=e['title']:
   title=e['title'];chap.append((round(t*1000),title))
  t+=e['duration']
 def esc(s):return ''.join('\\'+c if c in '\\=;#\n' else c for c in s)
 meta.write_text(';FFMETADATA1\n'+''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={a}\nEND={b}\ntitle={esc(s)}\n' for (a,s),(b,_) in zip(chap,chap[1:]+[(round(t*1000),'')])))
 out=Path(path)
 if out.exists():raise FileExistsError(out)
 tmp=Path(name+'.partial.mp4')
 sp.run([os.environ.get('FF','ffmpeg'),'-nostdin','-y','-hide_banner','-loglevel','error','-f','concat','-safe','0','-i',str(lst),'-i',str(aud),'-f','ffmetadata','-i',str(meta),'-map','0:v:0','-map','1:a:0','-map_chapters','2' if chapters else '-1','-c:v','copy','-bsf:v','h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1','-c:a','aac','-b:a','192k','-movflags','+faststart',str(tmp)],check=True)
 tmp.rename(out)
 print(out.stat().st_size,flush=True)
if __name__=='__main__':
 events=json.load(open('cuts.json'))
 for task in json.load(open('exports.json')):
  finish(events,**task)

