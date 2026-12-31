// Original landscapes seen through a moving train window. Units are screen pixels.
import { createCanvas } from '@napi-rs/canvas';

export const W = 1600, H = 900;
const tau = 2 * Math.PI, {sin, cos, exp, floor, abs, pow, max, min} = Math;
const clamp = x => min(1, max(0,x));
const mix = (a,b,t) => a+(b-a)*t;
const smooth = t => t*t*(3-2*t);
const wrap = x => x-floor(x);
function random(seed) {
  return (a=0,b=1) => {
    seed = (Math.imul(seed,1664525) + 1013904223) >>> 0;
    return mix(a,b,seed/4294967296);
  };
}
const noiseRand = random(358);
const lattice = Float32Array.from({length:65536}, () => noiseRand(-1,1));
function noise(x,y) {
  const i=floor(x), j=floor(y), a=smooth(x-i), b=smooth(y-j);
  const k=i+347*j;
  return mix(mix(lattice[k&65535],lattice[(k+1)&65535],a),
             mix(lattice[(k+347)&65535],lattice[(k+348)&65535],a),b);
}
function fbm(x,y,n=7) {
  let sum=0, amp=0.58;
  for (let i=0;i<n;i++) {
    sum+=amp*noise(x,y);
    x=x*2.07+15.9; y=y*2.03+2.7; amp*=0.56;
  }
  return sum;
}
function surface(w=W,h=H) {return createCanvas(w,h).getContext('2d')}
function grad(c,y0,y1,colors) {
  const g=c.createLinearGradient(0,y0,0,y1);
  colors.forEach((color,i)=>g.addColorStop(i/(colors.length-1),color));
  return g;
}
function rect(c,color,x=0,y=0,w=W,h=H) {
  c.fillStyle=color; c.fillRect(x,y,w,h);
}
function oval(c,color,x,y,w,h=w,angle=0) {
  c.fillStyle=color; c.beginPath(); c.ellipse(x,y,w,h,angle,0,tau); c.fill();
}
function glow(c,x,y,r,color) {
  const g=c.createRadialGradient(x,y,0,x,y,r);
  g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+'00');
  rect(c,g,x-r,y-r,2*r,2*r);
}
function path(c,points,color) {
  c.fillStyle=color; c.beginPath(); c.moveTo(...points[0]);
  for(let i=1;i<points.length;i++)c.lineTo(...points[i]);
  c.closePath(); c.fill();
}
const themes=[
  {sun:[1140,371,53], sky:['#343355','#96637a','#fb9069','#ffd68c'], hills:['#d77c6b','#aa5961','#673951','#35263d']},
  {sun:[405,286,32],sky:['#152943','#3c6581','#83aeb4','#e4d7b9'],hills:['#7794a4','#516e82','#324c62','#162c3f']},
  {sun:[1050,170,35],sky:['#548a8b','#c3ddbb','#ffedb2','#98bd92'],hills:['#aac4a2','#7ca697','#588785','#346766']},
  {sun:[552,320,31],sky:['#26264e','#675b98','#e596b2','#ffdbb1'],hills:['#d38ca2','#925f8c','#63517d','#39385e']}
];

// Render the high-frequency sky once. The sun and distant horizon stay at infinity.
function sky(c,id,r) {
  const {sun:[sx,sy,radius],sky:palette}=themes[id];
  rect(c,grad(c,0,560,palette));
  const pixels=c.getImageData(0,0,W,570), d=pixels.data;
  for(let y=0;y<570;y++)for(let x=0;x<W;x++) {
    const i=(y*W+x)*4, v=y/570, u=x/W;
    const nx=9*id+u*4, ny=2+v*(id===1?5:8);
    const f=fbm(nx,ny+0.53*noise(nx*1.5,ny));
    const t=clamp((f-(id===1?0.05:0.21))*3.6)*clamp(2.8-3*v);
    const shadow=clamp(0.45+f+0.35*noise(nx*3,ny*4));
    const light=exp(-abs(x-sx)/440)*clamp(v*1.65);
    const colors=id===1?[41,63,88]:id===2?[249,244,209]:[243-137*shadow+67*light,145-82*shadow+45*light,158-46*shadow];
    const grain=r(-1.7,1.7);
    for(let k=0;k<3;k++)d[i+k]=mix(d[i+k],colors[k],t*0.67)+grain+light*[55,24,2][k];
  }
  c.putImageData(pixels,0,0);
  if(id===3||id===0)for(let i=0;i<310;i++) {
    const x=r(0,W),y=r(0,270);
    c.globalAlpha=r(0.1,0.9)*(1-y/280); oval(c,'#fffaed',x,y,r(0.3,1.5));
  }
  c.globalAlpha=1;
  glow(c,sx,sy,520,id===1?'#e7fdff66':'#ffb55c70');
  glow(c,sx,sy,180,id===1?'#cfedff88':'#fff398b0');
  oval(c,'#fffae2',sx,sy,radius);
  if(id!==0)glow(c,sx,sy,92,'#fffeecd0');
  for(let i=0;i<160;i++){
    const y=r(140,492);
    oval(c,id===1?'#badbe614':'#ffe7ba24',r(0,W),y,r(10,220),r(0.23,1.8),r(-0.013,0.013));
  }
}

// A branching fir with ragged, individually lit boughs.
function fir(c,r,x,y,h,col,lit) {
  const width=h*r(0.10,0.19);
  path(c,[[x-h*0.013,y],[x,y-h],[x+h*0.014,y]],col);
  const count=h<68?11:30;
  for(let j=0;j<count;j++){
    const f=(j+r())/count, top=y-h+h*f*0.81;
    const w=(0.09+f)*width, left=w*r(0.5,1.14),right=w*r(0.57,1.15);
    const base=top+h*(0.043+f*0.125);
    path(c,[[x,top-h*0.048],[x-left,base],[x-left*0.48,base-0.017*h],[x,base+0.018*h],
      [x+right*0.6,base-h*0.019],[x+right,base-h*0.006]],col);
    if(h>66)for(let k=0;k<8;k++) {
      const a=r(-1,1), px=x+(a<0?left:right)*a, py=mix(top,base,abs(a));
      path(c,[[px,py-0.012*h],[px+a*w*0.34,py+h*r(0.023,0.086)],[px-a*w*0.27,py+0.038*h]],lit&&a>0&&r()<0.23?lit:col);
    }
  }
}
function mountains(c,id,r) {
  const {hills,sun:[sx,sy]}=themes[id];
  const lake=id===1, dawn=id===3;
  for(let j=0;j<4;j++){
    const line=[];
    for(let x=0;x<=W;x++) {
      const v=x/W, dist=abs(x-sx)/W;
      const height= (lake?362:435)+j*(lake?48:62) - (0.3+dist)*115 +
        (lake?90:120)*fbm(v*4.4+11*j,id*8+3*j) + 43*sin(v*8+j*4.3)
        + (lake?66:50)*exp(-dist*dist*13);
      line.push(min(lake?532:680,height));
    }
    const shade=grad(c,245,lake?550:720,[hills[j],hills[j],hills[max(0,j-1)]]);
    c.beginPath(); c.moveTo(0,H);
    line.forEach((y,x)=>c.lineTo(x,y));
    c.lineTo(W,H); c.closePath(); c.fillStyle=shade; c.fill();
    if(j<=1){
      // Scattered light along oblique rock strata and snowfields.
      for(let x=0;x<W;x++){
        const y=line[x], slope=(line[min(W,x+6)]-line[max(0,x-6)])/12;
        const depth=clamp(slope*(x<sx?1:-1)+0.22)*max(0,410-y)*(0.12+0.18*noise(x/23,j*39));
        if(depth>0 && slope*(x<sx?1:-1)>0) path(c,[[x,y],[x+2,y],[x+depth*(x<sx?1:-1),y+depth*r(0.45,1.4)]],dawn?'#ffdfcd55':'#ffedc32a');
      }
    }
    if(j>=2)for(let x=0;x<W;x+=r(1.4,4.4))fir(c,r,x,line[floor(x)]+3,r(5,13)*(j-1),hills[j]);
    if(j<3) {
      const y=(lake?443:488)+j*48;
      rect(c,grad(c,y-100,y+75,['#f6dbeb00',lake?'#b6dad255':'#ffd19e46','#fff2df00']),0,y-100,W,175);
    }
  }
  glow(c,sx,sy,390,lake?'#cff3ff48':'#ff994f82');
  glow(c,sx,sy,120,lake?'#dff4ff28':'#fff3a374');
}
function flock(c,t,id){
  const x=2000-2500*t, y=(id===3?212:244)+36*sin(t*tau);
  for(let i=0;i<9;i++){
    const side=i%2?1:-1;
    const dx=x+i*26+13*sin(i*19.2+t*tau), dy=y+side*i*8+sin(i*4+t*tau*2)*6;
    const w=8+2*sin(i*11), lift=sin(t*tau*(19+i%4)+i*7);
    c.strokeStyle=id===0?'#432739dc':'#252d48c0'; c.lineWidth=1.65;
    c.beginPath(); c.moveTo(dx-w,dy-lift*w*0.65);
    c.quadraticCurveTo(dx-w*0.5,dy-w*(lift*0.32+0.31),dx,dy);
    c.quadraticCurveTo(dx+w*0.42,dy-w*(lift*0.32+0.24),dx+w,dy-lift*w*0.6); c.stroke();
  }
}

// A moving strip tiles exactly at its period. Padding is wrapped before compositing.
function strip(width,height,pad,draw,cycles=1,blur=0) {
  const src=surface(width+pad*2,height);
  src.translate(pad,0); draw(src);
  const tile=surface(width,height);
  for(const x of [-width,0,width])tile.drawImage(src.canvas,x-pad,0);
  const buffer=surface(W+width+8,height);
  if(blur)buffer.filter='blur('+blur+'px)';
  for(let x=-width;x<W+width+8;x+=width)buffer.drawImage(tile.canvas,x,0);
  return (c,t)=>c.drawImage(buffer.canvas,-width*wrap(cycles*t),H-height);
}
function prairie(r) {
  const fields=strip(590,340,0,c=>{
    rect(c,grad(c,0,340,['#f8ad51','#cf5d26','#4d2534']),0,58,590,300);
    for(let i=0;i<4800;i++){
      const x=r(0,590),y=r(56,340), h=r(2,18)*y/120;
      const light=sin(y*0.083+3*noise(x/195,y/135))>0;
      oval(c,light?'#ffde803d':'#601a2238',x,y,r(1,21),h*0.085,-0.16);
    }
    for(let i=0;i<43;i++)fir(c,r,r(0,590),63,r(12,57),'#542c37');
  });
  const grasses=[0,1,2].map(j=>strip([830,1390,1850][j],335,120,c=>{
    const w=[830,1390,1850][j];
    const base=110+j*88;
    for(let i=0;i<3900;i++) {
      const x=r(0,w),y=base+r(0,116)+11*sin(tau*x/w*3),h=r(1,38)*(1+j*0.72);
      const col=['#eb9847','#9a4825','#392034'][j];
      const dx=h*r(0.09,0.55);
      path(c,[[x-2,y+5],[x+dx,y-h],[x+2,y+4]],r()<0.45?col:['#ffc65d','#ee8638','#70332d'][j]);
      if(i%4===0)oval(c,['#ffe393','#ffbf58','#ff9751'][j],x+dx,y-h,1+j,h*0.18,-2.79);
    }
  },j===2?2:1,0.6+j*1.2));
  const bushes=strip(2200,600,200,c=>{
    for(const [x,h] of [[84,344],[159,255],[308,206],[1750,288],[1820,196],[1920,241]])fir(c,r,x,619,h,'#271929','#643336');
    for(let i=0;i<380;i++){
      const x=r(0,2200),y=r(585,638),d=r(20,140);
      path(c,[[x-5,y],[x+0.5*d,y-d],[x+7,y]],'#281727');
    }
  },2,5);
  return (c,t)=>{
    fields(c,t); grasses.forEach(f=>f(c,t));
    glow(c,1140,570,370,'#ffac3b98');
    glow(c,1140,380,220,'#fff5af55');
    bushes(c,t);
  };
}

// Reflection bands have different phase velocities, all integral per cycle.
function lake(c,r) {
  const line=544;
  rect(c,'#10283c',0,529,W,16);
  for(let i=0;i<105;i++) {
    const x=r(0,1)<0.48?r(0,210):r(1100,1520), y=r(512,539);
    rect(c,'#ffb980',x,y,r(0.8,3.2),r(0.9,2.3));glow(c,x,y,10,'#ffc47877');
  }
  const lake=surface();
  lake.translate(0,line); lake.scale(1,-1); lake.drawImage(c.canvas,0,-line);
  const shade=grad(c,line,H,['#86b9c223','#14334b68','#061930e5']);
  const ripples=surface(W,H-line);
  for(let i=0;i<15000;i++) {
    const y=r(0,356),x=r(0,W);
    oval(ripples,r()<0.6?'#b0d2d721':'#00243c27',x,y,r(1,34)*(0.35+y/360),r(0.17,0.91));
  }
  const shore=strip(2050,320,160,g=>{
    for(const [x,h] of [[42,319],[114,189],[184,230],[227,118],[1760,170],[1890,236],[2000,280]])fir(g,r,x,350,h,'#0c2330');
    for(let i=0;i<420;i++){
      const x=r(0,2050),h=r(28,112),dx=r(-38,20);
      path(g,[[x-2,335],[x+dx,335-h],[x+2,335]],'#0d202d');
      if(i%6===0)oval(g,'#122834',x+dx,335-h,3,r(8,19),dx/h);
    }
  },1,3);
  const drops=Array.from({length:330},(_,i)=>[r(0,W),r(0,H),r(0.7,i<30?5.8:2.7),r(),i<19]);
  return (g,t)=>{
    const angle=t*tau;
    for(let y=0;y<356;y+=2){
      const dy=(1+y/38)*(sin(0.31*y-angle*3)+0.68*cos(1.82*y+angle*5));
      const start=max(0,y+dy);
      g.drawImage(lake.canvas,0,start,W,2,0,line+y,W,2);
    }
    rect(g,shade,0,line,W,356); g.drawImage(ripples.canvas,0,line);
    glow(g,405,610,170,'#ffe8bf1f');
    for(let i=0;i<200;i++){
      const k=wrap(i*0.618),x=408+(35+120*k)*sin(i*103+t*tau);
      g.globalAlpha=0.19*(1+sin(i+angle*4));
      oval(g,'#fff5d9',x,551+330*k,1+9*k,0.6);
    }
    g.globalAlpha=1;
    shore(g,t);
    for(const [x0,y0,b,p,slides] of drops){
      const time=wrap(t+p),travel=time-0.122*sin(time*5*tau)/5;
      const y=slides?travel*(H+190)-30:y0;
      const x=x0+(slides?sin(y*0.058)*1.7-y*0.085:0);
      if(slides){
        const streak=g.createLinearGradient(x,y-92,x,y);
        streak.addColorStop(0,'#adcce300');streak.addColorStop(1,'#b7dfea49');
        path(g,[[x+7,y-92],[x+b*0.7,y],[x-b*0.7,y]],streak);
      }
      const h=b*(slides?1.75:1.09);
      oval(g,'#031a3065',x,y,b,h,0.12);
      oval(g,'#c6e3f175',x,y+h*0.49,b*0.77,h*0.43);
      oval(g,'#feffffd2',x-b*0.32,y-h*0.51,b*0.33,b*0.23);
    }
  };
}
function forest(c,r) {
  for(let layer=0;layer<4;layer++){
    const ink=['#a2bf98','#7fa98b','#477d74','#275556'][layer];
    for(let i=0;i<54-layer*13;i++){
      const x=r(-170,W+170);
      const h=r(145,550)+120*layer-285*exp(-pow((x-1060)/270,2));
      fir(c,r,x,800,h,ink,'#cdde9535');
    }
    rect(c,grad(c,0,H,['#497b7520','#fff6b63a','#b2e4c38a']));
    glow(c,1040,203,850,'#fff5c889');
  }
  const ferns=strip(1160,360,110,g=>{
    for(let i=0;i<440;i++){
      const x=r(0,1160);
      fir(g,r,x,400,r(75,326)+sin(x*0.023)*23,'#326253','#99bb6855');
    }
  },1,0.7);
  const rays=surface();
  for(let i=0;i<80;i++){
    const slope=r(-1.48,0.12),x=1050+r(-140,140),w=r(1,66);
    path(rays,[[x,0],[x+w*0.3,0],[x+w+slope*H,H],[x+slope*H,H]],grad(rays,0,H,['#fff9cc16','#fffad810','#fff8ac00']));
  }
  const evergreens=strip(2040,H,340,g=>{
    for(const [x,h] of [[90,1200],[220,900],[437,617],[1330,580],[1500,820],[1560,1220],[1870,860]]) {
      fir(g,r,x,1030,h,'#123f40','#548362');
    }
    for(let i=0;i<5700;i++){
      const x=r(0,2040),y=890+noise(x/219,24)*65+r(-59,70);
      oval(g,r()<0.21?'#5c883e':'#204c39',x,y,r(4,21),r(2,9),r(-1,1));
    }
  },1,1.4);
  const trunks=strip(2610,900,280,g=>{
    for(const x of [32,1870,2470]){
      path(g,[[x-51,910],[x-9,0],[x+30,0],[x+26,910]],'#0a2829');
      for(let i=0;i<13;i++){
        const y=r(-100,460),dx=r(70,265)*(i%2?1:-1);
        path(g,[[x,y+15],[x+dx,y-77],[x,y-9]],'#112c2b');
        for(let k=0;k<51;k++){
          const a=r();
          oval(g,r()<0.9?'#0c2d2b':'#285133',x+a*dx,y-77*a+r(-49,29),r(3,22),r(2,12),r(-1,1));
        }
      }
    }
  },1,5);
  const dust=Array.from({length:98},()=>[r(),r(),r(1,3.3),r(0,tau)]);
  return (g,t)=>{
    ferns(g,t);
    rect(g,grad(g,0,H,['#8fcdaa18','#e3f2c854','#a6cf9269']));
    evergreens(g,t);
    g.globalAlpha=0.8+0.16*cos(t*tau*3);
    g.drawImage(rays.canvas,0,0);
    g.globalAlpha=1;
    glow(g,1040,207,490,'#fff8acba');
    glow(g,1040,207,170,'#fffcd4ed');
    trunks(g,t);
    for(const [a,b,size,p] of dust){
      const x=(W+80)*wrap(a-t)-40, y=H*b+32*sin(t*tau+p);
      g.globalAlpha=0.35+0.3*sin(t*tau*3+p);
      glow(g,x,y,size*5,'#fff7858a');oval(g,'#ffffca',x,y,size);
    }
    g.globalAlpha=1;
  };
}
function clouds(r) {
  // Two periodic banks of low cloud, with scalloped ridges lit from the east.
  const mist=[0,1].map(k=>{
    const width=730+630*k;
    return strip(width,505,0,c=>{
      const im=c.getImageData(0,0,width,505);
      for(let y=0;y<505;y++)for(let x=0;x<width;x++){
        const u=x/width,v=y/505;
        const f=(j)=>fbm((u-j)*width/185,v*7+k*13);
        const n=mix(f(0),f(1),smooth(u));
        const d=(v-0.36-0.19*k)*4+0.77*n;
        const edge=clamp((d-0.02)*2.1);
        const i=(y*width+x)*4;
        const bright=clamp(1-abs(d-0.18)*0.72+0.45*n);
        im.data.set([116+122*bright-16*k,92+102*bright,155+46*bright,edge*235],i);
      }
      c.putImageData(im,0,0);
    });
  });
  const peaks=strip(2210,420,130,g=>{
    for(let x=0;x<2210;x++){
      const y=305-164*cos(tau*x/2210)+42*mix(fbm(x/133,8),fbm((x-2210)/133,8),smooth(x/2210));
      rect(g,'#211f3c',x,y,1.3,450);
      if(x%4===0)fir(g,r,x,y+13,r(22,111),'#211f3c');
    }
  },1,1.6);
  return (g,t)=>{
    mist.forEach(bank=>bank(g,t));
    glow(g,550,450,520,'#ffc3a769');
    peaks(g,t);
    for(let i=0;i<36;i++){
      const x=wrap(i*0.619)*W,y=wrap(i*0.183)*202;
      g.globalAlpha=0.48+0.43*sin(t*tau*(i%3+1)+i);
      glow(g,x,y,8,'#ffe1f777'); oval(g,'#fffdfd',x,y,1.2);
      if(i%8===0){oval(g,'#fffbee',x,y,0.5,6);oval(g,'#fffbee',x,y,4,0.5)}
    }
    g.globalAlpha=1;
  };
}

export function scene(id) {
  const c=surface(), r=random(200+id);
  sky(c,id,r);
  if(id!==2)mountains(c,id,r);
  const draw=[()=>prairie(r),()=>lake(c,r),()=>forest(c,r),()=>clouds(r)][id]();
  const frame=surface();
  return phase=>{
    const t=wrap(phase);
    frame.drawImage(c.canvas,0,0);
    if(id!==2)flock(frame,t,id);
    draw(frame,t);
    return frame.canvas;
  };
}
