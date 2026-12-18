#include <stdint.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <stdio.h>
typedef uint8_t byte;
static void move(byte *restrict dst,const byte *restrict src,int w,int h,float mag,float px,float py) {
 int x0[1920],u[1920];
 float z=1.0f/mag;
 for(int x=0;x<w;x++){float t=x*z+(w-1)*px*(1-z);int i=(int)t;if(i>w-2)i=w-2;x0[x]=i;u[x]=(int)(256*(t-i));}
 for(int y=0;y<h;y++){float s=y*z+(h-1)*py*(1-z);int j=(int)s;if(j>h-2)j=h-2;
 int v=(int)(256*(s-j));const byte *a=src+j*w,*b=a+w;
 for(int x=0;x<w;x++){int i=x0[x],f=u[x];int m=(a[i]<<8)+(a[i+1]-a[i])*f,n=(b[i]<<8)+(b[i+1]-b[i])*f;
 dst[y*w+x]=(byte)((m*(256-v)+n*v+32768)>>16);}}
}
int main(int argc,char **argv){
 if(argc!=14 && argc!=15)return 2;
 int N=atoi(argv[1]),w=1920,h=1080,sz=w*h*3/2,vw=atoi(argv[2]),left=atoi(argv[3]),vsize=vw*h*3/2;
 float zoom=atof(argv[4]),px=atof(argv[5]),py=atof(argv[6]);
 int fi=atoi(argv[7]),fo=atoi(argv[8]);
 FILE *still=fopen(argv[9],"rb"), *movie=vw?fopen(argv[10],"rb"):NULL;
 FILE *ov=atoi(argv[11])?fopen(argv[12],"rb"):NULL;
 byte *bg=malloc(sz),*frame=malloc(sz),*video=malloc(vsize),*fg=malloc(sz),*mask=malloc(sz);
 if(!still||fread(bg,1,sz,still)!=sz)return 3;
 if(vw&&(!movie||left+vw>w||left<0||left%2||vw%2))return 4;
 if(ov){if(fread(fg,1,sz,ov)!=sz||fread(mask,1,sz,ov)!=sz)return 5;}
 byte *prev=NULL;
 if(argc==15){
  FILE *f=fopen(argv[14],"rb");prev=malloc(sz);
  if(!f||!prev||fread(prev,1,sz,f)!=sz)return 9;
  fclose(f);
 }
 for(int i=0;i<N;i++){
  float t=(float)i/(N-1),z=1+fabsf(zoom)*(zoom<0?1-t:t);
  if(zoom!=0){move(frame,bg,w,h,z,px,py);move(frame+w*h,bg+w*h,w/2,h/2,z,px,py);move(frame+w*h*5/4,bg+w*h*5/4,w/2,h/2,z,px,py);}
  else if(vw!=w)memcpy(frame,bg,sz);
  // Only dissolve the side panels. The foreground movie is composited last.
  if(prev && i<18){
   for(int side=0;side<2;side++){
    float p=fminf(1.f,fmaxf(0.f,(i-4*side)/13.f));
    int k=(int)(256*p*p*(3-2*p));
    for(int plane=0;plane<3;plane++){
     int stride=plane?w/2:w, rows=plane?h/2:h;
     int offset=plane?w*h+(plane-1)*w*h/4:0;
     for(int y=0;y<rows;y++){
      int start=offset+y*stride+side*stride/2;
      for(int x=start;x<start+stride/2;x++)frame[x]=(prev[x]*(256-k)+frame[x]*k+128)>>8;
     }
    }
   }
  }
  if(vw){
   if(vw==w){if(fread(frame,1,sz,movie)!=sz)return 7;}
   else{if(fread(video,1,vsize,movie)!=vsize)return 6;
   for(int y=0;y<h;y++)memcpy(frame+y*w+left,video+y*vw,vw);
   for(int y=0;y<h;y++)memcpy(frame+w*h+(y*w+left)/2,video+vw*h+y*vw/2,vw/2);}
  }
  if(ov){
   float alpha=fminf(1.0f,fminf((i+1)/13.f,(N-i)/10.f));
   if(atoi(argv[13]))alpha=fminf(1.f,(i+1)/13.f);
   int k=(int)(alpha*256);
   for(int j=0;j<sz;j++){int m=mask[j]*k;frame[j]=(frame[j]*(65536-m)+fg[j]*m+32768)>>16;}
  }
  if(i<fi||i>=N-fo){
   float f=i<fi?(float)(i+1)/fi:(float)(N-i-1)/fo;
   int a=(int)(256*f*f*(3-2*f));
   for(int j=0;j<w*h;j++)frame[j]=(frame[j]*a+16*(256-a)+128)>>8;
   for(int j=w*h;j<sz;j++)frame[j]=(frame[j]*a+128*(256-a)+128)>>8;
  }
  if(fwrite(frame,1,sz,stdout)!=sz)return 8;
 }
 return 0;
}
