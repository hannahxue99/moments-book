'use strict';
const fs=require('node:fs'), {photos,groups,settings}=JSON.parse(fs.readFileSync(0,'utf8'));
const at=k=>photos[k], inBook=()=>groups.flatMap(g=>g.ids), selectedIn=g=>g.ids;
const clean=(t,n=32)=>(t||'').trim().slice(0,n),tidy=t=>clean(t),clamp=(x,a,b)=>Math.min(b,Math.max(a,x));
const prefs={adaptive:true,original:false,fit:'smart',pace:'normal',cap:5,swaps:{},pageText:{},...settings};
const {front,back}=prefs, sets={food:true},bound=null,pixelExtent=p=>p,isDining=p=>p.dining;
const createMap=()=>new Map();
const ratioOf=p=>p.r||p.w/p.h||1;
function imageBox(p,box,full=false){
 const [x,y,w,h]=box,r=ratioOf(p),t=w/h;
 let rw=Math.min(1,t/r),rh=Math.min(1,r/t),area=rw*rh;
 let force=p.focus&&p.focus.length===2;
 let contain=full||p.fit||(!force&&p.hint?.full)||(!force&&(area<(prefs.fit==='all'?1:prefs.fit==='bold'?.6:prefs.adaptive?.86:.915)));
 let ax=.5,ay=.5;
 if(!contain&&force)[ax,ay]=p.focus;
 else if(!contain&&p.faces?.length){
  const left=Math.min(...p.faces.map(f=>Math.max(0,f[0]-f[2]*.25)));
  const right=Math.max(...p.faces.map(f=>Math.min(1,f[0]+1.25*f[2])));
  const top=Math.min(...p.faces.map(f=>Math.max(0,f[1]-f[3]*.55)));
  const bottom=Math.max(...p.faces.map(f=>Math.min(1,f[1]+f[3]*1.34)));
  if(right-left>rw||bottom-top>rh)contain=true;
  else {ax=clamp(.5,right-rw/2,left+rw/2);ay=clamp(.5,bottom-rh/2,top+rh/2)}
 }
 if(!contain&&!force&&p.pose?.frames?.length&&prefs.fit==='smart'){
  const u=clamp(ax-rw/2,0,1-rw),v=clamp(ay-rh/2,0,1-rh);
  if(p.pose.frames.some(([x,y,w,h])=>x<u||y<v||x+w>u+rw||y+h>v+rh))contain=true
 }
 if(contain){
  let a=Math.min(w,h*r),b=a/r;return {rect:[x+(w-a)/2,y+(h-b)/2,a,b],crop:[0,0,1,1],fill:a*b/(w*h)}
 }
 return {rect:box,crop:[clamp(ax-rw/2,0,1-rw),clamp(ay-rh/2,0,1-rh),rw,rh],fill:1}
}
// For larger collages, enumerate ordered bands of 1–4 images. This bounds the
// search even for a 3×3 page and keeps row/column order predictable after edits.
function bandTrees(ratios){
 const roots=[],n=ratios.length;
 function combine(items,dir){
  if(items.length===1)return items[0];
  const mid=Math.floor(items.length/2),l=combine(items.slice(0,mid),dir),b=combine(items.slice(mid),dir);
  return {l,b,dir,r:dir?1/(1/l.r+1/b.r):l.r+b.r}
 }
 const leaves=ratios.map((r,ix)=>({ix,r}));
 function enumerate(order,left,dir){
  if(left===0){
   if(order.length<2||order.filter(v=>v===1).length>1)return;
   let i=0;
   const bands=order.map(v=>{const range=leaves.slice(i,i+v);i+=v;return combine(range,dir)});
   roots.push(combine(bands,1-dir));return
  }
  if(order.length>=4)return;
  for(let m=1;m<=Math.min(4,left);m++)enumerate(order.concat(m),left-m,dir)
 }
 enumerate([],n,0);enumerate([],n,1);
 return roots
}
// Remove accidental gaps caused by containing a portrait in a landscape slot.
// Compact from the leaves up and scale the result uniformly. The existing crop
// and protected subjects cannot change. Saved page coordinates are not touched.
function closeGutters(root,slots,ids,W,H,gap){
 function pack(t){
  if(t.ix!==undefined){
   const [,,w,h]=imageBox(at(ids[t.ix]),slots[t.ix]).rect;
   return {w,h,cells:[[t.ix,0,0,w,h]]}
  }
  const a=pack(t.l),b=pack(t.b);
  const w=t.dir?Math.max(a.w,b.w):a.w+gap+b.w,h=t.dir?a.h+gap+b.h:Math.max(a.h,b.h);
  function shift(v,x,y){return v.cells.map(([i,u,z,s,d])=>[i,u+x,z+y,s,d])}
  return {w,h,cells:[...shift(a,t.dir?(w-a.w)/2:0,t.dir?0:(h-a.h)/2),...shift(b,t.dir?(w-b.w)/2:a.w+gap,t.dir?a.h+gap:(h-b.h)/2)]}
 }
 const stack=pack(root),z=Math.min(W/stack.w,H/stack.h),out=[];
 const X=(W-stack.w*z)*.5,Y=(H-stack.h*z)*.5;
 for(const [i,x,y,w,h] of stack.cells)out[i]=[X+x*z,Y+y*z,w*z,h*z];
 return out
}
function variants(ids){
 const gap=1.95, W=182,H=236;
 const ratios=ids.map(k=>clamp(ratioOf(at(k)),.34,3));
 // Ordered guillotine partitions. Compute natural aspect ratios bottom-up, then measure actual use.
 const memo=createMap();
 function parts(a,b){
  const k=a+','+b;if(memo.has(k))return memo.get(k);
  if(b-a===1)return [{ix:a,r:ratios[a]}];
  let choices=[];
  for(let mid=a+1;mid<b;mid++)for(const l of parts(a,mid))for(const r of parts(mid,b)){
   choices.push({r:l.r+r.r,l,b:r,dir:0},{r:1/(1/l.r+1/r.r),l,b:r,dir:1})
  }
  memo.set(k,choices);return choices
 }
 const layouts=[];
 for(const root of ids.length>6?bandTrees(ratios):parts(0,ids.length)){
  if(ids.length>=5&&Math.abs(Math.log(root.r/(W/H)))>1.26)continue;
  const shifts=prefs.adaptive&&!prefs.original&&ids.length>1&&ids.length<=4?[0,-.12,-.07,-.035,.035,.07,.12]:[0];
  for(const delta of shifts){
  const cells=[];
  function split(tree,x,y,w,h){
   if(tree.ix!==undefined){cells[tree.ix]=[x,y,w,h];return}
   const {l,b,dir}=tree;
   const val=dir===0?l.r/(l.r+b.r):b.r/(l.r+b.r);
   const t=clamp(val+(tree===root?delta:0),.245,.755);
   if(dir===0){const left=(w-gap)*t;split(l,x,y,left,h);split(b,x+left+gap,y,w-left-gap,h)}
   else{const top=(h-gap)*t;split(l,x,y,w,top);split(b,x,y+top+gap,w,h-top-gap)}
  }
  split(root,0,0,W,H);
  let score=0,filled=0,m=0,max=0;
  for(const [i,cell] of cells.entries()){
   let p=at(ids[i]),box=imageBox(p,cell),[x,y,a,b]=box.rect;
   const rel=a*b*ids.length/(W*H);
   filled+=box.fill*cell[2]*cell[3];m=Math.min(m,rel-1);max=Math.max(max,rel);
   score-=Math.abs(Math.log(cell[2]/cell[3]/ratios[i]))*.145;
   score-=(1-box.crop[2]*box.crop[3])*.72;
   if(Math.min(a,b)<35)score-=(35-Math.min(a,b))*.092;
   if(i===0)score+=.086*rel;
   if(prefs.adaptive){
    const extent=pixelExtent(p),ppi=Math.min(extent.w*box.crop[2]/a,extent.h*box.crop[3]/b)*25.4;
    if(ppi<200)score-=Math.min(1.15,(200-ppi)/135)*Math.max(.1,rel-.5);
    if(p.hero)score+=Math.min(rel,2.58)*1.72-Math.max(0,1.28-rel)*.95;
    if(isDining(p)&&!p.hero&&ids.some(k=>!isDining(at(k))))score-=Math.max(0,rel-.87)*.8;
    if(seriesPhoto(p))score-=Math.abs(1-rel)*.19;
    if(box.crop[2]*box.crop[3]<.88&&(p.faces||[]).length>1)score-=.37
   }
  }
  score+=3.55*filled/(W*H)+Math.min(0,m+.28)*1.45-Math.max(0,max-2.2)*.38;
  // Shifting a boundary should solve whitespace, not obtain a lower score for
  // cropping by leaving the image smaller in its slot. Keep the first candidate.
  if(!delta)root.coverage=filled;
  if(delta&&filled+1<root.coverage)continue;
  layouts.push({score,cells,root})
  }
 }
 if(!layouts.length){const n=ids.length,h=(H-gap*(n-1))/n;return [ids.map((_,i)=>[0,i*(h+gap),W,h])]}
 const distinct=[],seen=new Set();
 for(const t of layouts.sort((a,b)=>b.score-a.score)){
  if(seen.has(t.root))continue;
  const cells=prefs.adaptive&&!prefs.original?closeGutters(t.root,t.cells,ids,W,H,gap):t.cells;
  const key=cells.map(q=>q.map(a=>Math.round(a/9)).join(',')).join('/');
  if(!seen.has(key)){distinct.push(cells);seen.add(key);seen.add(t.root)}
  if(distinct.length>=6)break
 }
 return distinct
}
// One finite-state pass over the book. Even pages are the left-hand side.
// A hard page break or a new story is never crossed. The prior linked-edition
// renderer remains available when a saved frame plan is being preserved.
function sectionName(p){return clean(p.part,32)}
function seriesPhoto(p){return /连拍|系列/.test(p.hint?.kind||sectionName(p))}
function shapeFit(row){
 if(row.length>4)return .9;
 const ratios=row.map(k=>clamp(ratioOf(at(k)),.18,6)),r=182/236;
 let best=0;
 function note(t){best=Math.max(best,Math.min(r/t,t/r))}
 for(let mask=0;mask<(1<<(row.length-1));mask++){
  let x=0,y=0,h=0,w=0;
  for(let j=0;j<row.length;j++){
   x+=ratios[j];y+=1/ratios[j];
   if(j===row.length-1||mask&(1<<j)){h+=1/x;w+=1/y;x=0;y=0}
  }
  note(1/h);note(w)
 }
 return best
}
function flowPages(){
 const pool=[],bands=[];
 const inherited=new Set((bound?.layouts||[]).filter(pg=>pg.cells.length>5&&pg.cells.length<=9).flatMap(pg=>pg.key.split('_')));
 for(const [gi,g] of groups.entries()){
  const ids=selectedIn(g);if(!ids.length)continue;
  const start=pool.length,band={start,end:start+ids.length,gi,story:g};
  bands.push(band);
  let prev=null,from=start;
  for(const k of ids){
   const p=at(k),label=sectionName(p),series=!!g.series||seriesPhoto(p)||inherited.has(k);
   const tag=g.series?'series':label||p.scene||'';
   if(prev&&(prev.tag!==tag||p.start&&!p.autoStart))from=pool.length;
   const v={k,p,tag,label,series,from,band,low:p.unknownSize||Math.max(p.w,p.h)<950,food:sets.food&&isDining(p)};
   pool.push(v);prev=v
  }
  let end=band.end;
  for(let j=end-1;j>=start;j--){pool[j].until=end;if(pool[j].from===j)end=j}
 }
 const n=pool.length,dp=Array.from({length:n+1},()=>[null,null]);
 dp[n][0]={cost:0};dp[n][1]={cost:1.45};
 const scale=prefs.pace==='airy'?2.65:prefs.pace==='compact'?5:4;
 for(let i=n-1;i>=0;i--){
  const v=pool[i],{band}=v,g=band.story;
  const limit=g.cap||(prefs.limitExplicit?prefs.cap:v.series?9:prefs.pace==='compact'?6:prefs.pace==='airy'?4:prefs.cap),stop=Math.min(band.end,i+limit);
  let low=0,focus=0,mixed=false;const names=new Set(),row=[];
  for(let j=i;j<stop;j++){
   const p=pool[j],b=j+1;
   if(j>i&&(p.p.start&&!p.p.autoStart||p.series!==v.series||p.series&&p.from!==v.from))break;
   if(p.low)low++;if(p.p.hero)focus++;
   if(p.food!==v.food)mixed=true;
   if(!v.series&&p.label)names.add(p.label);
   if(names.size>2)break;
   row.push(p.k);
   const size=row.length,inside=b<p.until,across=b<band.end,series=v.series;
   if(series&&inside&&p.until-v.from<=limit)continue;
   const ratio=shapeFit(row);
   let cost=.55+(prefs.pace==='normal'?.31:.61)*Math.abs(size-scale)+Math.pow(Math.max(0,size-5),2)*.29;
   if(!series&&prefs.pace==='airy'&&size>3)cost+=.91*(size-3);
   if(!series&&prefs.pace==='compact'&&size<5)cost+=.55*(5-size);
   if(size===1)cost+=focus?.12:1.27;
   if(series)cost=.72+.15*Math.abs(Math.min(5,size)-4);
   if(inside)cost+=p.until-p.from<6?1.52:.57;
   if(mixed)cost+=1.72;
   if(names.size>1)cost+=.78;
   if(focus>1)cost+=.86*(focus-1);
   if(focus&&size>4&&!series)cost+=.44*(size-4);
   cost+=Math.max(0,.9-ratio)*5+.42*Math.max(0,4-size)*Math.min(1,low);
   if(size===1&&low)cost+=1.5;
   if(!series&&across&&band.end-b===1&&size>1&&!pool[b]?.p.start)cost+=1.43;
   for(let side=0;side<2;side++){
    const insert=!!(i===band.start&&g.left&&side===1);
    const left=insert||side===0,after=left?1:0;
    const tail=dp[b][after];if(!tail)continue;
    let total=tail.cost+cost+(insert?1.98:0);
    if(!left&&inside)total+=1.75;
    if(left&&inside)total-=.32;
    if(across&&!left&&band.end-band.start<=limit*2)total+=.76;
    if(!dp[i][side]||total<dp[i][side].cost)dp[i][side]={cost:total,b,after,insert}
   }
  }
 }
 const plan=[];let i=0,side=0;
 while(i<n){
  const move=dp[i][side];if(!move||move.b<=i)throw Error('没有找到合适的分页，请调整每页张数。');
  const {story:g,gi}=pool[i].band;
  if(move.insert)plan.push({type:'divider',title:g.title,sub:g.sub,ids:[],gi});
  const section=pool.slice(i,move.b);
  const titles=[...new Set(section.map(v=>v.label).filter(t=>t&&tidy(t)!==tidy(g.title)))];
  plan.push({type:'page',title:g.title,sub:g.sub||clean(titles.join(' · '),32),ids:section.map(v=>v.k),gi});
  i=move.b;side=move.after
 }
 if(side)plan.push({type:'coda',ids:[],title:prefs.closing,sub:prefs.year});
 return plan
}
function auditBook(pages){
 const expected=inBook(),actual=pages.filter(p=>p.type==='page').flatMap(p=>p.ids);
 if(expected.length!==actual.length||new Set(actual).size!==actual.length||actual.some((k,i)=>k!==expected[i])||pages.length%2)throw Error('书页和选片没有一一对应，已停止导出。');
 for(const pg of pages){
  if(pg.ids.length!==pg.boxes.length)throw Error('第 '+pg.num+' 页缺少照片画格。');
  for(const [i,{rect:r,crop:c}] of pg.boxes.entries()){
   if([...r,...c].some(x=>x<-.0001||!Number.isFinite(x))||r[0]+r[2]>200.01||r[1]+r[3]>270.01||c[0]+c[2]>1.0001||c[1]+c[3]>1.0001||[r[2],r[3],c[2],c[3]].some(x=>x<=0))throw Error('第 '+pg.num+' 页有照片超出边界。');
   for(const other of pg.boxes.slice(0,i)){
    const q=other.rect;
    if(Math.min(q[0]+q[2],r[0]+r[2])-Math.max(q[0],r[0])>.02&&Math.min(q[1]+q[3],r[1]+r[3])-Math.max(q[1],r[1])>.02)throw Error('第 '+pg.num+' 页有画面重叠。')
   }
  }
 }
 return pages
}
function bookSummary(pages){
 const content=pages.filter(p=>p.type==='page');
 const occupied=content.reduce((s,p)=>s+p.boxes.reduce((n,b)=>n+b.rect[2]*b.rect[3],0),0);
 return {pages:pages.length,photos:content.reduce((s,p)=>s+p.ids.length,0),fill:Math.round(occupied*100/Math.max(1,content.length*182*236))}
}
function pagesOf(){
 const ids=inBook();
 let plan=[{type:'front',ids:[front||ids[0]],title:prefs.title,sub:prefs.year},...flowPages(),
 {type:'back',ids:[back||ids.at(-1)],title:prefs.closing,sub:prefs.year}];
 for(const [i,pg] of plan.entries()){
   pg.num=i+1;pg.key=pg.ids.join('_');
   if(pg.type==='page'){
     if(Object.hasOwn(prefs.pageText,pg.key))pg.sub=prefs.pageText[pg.key];
     const vs=variants(pg.ids);
     pg.n=vs.length;
     pg.variant=Math.abs(Math.floor(prefs.swaps[pg.key]||0))%pg.n;
     pg.boxes=vs[pg.variant].map(([x,y,a,h],j)=>imageBox(at(pg.ids[j]),[x+(pg.num%2?10.5:7.5),y+19,a,h]))
   }else if(pg.ids.length)pg.boxes=[imageBox(at(pg.ids[0]),[13,pg.type==='front'?50:24,174,198],true)];
   else pg.boxes=[]
 }
 return auditBook(plan)
}
const pages=pagesOf();
console.log(JSON.stringify({pages,summary:bookSummary(pages)}));
