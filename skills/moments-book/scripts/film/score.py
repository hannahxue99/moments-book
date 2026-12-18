import numpy as np, math,functools,random,wave,json
R=48000
@functools.lru_cache(maxsize=384)
def sample(kind,n,units):
 length=units/10
 t=np.arange(round(length*R),dtype='float32')/R
 f=440*2**((n-69)/12);w=t*2*np.pi*f
 if kind=='felt':
  x=(np.sin(w)+.38*np.sin(w*1.0018)+.31*np.sin(w*2.0006)*np.exp(-2*t)+.12*np.sin(w*3.003)*np.exp(-3*t)+.05*np.sin(w*5.009)*np.exp(-5*t))*np.exp(-t*(1.22+f/820))
  rise=.009
 elif kind=='hush':
  x=(np.sin(w+.14*np.sin(26*t))+.5*np.sin(w*.996)+.35*np.sin(w*1.004)+.12*np.sin(2.002*w))
  rise=.38
 elif kind=='low':
  x=(np.sin(w)+.34*np.sin(2*w)+.1*np.sin(3*w))*np.exp(-1.36*t)
  rise=.04
 elif kind=='pluck':
  x=(np.sin(w)+.52*np.sin(2*w+.5)+.26*np.sin(3*w+.4)+.12*np.sin(5*w))*np.exp(-5*t)
  rise=.004
 elif kind=='brush':
  noise=np.random.default_rng(n).normal(0,1,len(t)+1).astype('f')
  x=np.diff(noise)*np.exp(-34*t);rise=.008
 else:
  x=np.sin(2*np.pi*(53*t+2*(1-np.exp(-30*t))))*np.exp(-14*t);rise=.003
 tail=min(length*.45,.9 if kind=='hush' else .25)
 x*=np.minimum(1,t/rise)**1.25*np.minimum(1,(length-t)/tail)**1.5
 return x.astype('f')
def score(dur,sections):
 total=round(dur*R);music=np.zeros((total,2),'f')
 rand=random.Random(108)
 def play(at,kind,n,length,gain,pan=0):
  a=round(R*at)
  x=sample(kind,n,max(1,round(10*length)))[:max(0,total-a)]
  gain*=rand.uniform(.91,1.08)
  for c in (0,1):music[a:a+len(x),c]+=x*(gain*(1+pan*(c*2-1))*.7)
 # major scale degrees, bass and close harmony
 scale=(0,2,4,5,7,9,11)
 def pitch(i):return key+scale[i%7]+12*(i//7)
 motions=[[0,4,5,3,0,2,3,4],[3,4,2,5,1,4,0,0],[5,3,0,4,1,3,4,0],[0,2,3,0,5,1,3,4]]
 patterns=[[(0,4),(.75,7),(1,8),(2,9),(3.5,7)],[(0,7),(1.5,5),(2,4)],[(.5,2),(1,4),(1.5,7),(2.5,8),(3,7)],[(0,4),(1,2),(2,0)],[(0,7),(.5,8),(1,9),(2.5,11),(3,9)],[(0,8),(1,7),(2.5,4)],[(0,2),(1.5,4),(2,5),(2.5,4),(3.5,2)],[(0,0)]]
 for index,(start,stop,offset,style) in enumerate(sections):
  if stop-start<1:continue
  key=60+offset
  bars=max(1,round((stop-start)/[3,2.5,2,2.75][style]))
  bar=(stop-start)/bars;beat=bar/4
  for b in range(bars):
   t=start+bar*b;block=b//8;phrase=b%8;last=b==bars-1
   root=motions[(index+block)%4][phrase]
   if last:root=0
   elif b==bars-2:root=4
   bass=pitch(root)-24
   chord=[pitch(root+i)-12 for i in [0,2,4,8 if root!=4 else 6]]
   chord=sorted([k if k>=54 else k+12 for k in chord])
   power=.82+.18*math.sin(math.pi*b/bars)
   play(t,'low',bass,bar*1.35,.092*power,-.04)
   for m,k in enumerate(chord):
    play(t+.043*m,'felt',k,bar+1,.036*power,(m-2)*.22)
    if m<3:play(t+.045*m,'hush',k,bar+.78,.013*power,(1-m)*.39)
   if last:
    play(t+.18,'felt',key+12,bar+.4,.089,.17)
    continue
   upbeat=style in (1,2) and b<bars-2
   if upbeat:
    for i in range(8):
     if i in (0,4):play(t+i*beat/2,'pulse',0,.35,.051)
     if style==2 or i%2:play(t+i*beat/2+.01,'brush',i,.16,.011 if i%2 else .005,-.27)
    play(t+beat*2.5,'low',bass+7,.8,.041)
   if (block+index)%3!=1 or phrase<4:
    for pos,m in ([(.5,0),(1,1),(1.5,2),(2.5,1),(3,3),(3.5,2)] if upbeat else [(1,1),(2,2),(3,1)]):
     play(t+pos*beat+rand.uniform(.002,.026),'pluck' if upbeat else 'felt',chord[m],1.3,.028,.32)
   if b==0 or phrase in (3,7) and block%2:continue
   motif=patterns[(phrase+2*(index+block))%8]
   shift=root if root<=3 else root-7
   for pos,deg in motif:
    note=pitch(deg+shift)
    play(t+beat*pos+.016,'felt',note,1.98,.076 if pos%1==0 else .054,-.16)
    if style==3 and pos==0:play(t+.045,'pluck',note+12,.9,.013,.31)
 # short reflected sound
 for lag,amount in ((.095,.095),(.161,.078),(.32,.066),(.445,.051)):
  i=round(lag*R);music[i:]+=music[:-i,::-1]*amount
 music*=.055/max(.001,np.sqrt(np.mean(music**2)))
 return music
def mix(events,sections,path):
 dur=sum(e['duration'] for e in events);music=score(dur,sections)
 gain=np.ones(len(music),'f');sounds=np.zeros_like(music)
 at=0
 for e in events:
  size=round(e['duration']*R);end=at+size
  if 'clip' in e:
   k=e['clip'];level=e.get('sound',.42)
   x=np.fromfile('raw/'+k+'.pcm','<f4').reshape(-1,2)[:size]
   if len(x)<size:x=np.pad(x,((0,size-len(x)),(0,0)))
   x-=x.mean(axis=0)
   rms=np.sqrt(np.mean(x*x))
   x*=min(3,.085*level/max(.0001,rms))
   f=min(size//4,round(R*(.025 if level>=.75 else .15)))
   ramp=np.sin(np.linspace(0,np.pi/2,f,dtype='f'))**2
   x[:f]*=ramp[:,None];x[-f:]*=ramp[::-1,None]
   sounds[at:end]=x
   duck=0 if level>0 else 1
   gain[at:end]=duck
   for pre in (True,False):
    arr=gain[max(0,at-round(R*.68)):at] if pre else gain[end:end+round(R*.95)][::-1]
    np.minimum(arr,np.linspace(1,duck,len(arr)),out=arr)
  at=end
 music*=gain[:,None]
 music+=sounds
 fade=min(round(R*2.55),int(len(music)*.28))
 if 'clip' not in events[-1]:music[-fade:]*=np.linspace(1,0,fade,dtype='f')[:,None]
 if 'clip' not in events[0]:music[:R//2]*=np.linspace(0,1,len(music[:R//2]),dtype='f')[:,None]
 music=.59*np.tanh(music*2.52)
 print('seconds',dur,'rms dB',20*np.log10(np.sqrt(np.mean(music**2))),'peak',abs(music).max(),flush=True)
 with wave.open(str(path),'wb') as w:
  w.setparams((2,2,R,0,'NONE','NONE'));w.writeframes((music*32767).astype('<i2').tobytes())

