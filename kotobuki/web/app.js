'use strict';
const $=id=>document.getElementById(id);
const DEMO=window.KOTOBUKI_CONFIG?.demo!==false, SETTINGS=window.KOTOBUKI_CONFIG||{}, SERVER=SETTINGS.server===true, STATIC=DEMO&&!SERVER;
let clockOffset=SERVER&&SETTINGS.server_now?SETTINGS.server_now-Date.now():0;const nowDate=()=>Date.now()+clockOffset;
let N=DEMO?2000:0, ME=STATIC?26:-1, loggedIn=STATIC, globalStats=null, myStats=null, loadPending=false, loadPromise=null; const TAU=Math.PI*2, GOLD='#f1d8a1';
const fmt=n=>n.toLocaleString('en-US');
const rng=(seed)=>()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const random=rng(2027);
const first=['Amara','Nia','Kwame','Zuri','Kofi','Amani','Imani','Sade','Jamal','Ayana','Tariq','Noah','Maya','Malik','Sanaa','Jordan','Zola','Dara','Asha','Kai','Sam','Demi','Riley','Ari','Morgan','Jules','Sky','Tobi','Nala','Ellis','Emery','Reese','Ayo','Tayo','Rae','Jay','Kaya','Sage','Milan','Aden'];
const tags=['Nebula','Byte','Moon','Nova','Orbit','Spark','Solis','River','Lumen','Dawn','Code','Atlas','Cosmos','Star','Pixel','Aurora','Comet','Echo','Cloud','Zenith','Cedar','Sable','Bloom','Wren','Aster','Vale','Juniper','Skye','Saffron','Cobalt','Wave','Lyra','Indigo','Ember','Pallas','Vega','Clover','Aria','Delta','Tide','Nexus','Terra','Halo','Zen','Opal','Ash','Iris','Onyx','Sol','Quest'];
let state;
if(STATIC){try{state=JSON.parse(localStorage.getItem('kotobuki-2027-v3'))}catch{}}
if(!state||!Array.isArray(state.discovered)) state={awakened:false,discovered:[],waved:[],light:[],connected:[],phase:'auto',tz:'Europe/Berlin'};
state.waved??=[];state.light??=[];state.connected??=[];state.incoming=[];state.discoverable=DEMO;state.phase='auto';if(SERVER)state.tz=SETTINGS.timezone||'Europe/Berlin';
let conversationPrompts=Object.create(null),nextIncoming=null;
function save(){if(STATIC){try{localStorage.setItem('kotobuki-2027-v3',JSON.stringify(state))}catch{}}updateStats()}
let stars=Array.from({length:N},(_,i)=>{
 const rr=Math.pow(random(),.74),a=(i%5)*TAU/5+(random()-.5)*(.35+rr*.46)+rr*5.7;
 const name=STATIC?(i===ME?'Your star':first[i%first.length]+' '+tags[Math.floor(i/first.length)]):'Quiet star '+String(i+1).padStart(4,'0');
 const handle=STATIC?(i===ME?'@you':('@'+name.toLowerCase().replace(' ','_')+'_'+(i+1))):'';
 return {i,number:i+1,id:String(i),name,handle,discoverable:true,r:rr,a,z:(random()-.5)*(.09+rr*.12),size:.36+Math.pow(random(),3)*1.3,tw:random()*TAU,drift:random(),warm:rr<.33||random()<.11,bright:random()<.12,x:0,y:0,vx:0,vy:0,tx:0,ty:0};
});
const colors=['#77584c','#506a8c','#70638a','#396a73','#8a7353','#3c5a50','#745b75'];
const c=$('sky'),ctx=c.getContext('2d',{alpha:false}),stage=$('stage');let W=0,H=0,dpr=1,cx=0,cy=0,R=0,zoom=1,selected=-1,hovered=-1,pointer={x:0,y:0,on:false,down:false,startX:0,startY:0,moved:false},clock=0,last=0,paused=matchMedia('(prefers-reduced-motion: reduce)').matches,focusUntil=0,gatherUntil=0,sequence=null,toastTimer,backdrop;
let currentPhase='',nextTarget=0,shapeYear=[],shapeBrand=[],brandImage=null;
const bgStars=Array.from({length:300},()=>({u:random(),v:random(),r:.25+random()*.55,alpha:.12+random()*.4,tw:random()*TAU}));
function zoneTarget(zone){const d=Date.UTC(2027,0,1,0,0,0);let t=d;try{for(let i=0;i<3;i++){const parts=Object.fromEntries(new Intl.DateTimeFormat('en-CA',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).formatToParts(new Date(t)).filter(p=>p.type!=='literal').map(p=>[p.type,+p.value]));const actual=Date.UTC(parts.year,parts.month-1,parts.day,parts.hour,parts.minute,parts.second);t+=d-actual;}return t}catch{return d}}
function phase(){return state.phase==='auto'?(nowDate()>=nextTarget?'living':'gathering'):state.phase}
function locked(){return phase()==='gathering'}
function lockNote(){if(sequence)return;const d=$('lockedDialog');if(!d.open)d.showModal();updateLockedTime()}
function updateLockedTime(){$('lockedTime').textContent='UNLOCKS · 01 JAN 2027 · '+state.tz.replaceAll('_',' ').toUpperCase()}
let activityAttempted=false, activityConnectPromise=null;
function embeddedActivity(){return SERVER&&!DEMO&&!!window.KotobukiActivity}
async function connectDiscord(retry=false){
 if(!embeddedActivity()||locked())return false;
 if(activityConnectPromise)return activityConnectPromise;
 if(activityAttempted&&!retry)return false;
 activityAttempted=true;
 activityConnectPromise=(async()=>{
   try{await window.KotobukiActivity.signIn();return true}
   catch(error){notify(error?.message||'Discord could not connect. Try Find my star again.');return false}
 })();
 try{return await activityConnectPromise}finally{activityConnectPromise=null}
}
function guard(){if(sequence)return false;if(locked()){lockNote();return false}if(!loggedIn){if(DEMO){notify('The demo sky is loading. Try again shortly.');loadSky()}else if(embeddedActivity()){loadSky(true);notify('Connecting to Discord…')}else $('loginGate').classList.remove('hidden');return false}return true}
function refreshCountdown(){
 let p=phase();if(currentPhase!==p){currentPhase=p;const living=p!=='gathering';stage.classList.toggle('countdown',!living);stage.parentElement.classList.toggle('locked',!living);
 $('phaseLabel').textContent=living?'THE ETERNAL SKY':'THE GATHERING';$('clockLabel').textContent=living?'A SKY WE WILL ALWAYS SHARE':'UNTIL OUR NEXT CHAPTER';
 $('digits').classList.toggle('hidden',living);$('clockZone').classList.toggle('hidden',living);$('revealBtn').classList.toggle('hidden',!living);$('skyMode').textContent=living?'GRAVITY ACTIVE':'AWAITING MIDNIGHT';
 $('discoverHint').textContent=living?'Meet someone unexpected':'Opens January 1';$('gatherHint').textContent=living?'See all of us as one':'Opens January 1';$('searchControlHint').textContent=living?'Find a particular light':'Opens January 1';
 pointer.on=false;pointer.down=false;closeProfile();if(!living){$('loginGate').classList.add('hidden');gatherUntil=0;zoom=1;if(SERVER)resetAnonymous(globalStats?.stars??(DEMO?2000:0));}
 layout();if(living&&SERVER)loadSky();if(living&&$('lockedDialog').open)$('lockedDialog').close();
 }
 let sec=Math.max(0,Math.floor((nextTarget-nowDate())/1000));if(state.phase==='gathering'&&sec===0)sec=3*86400+14*3600+27*60+18;
 const parts=[Math.floor(sec/86400),Math.floor(sec/3600)%24,Math.floor(sec/60)%60,sec%60];['dd','hh','mm','ss'].forEach((k,i)=>$(k).textContent=String(parts[i]).padStart(2,'0'));
 $('clockZone').textContent='01 JAN 2027 · '+state.tz.replaceAll('_',' ').toUpperCase()+(state.phase==='gathering'?' · PREVIEW':'');updateLockedTime();
}
function sprite(color){let a=document.createElement('canvas');a.width=a.height=64;let g=a.getContext('2d'),gr=g.createRadialGradient(32,32,0,32,32,31);gr.addColorStop(0,color);gr.addColorStop(.14,color);gr.addColorStop(.33,color.replace('1)', '.22)'));gr.addColorStop(1,color.replace('1)', '0)'));g.fillStyle=gr;g.fillRect(0,0,64,64);return a}
const warmGlow=sprite('rgba(255,215,145,1)'),coolGlow=sprite('rgba(167,196,255,1)'),whiteGlow=sprite('rgba(255,248,213,1)');
function makeShape(str){const a=document.createElement('canvas');a.width=800;a.height=270;const k=a.getContext('2d');k.fillStyle='white';k.font=str==='2027'?'bold 220px Georgia':'bold 190px Georgia';k.textAlign='center';k.textBaseline='middle';if(str==='BPD'&&brandImage){const size=Math.min(680/brandImage.width,230/brandImage.height);k.drawImage(brandImage,400-brandImage.width*size/2,135-brandImage.height*size/2,brandImage.width*size,brandImage.height*size)}else k.fillText(str,400,137);const d=k.getImageData(0,0,800,270).data,pts=[];for(let y=0;y<270;y+=3)for(let x=0;x<800;x+=3)if(d[(y*800+x)*4+3]>100)pts.push([x/800-.5,y/270-.5]);let rand=rng(str==='2027'?2027:207);for(let i=pts.length-1;i>0;i--){let j=Math.floor(rand()*(i+1));[pts[i],pts[j]]=[pts[j],pts[i]]}return Array.from({length:N},(_,i)=>pts.length?pts[i%pts.length]:[0,0])}
shapeYear=makeShape('2027');shapeBrand=makeShape('BPD');
function layout(){W=c.clientWidth;H=c.clientHeight;if(!W||!H)return;dpr=Math.min(devicePixelRatio||1,2);c.width=Math.round(W*dpr);c.height=Math.round(H*dpr);ctx.setTransform(dpr,0,0,dpr,0,0);const mobile=W<700,centered=locked();cx=W*(centered||mobile?.5:.66);cy=H*(centered?.50:mobile?.52:.445);R=centered?Math.min(W*(mobile?.56:.41),H*.62):mobile?Math.min(W*.48,H*.26):Math.min(W*.36,H*.61);backdrop=document.createElement('canvas');backdrop.width=Math.round(W*dpr);backdrop.height=Math.round(H*dpr);const b=backdrop.getContext('2d');b.scale(dpr,dpr);b.fillStyle='#060914';b.fillRect(0,0,W,H);const field=b.createRadialGradient(cx,cy,0,cx,cy,R*1.6);field.addColorStop(0,'#1b243e');field.addColorStop(.25,'#101831');field.addColorStop(.64,'#090f20');field.addColorStop(1,'#060914');b.fillStyle=field;b.fillRect(0,0,W,H);for(const t of bgStars){b.globalAlpha=t.alpha;b.fillStyle='#adbedf';b.beginPath();b.arc(t.u*W,t.v*H,t.r,0,TAU);b.fill()}b.globalAlpha=1;
 for(const s of stars){base(s);s.x=s.tx;s.y=s.ty;s.vx=0;s.vy=0}
}
function base(s){let a=s.a+clock*.000062/(.48+s.r);let drift=Math.sin(clock*.0005+s.tw)*2.7;let rr=s.r*R*zoom;let ox=Math.cos(a)*rr,oy=Math.sin(a)*rr*.68+s.z*R*zoom;
 let rotation=-.21;s.tx=cx+ox*Math.cos(rotation)-oy*Math.sin(rotation)+drift;s.ty=cy+ox*Math.sin(rotation)+oy*Math.cos(rotation)+Math.cos(clock*.0004+s.tw)*1.9;}
new ResizeObserver(layout).observe(c);layout();
function strokeLine(x1,y1,x2,y2,alpha=.25){ctx.strokeStyle='rgba(233,202,140,'+alpha+')';ctx.lineWidth=.75;ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke()}
function orbitGuides(centerX,centerY,r){ctx.save();ctx.translate(centerX,centerY);ctx.rotate(-.21);ctx.strokeStyle='rgba(190,166,118,.13)';ctx.lineWidth=.7;for(let m of [.29,.55,.81,1.04]){ctx.beginPath();ctx.ellipse(0,0,r*m,r*m*.68,0,0,TAU);ctx.stroke()}ctx.strokeStyle='rgba(197,171,122,.24)';ctx.setLineDash([1,9]);ctx.beginPath();ctx.ellipse(0,0,r*1.075,r*.73,0,0,TAU);ctx.stroke();ctx.restore()}
function renderFrame(now){
 const dt=last?Math.min(2.2,(now-last)/16.667):1;last=now;if(!paused||sequence||gatherUntil>now||pointer.on||focusUntil>now)clock+=16.667*dt;
 if(!W||!H){requestAnimationFrame(renderFrame);return}
 let t=sequence?(now-sequence.start)/1000:0,cin=!!sequence;
 if(cin&&t>=30){finishReveal();cin=false;t=0}
 ctx.drawImage(backdrop,0,0,W,H);
 const galaxyCenterX=cin?W*.5:cx,galaxyCenterY=cin?H*.42:cy;
 if(!cin&&!locked())orbitGuides(cx,cy,R*zoom);
 // Diffuse core and spiral dust are rendered behind the individual, selectable member stars.
 const core=ctx.createRadialGradient(galaxyCenterX,galaxyCenterY,0,galaxyCenterX,galaxyCenterY,R*.62);
 core.addColorStop(0,'rgba(255,221,158,.28)');core.addColorStop(.12,'rgba(245,187,115,.14)');core.addColorStop(.45,'rgba(120,119,164,.09)');core.addColorStop(1,'rgba(20,25,48,0)');ctx.fillStyle=core;ctx.fillRect(0,0,W,H);
 let focus=selected>=0&&now<focusUntil&&!cin,active=pointer.on&&!cin&&!focus&&!locked()&&loggedIn,attracted=[];
 let px=pointer.x,py=pointer.y,rad=W<700?94:153;
 if(active){let g=ctx.createRadialGradient(px,py,0,px,py,rad);g.addColorStop(0,'rgba(243,204,135,.10)');g.addColorStop(1,'rgba(243,204,135,0)');ctx.fillStyle=g;ctx.fillRect(px-rad,py-rad,rad*2,rad*2)}
 const gathering=now<gatherUntil&&!cin;
 const focusX=W<700?W*.38:W*.56,focusY=W<700?H*.51:H*.45;
 const linked=new Set(state.connected);
 for(const s of stars){
  base(s);let tx=s.tx,ty=s.ty;
  if(!cin&&(locked()||(!active&&!focus&&!gathering&&selected<0))){let pulse=(1-Math.cos(clock*.00012))/2,weight=(locked()?.60:.30)*pulse,a=s.i*2.399963+clock*.000025,rr=Math.sqrt((s.i+.5)/Math.max(N,1))*R*.62;tx=tx*(1-weight)+(cx+Math.cos(a)*rr)*weight;ty=ty*(1-weight)+(cy+Math.sin(a)*rr*.74)*weight}
  let dx=px-tx,dy=py-ty,dist=Math.hypot(dx,dy),mag=active&&dist<rad;
  if(cin){const sx=Math.min(W*.83,820),sy=sx*.3375;
   if(t<4){tx=W*.5+(tx-cx)*(1-t*.07);ty=H*.42+(ty-cy)*(1-t*.07)}
   else if(t<12){let p=shapeYear[s.i];tx=W*.5+p[0]*sx;ty=H*.42+p[1]*sy}
   else if(t<20){let p=shapeBrand[s.i];tx=W*.5+p[0]*sx;ty=H*.42+p[1]*sy}
   else if(t<25){let a=s.i*2.399963,rr=Math.sqrt(s.i/N)*Math.min(R,210);tx=W*.5+Math.cos(a)*rr;ty=H*.42+Math.sin(a)*rr*.65}
  }else if(gathering){let p=shapeYear[s.i],sz=Math.min(W*.64,600);tx=(W<700?W*.5:W*.62)+p[0]*sz;ty=cy+p[1]*sz*.36}
  else if(focus&&s.i===selected){tx=focusX;ty=focusY}
  else if(mag){let strength=.85*Math.sqrt(1-dist/rad);tx+=dx*strength;ty+=dy*strength;attracted.push(s)}
  if(focus&&s.i!==selected){let dd=Math.hypot(tx-focusX,ty-focusY);if(dd<55&&dd>0){tx+=((tx-focusX)/dd)*(55-dd)*.45;ty+=((ty-focusY)/dd)*(55-dd)*.45}}
  if(!paused||cin||gathering||focus||active||Math.abs(tx-s.x)>.3||Math.abs(ty-s.y)>.3){s.vx=(s.vx+(tx-s.x)*(cin?.029:.021)*dt)*Math.pow(.89,dt);s.vy=(s.vy+(ty-s.y)*(cin?.029:.021)*dt)*Math.pow(.89,dt);s.x+=s.vx*dt;s.y+=s.vy*dt}
  const lit=s.glow||s.i===ME&&state.awakened||linked.has(s.i)||state.light.includes(s.i);
  const gold=cin&&t>=4&&t<25||mag||lit||s.warm;
  const tw=.70+.30*Math.sin(clock*.0011+s.tw),alpha=cin&&t<4?.33+.18*tw:Math.min(1,(s.bright?.88:.50)+tw*.21+(mag?.18:0)+(lit?.22:0));
  let size=s.size*(mag?1.32:1)*(lit?1.4:1);
  if(s.bright||lit||mag&&s.i%9===0){const spr=gold?warmGlow:coolGlow;let k=(s.bright?8:6)*size;ctx.globalAlpha=(lit?.9:.75)*alpha;ctx.drawImage(spr,s.x-k,s.y-k,k*2,k*2)}
  ctx.globalAlpha=alpha;ctx.fillStyle=gold?(s.bright?'#fff3c9':'#e7c68e'):(s.bright?'#dceaff':'#b4c6e8');ctx.beginPath();ctx.arc(s.x,s.y,size,0,TAU);ctx.fill();ctx.globalAlpha=1;
 }
 // Only a small subset of nearby lights is connected; release naturally as the cursor moves.
 if(active){const arr=attracted.sort((a,b)=>Math.hypot(a.x-px,a.y-py)-Math.hypot(b.x-px,b.y-py)).filter((_,i)=>i%4===0).slice(0,22);for(let i=0;i<arr.length;i++){let a=arr[i],best=null,dd=90;for(let j=i+1;j<arr.length;j++){let b=arr[j],d=Math.hypot(a.x-b.x,a.y-b.y);if(d<dd){dd=d;best=b}}if(best)strokeLine(a.x,a.y,best.x,best.y,.38*(1-dd/110))}}
 if(!cin){let me=stars[ME];for(let i of linked){let s=stars[i];if(s&&me)strokeLine(me.x,me.y,s.x,s.y,.22)}
  if(selected>=0){let s=stars[selected],r=9+Math.sin(clock*.003)*2;ctx.drawImage(whiteGlow,s.x-23,s.y-23,46,46);ctx.strokeStyle='#edcd91';ctx.lineWidth=1;ctx.beginPath();ctx.arc(s.x,s.y,r,0,TAU);ctx.stroke();ctx.fillStyle='#fff4c9';ctx.beginPath();ctx.arc(s.x,s.y,2.7,0,TAU);ctx.fill()}
 }
 if(active&&!gathering){let s=nearest(px,py);if(s&&Math.hypot(s.x-px,s.y-py)<18){hovered=s.i;const lab=$('hoverLabel');lab.textContent=s.name;lab.style.display='block';lab.style.left=Math.max(10,Math.min(W-150,s.x+12))+'px';lab.style.top=Math.max(35,s.y-23)+'px'}else{$('hoverLabel').style.display='none';hovered=-1}}else{$('hoverLabel').style.display='none';hovered=-1}
 if(cin)updateNarration(t);
 requestAnimationFrame(renderFrame);
}
function nearest(x,y){let s0=null,min=Infinity;for(let s of stars){let d=(s.x-x)**2+(s.y-y)**2;if(d<min){s0=s;min=d}}return s0}
function pos(e){const r=c.getBoundingClientRect();return{x:e.clientX-r.left,y:e.clientY-r.top}}
c.addEventListener('pointermove',e=>{if(sequence||locked()||!loggedIn)return;Object.assign(pointer,pos(e));pointer.on=true;if(pointer.down&&Math.hypot(pointer.x-pointer.startX,pointer.y-pointer.startY)>8)pointer.moved=true});
c.addEventListener('pointerdown',e=>{if(sequence)return;if(!guard())return;Object.assign(pointer,pos(e));pointer.startX=pointer.x;pointer.startY=pointer.y;pointer.down=true;pointer.on=true;pointer.moved=false;if(e.pointerType!=='mouse')c.setPointerCapture(e.pointerId)});
c.addEventListener('pointerup',e=>{if(sequence||locked()||!loggedIn||!pointer.down)return;Object.assign(pointer,pos(e));if(!pointer.moved){let s=nearest(pointer.x,pointer.y);if(s&&Math.hypot(s.x-pointer.x,s.y-pointer.y)<48)selectStar(s.i)}pointer.down=false;if(e.pointerType!=='mouse')pointer.on=false});
c.addEventListener('pointerleave',()=>{pointer.on=false;pointer.down=false});c.addEventListener('pointercancel',()=>{pointer.on=false;pointer.down=false});
function updateStats(){
 const v=globalStats||{stars:DEMO?N:0,awakened:STATIC&&state.awakened?1:0,encounters:STATIC?state.discovered.length:0,waves:STATIC?state.waved.length:0,lights:STATIC?state.light.length:0,connections:STATIC?state.connected.length:0};
 $('starCount').textContent=fmt(v.stars);$('skyTotal').textContent=fmt(v.stars)+' LIGHTS';$('countdownLine').textContent=v.stars===2000?'Two thousand lights. One shared tomorrow.':v.stars>0?fmt(v.stars)+' lights. One shared tomorrow.':'One sky. One shared tomorrow.';
 $('awakenedCount').textContent=fmt(v.awakened);$('encounterCount').textContent=fmt(v.encounters);
 $('lightCount').textContent=fmt(v.waves+v.lights);$('connectionCount').textContent=fmt(v.connections);
 $('sky').setAttribute('aria-label','Animated galaxy containing '+fmt(v.stars)+' community stars');
}
function seededStar(m,i){
 const rand=rng(parseInt(m.id.slice(0,8),16)|0),rr=rand()**.74,a=(m.number%5)*TAU/5+(rand()-.5)*(.35+rr*.46)+rr*5.7;
 return {...m,i,name:m.name||(m.mine?'Your star':'Quiet star '+String(m.number).padStart(4,'0')),handle:m.handle||'',r:rr,a,z:(rand()-.5)*(.09+rr*.12),size:.36+rand()**3*1.3,tw:rand()*TAU,drift:rand(),warm:rr<.33||rand()<.11,bright:rand()<.12,x:0,y:0,vx:0,vy:0,tx:0,ty:0};
}
function resetAnonymous(count){
 if(STATIC)return;loggedIn=false;ME=-1;myStats=null;conversationPrompts=Object.create(null);nextIncoming=null;closeProfile();state.connected=[];state.light=[];state.incoming=[];state.waved=[];state.discovered=[];state.awakened=false;
 $('logoutBtn').classList.add('hidden');
 count=Math.max(0,Math.min(10000,count||0));if(stars.length!==count||stars.some(s=>!s.id.startsWith('anon-'))){
 stars=Array.from({length:count},(_,i)=>seededStar({id:'anon-'+i,number:i+1,name:null,discoverable:false},i));
 // Seed anonymous particles independently; no production member keys or names are sent before midnight.
 stars.forEach((s,i)=>{const rand=rng(i*131+2027);s.r=rand()**.74;s.a=i%5*TAU/5+(rand()-.5)*(.35+s.r*.46)+s.r*5.7;s.size=.36+rand()**3*1.3;s.tw=rand()*TAU;s.z=(rand()-.5)*.12;s.warm=s.r<.33||rand()<.11;s.bright=rand()<.12});
 N=stars.length;shapeYear=makeShape('2027');shapeBrand=makeShape('BPD');layout()
 }
}
function applySky(data){
 if(locked())return;
 const unchanged=stars.length===data.stars.length&&stars.every((s,i)=>s.id===data.stars[i].id);
 if(!unchanged){closeProfile();gatherUntil=0;stars=data.stars.map(seededStar);N=stars.length;shapeYear=makeShape('2027');shapeBrand=makeShape('BPD');layout()}
 else for(let i=0;i<stars.length;i++){let m=data.stars[i];Object.assign(stars[i],{name:m.name||(m.mine?'Your star':'Quiet star '+String(m.number).padStart(4,'0')),handle:m.handle||'',avatar:m.avatar,discoverable:m.discoverable,glow:m.glow})}
 const index=new Map(stars.map(s=>[s.id,s.i]));ME=index.get(data.me)??-1;state.awakened=data.awakened;state.discoverable=data.discoverable;
 for(let k of ['discovered','waved','light','incoming','connected'])state[k]=(data[k]||[]).map(id=>index.get(id)).filter(i=>i!==undefined);
 myStats=data.my_stats||null;conversationPrompts=data.conversations||Object.create(null);nextIncoming=index.get(data.next_wave)??null;globalStats=data.stats;loggedIn=true;$('loginGate').classList.add('hidden');if(!DEMO)$('logoutBtn').classList.remove('hidden');
 updateStats();if(selected>=0&&!sequence)showProfile(selected);
}
function requireLogin(message,show=false){
 resetAnonymous(globalStats?.stars??0);if(show&&!locked()&&!embeddedActivity())$('loginGate').classList.remove('hidden');if(message)$('gateMessage').textContent=message;updateStats()
}
function previewHeaders(){return {...(DEMO&&state.phase==='living'?{'X-Kotobuki-Preview':'1'}:{}),...(window.KotobukiActivity?.headers()||{})}}
async function loadSky(retry=false){
 if(STATIC||locked())return;if(loadPending)return loadPromise;loadPending=true;
 loadPromise=(async()=>{try{let response=await fetch('/api/sky',{cache:'no-store',headers:previewHeaders()});
 if(response.status===401&&embeddedActivity()){
   const expired=!!window.KotobukiActivity.headers().Authorization;
   if(expired)window.KotobukiActivity.clear();
   if(await connectDiscord(retry||expired))response=await fetch('/api/sky',{cache:'no-store',headers:previewHeaders()});
 }
 if(response.status===401){requireLogin();return}if(response.status===423){notify('The stars are still gathering.');return}if(!response.ok)throw Error('Could not load the universe.');applySky(await response.json())}
 catch{if(loggedIn)notify('Connection interrupted. Your sky will reconnect shortly.');else if(DEMO)notify('The local demo API is unavailable. Restart Kotobuki.')}finally{loadPending=false}})();return loadPromise
}
let busy=false;
async function sendAction(action,target,enabled){
 if(busy){notify('Give the stars a moment…');return false}if(!guard())return false;busy=true;
 try{const response=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json','X-Kotobuki-Request':'1',...previewHeaders()},body:JSON.stringify({action,target:target===undefined?null:stars[target]?.id,enabled:enabled===undefined?null:enabled,nonce:action==='wave'?(SETTINGS.converse_notify_sender?'pair-share-notify-v1':'pair-share-v1'):null})});
 if(response.status===401){
   if(embeddedActivity()){
     window.KotobukiActivity.clear();requireLogin();loadSky(true);
     notify('Reconnecting to Discord. Please try again in a moment.');
   }else requireLogin('Your session expired. Please sign in again.',true);
   return false
 }
 if(response.status===423){lockNote();return false}
 const data=await response.json();if(!response.ok){notify(typeof data.detail==='string'?data.detail:'Action could not be completed.');return false}
 applySky(data);return true
 }catch{notify('Unable to reach the sky. Please try again.');return false}finally{busy=false}
}
function notify(msg){clearTimeout(toastTimer);$('toast').textContent=msg;$('toast').classList.remove('hidden');toastTimer=setTimeout(()=>$('toast').classList.add('hidden'),3500)}
function addUnique(key,i){if(!state[key].includes(i)){state[key].push(i);save();return true}return false}
function button(label,fn,primary=false,disabled=false){const b=document.createElement('button');b.textContent=label;b.className=primary?'primary':'subtle';b.disabled=disabled;b.addEventListener('click',fn);return b}
function selectStar(i,record=true){if(!guard()||!stars[i])return;if(selected!==i)$('profile').scrollTop=0;selected=i;focusUntil=performance.now()+2400;gatherUntil=0;pointer.on=false;if(i!==ME&&record){if(STATIC)addUnique('discovered',i);else if(!state.discovered.includes(i))sendAction('discover',i)}showProfile(i)}
let converseSharing=false;
function converseEmbedded(){return SERVER&&!DEMO&&!!window.KotobukiActivity}
async function openConverseMessage(url){
 if(!/^https:\/\/discord\.com\/channels\/\d+\/\d+\/\d+$/.test(url||'')){notify('The conversation link is not available yet.');return}
 try{
  if(converseEmbedded()){
   const opened=await window.KotobukiActivity.openDiscordMessage(url);
   if(opened===false)notify('Your question is shared. Open the conversation whenever you are ready.');
  }else window.open(url,'_blank','noopener,noreferrer');
 }catch{notify('Your question is shared in #kotobuki-converse. Use Open the conversation to try again.')}
}
async function shareConverse(i){
 if(!guard()||!stars[i])return;
 if(busy){notify('Give the stars a moment…');return}
 const key=stars[i].id, own=stars[ME]?.id, info=conversationPrompts[key];
 if(!info)return;
 if(info.state==='posted'){await openConverseMessage(info.message_url);return}
 if(info.state!=='ready'||!SETTINGS.converse_enabled||DEMO)return;
 busy=true;converseSharing=true;
 if(selected===i)showProfile(i);
 try{
  const response=await fetch('/api/converse',{method:'POST',
   headers:{'Content-Type':'application/json','X-Kotobuki-Request':'1',...previewHeaders()},
   body:JSON.stringify({target:key})});
  if(response.status===401){
   if(converseEmbedded()){window.KotobukiActivity.clear();requireLogin();loadSky(true);}
   else requireLogin('Your session expired. Please sign in again.',true);
   return;
  }
  if(response.status===423){lockNote();return}
  let data;
  try{data=await response.json()}catch{
   notify('Conversation request returned HTTP '+response.status+'. Check the private channel and server log.');
   await loadSky();return;
  }
  if(!response.ok){notify(typeof data.detail==='string'?data.detail:'Could not share the conversation (HTTP '+response.status+').');await loadSky();return}
  if(!loggedIn||stars[ME]?.id!==own)return;
  conversationPrompts[key]=data;
  notify('Your conversation starter is shared in Discord.');
  if(data.state==='posted'){
   if(nextIncoming===i)nextIncoming=null;
   await loadSky();
   await openConverseMessage(data.message_url);
  }
 }catch{notify('Could not confirm the share. Check the conversation channel before trying again.');await loadSky()}
 finally{busy=false;converseSharing=false;if(selected>=0&&!sequence)showProfile(selected)}
}
function renderConverse(actions,i){
 const info=conversationPrompts[stars[i].id];
 if(!info){
  if(!DEMO){const p=document.createElement('p');p.className='handle';p.textContent='✧ Connected · you have both waved';actions.append(p)}
  return;
 }
 const pane=document.createElement('div');pane.className='converse-pane';
 const title=document.createElement('p');title.className='converse-title';title.textContent='Two stars, one connection.';
 const prompt=document.createElement('p');prompt.className='converse-question';prompt.textContent=info.prompt;
 pane.append(title,prompt);
 const note=document.createElement('p');note.className='converse-note';
 if(info.state==='posted'){
  pane.append(button('Open the conversation',()=>openConverseMessage(info.message_url),true));
  note.textContent='This question is shared in Discord. Everyone is welcome to join.';
 }else if(info.state==='reserved'||info.state==='uncertain'){
  note.textContent='This question may already be shared. Check the conversation channel before retrying.';
 }else if(DEMO){
  note.textContent='Preview only. No Discord message will be sent.';
 }else if(!SETTINGS.converse_enabled){
  note.textContent='The conversation channel is not configured for this mode yet.';
 }else {
  pane.append(button('✦ Take conversation to Discord',()=>shareConverse(i),true,converseSharing));
  note.textContent=info.partner_named
   ?(SETTINGS.test_open?'Shares both names in the rehearsal channel. No test pings.':(SETTINGS.converse_notify_sender&&info.partner_notifiable?'Shares both names and notifies your partner once in #kotobuki-converse.':'Shares both names in #kotobuki-converse. No pings.'))
   :'Shares your name only in #kotobuki-converse; your partner has not agreed to public attribution.';
 }
 pane.append(note);actions.append(pane);
}

function showProfile(i){let s=stars[i];if(!s)return;let mine=i===ME;const p=$('profile');p.classList.toggle('has-converse',!mine&&!!conversationPrompts[s.id]&&state.connected.includes(i));p.classList.remove('hidden');$('profileLabel').textContent=mine?'YOUR PLACE IN THE UNIVERSE':'CELESTIAL ENCOUNTER';$('profileName').textContent=s.name;$('profileHandle').textContent=(s.handle?s.handle+' · ':'')+'Star '+String(s.number).padStart(4,'0');$('avatar').replaceChildren();$('avatar').textContent=mine?'✦':s.discoverable?s.name.split(' ').map(x=>x[0]).slice(0,2).join(''):'✧';if(s.avatar&&s.avatar.startsWith('https://cdn.discordapp.com/')){let img=document.createElement('img');img.src=window.KotobukiActivity?window.KotobukiActivity.avatar(s.avatar):s.avatar;img.alt='';$('avatar').replaceChildren(img)}$('avatar').style.background='linear-gradient(145deg,'+colors[i%colors.length]+',#182238)';$('profileDescription').textContent=mine?(state.awakened?'The sky is a little brighter because you stopped by.':'Out of thousands of lights, this one is yours. No words needed.'):DEMO?'Your paths have crossed in the BPD universe. This is a simulated community member.':s.discoverable?'Your paths have crossed in the BPD universe.':'This light is keeping its identity private, and still belongs to our sky.';
 if(!mine&&!DEMO&&s.discoverable&&state.discoverable&&!state.waved.includes(i)){
  $('profileDescription').textContent=SETTINGS.converse_notify_sender
   ?'A mutual wave lets either of you share both names in #kotobuki-converse and notify their partner once.'
   :'A mutual wave lets either of you share both names in #kotobuki-converse. No pings.';
 }
 let actions=$('profileActions');actions.replaceChildren();
 if(mine){actions.append(button(state.awakened?'✓ Your star is awakened':'✦ Awaken my star',async()=>{if(STATIC){state.awakened=true;save();showProfile(i)}else if(!await sendAction('awaken'))return;notify('Your light is part of our sky.')},true,state.awakened));
 let counts=document.createElement('div');counts.className='profile-counts';for(let [label,value] of [[(myStats?.waves_received??state.connected.length)>1?'Waves received':'Wave received',myStats?.waves_received??state.connected.length],['Connections',myStats?.connections??state.connected.length]]){let div=document.createElement('div'),b=document.createElement('b'),caption=document.createElement('small');b.textContent=fmt(value);caption.textContent=label;div.append(b,caption);counts.append(div)}actions.append(counts);
 if(!DEMO){actions.append(button(state.discoverable?'Keep my identity private':'Make my star visible again',async()=>{if(await sendAction('visibility',undefined,!state.discoverable))notify(state.discoverable?'Your name is now discoverable by verified BPD members.':'Your star remains; your identity is private.')}));
 }
 if(nextIncoming!==null&&stars[nextIncoming]){const j=nextIncoming;let incoming=document.createElement('div');incoming.className='incoming';incoming.textContent='Wave received';incoming.append(button('✧ '+stars[j].name+(state.connected.includes(j)?' · connected':''),()=>selectStar(j)));actions.append(incoming)}
 }
 else if(DEMO||s.discoverable){
 if(!DEMO&&!state.discoverable){actions.append(button('Make my private star visible',()=>selectStar(ME),true));}
 else{actions.append(button(state.waved.includes(i)?'✓ Wave sent':state.incoming.includes(i)?'👋 Wave back':'👋 Send a wave',async()=>{if(STATIC){if(!addUnique('waved',i))return;showProfile(i)}else if(!await sendAction('wave',i))return;notify(state.connected.includes(i)?'A constellation has formed between your stars.':'Your wave has been sent.')},true,state.waved.includes(i)),button(state.light.includes(i)?'✓ Light sent':'✧ Send some light',async()=>{if(STATIC){if(!addUnique('light',i))return;showProfile(i)}else if(!await sendAction('light',i))return;notify('You left a little light in their sky.')},false,state.light.includes(i)));
 if(DEMO&&state.waved.includes(i))actions.append(button(state.connected.includes(i)?'✓ Connection formed':'Simulate a wave back',async()=>{if(STATIC){if(addUnique('connected',i)){showProfile(i)}else return}else if(!await sendAction('demo_wave_back',i))return;notify('A constellation has formed between your stars.')},false,state.connected.includes(i)));
 if(state.connected.includes(i))renderConverse(actions,i);
 }}
}
function discover(){if(!guard()||stars.length<2)return;let others=stars.filter(s=>s.i!==ME),visible=others.filter(s=>s.discoverable),pool=visible.length?visible:others,unseen=pool.filter(s=>!state.discovered.includes(s.i));if(unseen.length)pool=unseen;selectStar(pool[Math.floor(Math.random()*pool.length)].i)}
function closeProfile(){ $('profile').classList.add('hidden');selected=-1;focusUntil=0 }
$('findBtn').onclick=()=>selectStar(ME);$('countdownFind').onclick=lockNote;$('discoverBtn').onclick=discover;$('nextStar').onclick=discover;$('closeProfile').onclick=closeProfile;
$('gatherBtn').onclick=()=>{if(!guard())return;closeProfile();gatherUntil=performance.now()+6500;notify(fmt(N)+' lights. One shared tomorrow.')};
function setZoom(z){if(!guard())return;zoom=Math.max(.65,Math.min(2.1,z));$('resetZoom').textContent=zoom.toFixed(1).replace('.0','')+'×';$('zoomOut').disabled=zoom<=.65;$('zoomIn').disabled=zoom>=2.1}
$('zoomOut').onclick=()=>setZoom(zoom-.2);$('zoomIn').onclick=()=>setZoom(zoom+.2);$('resetZoom').onclick=()=>setZoom(1);
function motionButton(){$('motionBtn').textContent=paused?'▷':'Ⅱ';$('motionBtn').title=paused?'Resume animation':'Pause animation';$('motionBtn').setAttribute('aria-label',$('motionBtn').title)}
$('motionBtn').onclick=()=>{paused=!paused;motionButton();notify(paused?'Galaxy rotation paused.':'Galaxy rotation resumed.')};motionButton();
function displaySearch(){let q=$('searchInput').value.trim().toLowerCase(),results=$('searchResults');results.replaceChildren();let matches=stars.filter(s=>!q||s.name.toLowerCase().includes(q)||s.handle.toLowerCase().includes(q)||String(s.number).padStart(4,'0').includes(q)).slice(0,35);if(!matches.length){let p=document.createElement('p');p.textContent='No stars match your search.';results.append(p)}
 for(let s of matches){let row=document.createElement('button');row.className='result';let a=document.createElement('span');a.className='mini-avatar';a.style.background=colors[s.i%colors.length];a.textContent=s.i===ME?'✦':s.name.split(' ').map(x=>x[0]).join('');let label=document.createElement('span'),name=document.createElement('b'),info=document.createElement('small');name.textContent=s.name;info.textContent=(s.handle?s.handle+' · ':'')+'Star '+String(s.number).padStart(4,'0');label.append(name,info);row.append(a,label);row.onclick=()=>{$('searchDialog').close();selectStar(s.i)};results.append(row)}
}
$('searchBtn').onclick=()=>{if(!guard())return;$('searchDialog').showModal();$('searchInput').value='';displaySearch();$('searchInput').focus()};$('searchInput').oninput=displaySearch;
function startReveal(){if(sequence)return;if(locked()){lockNote();return}closeProfile();gatherUntil=0;pointer.on=false;sequence={start:performance.now(),lastText:''};stage.classList.add('playing');$('cinematic').classList.remove('hidden');for(let id of ['intro','clock','orbitControls','starHint','skyTop'])$(id).classList.add('hidden');for(let id of ['discoverBtn','gatherBtn','searchBtn'])$(id).disabled=true}
function updateNarration(t){const text=t<4?'Some of us arrived years ago.':t<8?'Some of us only just found our way here.':t<12?'Some shine loudly. Others shine quietly.':t<20?'But every light belongs to this sky.':'Happy New Year, Black Python Devs.';if(sequence&&sequence.lastText!==text){$('narration').textContent=text;sequence.lastText=text}}
function finishReveal(){sequence=null;stage.classList.remove('playing');$('cinematic').classList.add('hidden');for(let id of ['intro','clock','orbitControls','starHint','skyTop'])$(id).classList.remove('hidden');for(let id of ['discoverBtn','gatherBtn','searchBtn'])$(id).disabled=false;notify('Happy New Year, Black Python Devs. ✧')}
$('revealBtn').onclick=startReveal;$('skipBtn').onclick=finishReveal;$('previewReveal').onclick=async()=>{$('deskDialog').close();state.phase='living';refreshCountdown();if(SERVER&&!loggedIn)await loadSky();startReveal()};
function snapshot(){const img=document.createElement('canvas');img.width=1600;img.height=900;let g=img.getContext('2d');g.fillStyle='#060914';g.fillRect(0,0,1600,900);
 // A consistent panorama for daily Discord snapshots, independent of screen shape and interactions.
 const x=800,y=405,r=390,gr=g.createRadialGradient(x,y,0,x,y,650);gr.addColorStop(0,'#27324e');gr.addColorStop(.24,'#162039');gr.addColorStop(1,'#060914');g.fillStyle=gr;g.fillRect(0,0,1600,900);
 for(let t of bgStars){g.fillStyle='rgba(190,207,239,'+t.alpha+')';g.beginPath();g.arc(t.u*1600,t.v*900,t.r,0,TAU);g.fill()}
 let coords=[];for(let s of stars){let a=s.a+clock*.000062/(.48+s.r),xx=x+Math.cos(a)*s.r*r,yy=y+Math.sin(a)*s.r*r*.61+s.z*r;coords[s.i]=[xx,yy];let lit=(s.i===ME&&state.awakened)||state.connected.includes(s.i)||state.light.includes(s.i);g.fillStyle=(s.warm||lit)?'#ebc889':'#b1c6e9';g.globalAlpha=lit?.95:.76;if(s.bright||lit){let size=8*s.size;g.drawImage(s.warm||lit?warmGlow:coolGlow,xx-size,yy-size,size*2,size*2)}g.beginPath();g.arc(xx,yy,s.size*1.2,0,TAU);g.fill()}g.globalAlpha=1;
 for(let id of state.connected){let a=coords[ME],b=coords[id];if(b){g.strokeStyle='#ecd39780';g.beginPath();g.moveTo(...a);g.lineTo(...b);g.stroke()}}
 g.strokeStyle='#b89c6844';g.strokeRect(35,35,1530,830);g.textAlign='center';g.fillStyle='#e6c58d';g.font='17px system-ui';g.fillText('B L A C K   P Y T H O N   D E V S',800,79);g.font='54px Georgia';g.fillStyle='#f0dfc0';g.fillText('A E T H E R',800,143);g.font='italic 22px Georgia';g.fillText('The Sky We Share',800,180);g.font='32px Georgia';g.fillStyle='#ecd5a9';g.fillText(phase()!=='gathering'?'Happy New Year, Black Python Devs.':'Every light belongs to this sky.',800,694);g.font='19px system-ui';g.fillStyle='#c2c6d3';g.fillText(announcementCounts().filter(x=>['Stars in our universe','Stars awakened','Unexpected encounters','New connections'].includes(x[0])).map(([k,v])=>fmt(v)+' '+k.toLowerCase()).join('  ·  '),800,751);g.font='13px system-ui';g.fillStyle='#9da6b8';g.fillText(DEMO?'2027  /  SIMULATED CAMPAIGN PREVIEW':'2027  /  BLACK PYTHON DEVS',800,812);return img}
function downloadSnapshot(){const a=document.createElement('a');a.download='kotobuki-sky-'+new Date().toISOString().slice(0,10)+'.png';a.href=snapshot().toDataURL('image/png');a.click();notify('Your sky snapshot is ready.')}
$('snapshotBtn').onclick=downloadSnapshot;$('deskSnapshot').onclick=downloadSnapshot;
function announcementText(){return phase()!=='gathering'?'Some of us arrived years ago.\nSome of us only just found our way here.\nSome shine loudly. Others shine quietly.\nBut every light belongs to this sky.\n\nHappy New Year, Black Python Devs.':'Somewhere among these stars is a light that belongs to you.\n\nYou don’t have to be the loudest voice in the room. You are already part of our universe.'}
function announcementCounts(){if(globalStats){let a=globalStats;return [['Stars in our universe',a.stars],['Stars awakened',a.awakened],['Unexpected encounters',a.encounters],['Light exchanged',a.waves+a.lights],['New connections',a.connections]]}return [['Stars in our universe',N],['Stars awakened',state.awakened?1:0],['Unexpected encounters',state.discovered.length],['Light exchanged',state.waved.length+state.light.length],['New connections',state.connected.length]]}
function updateDesk(){$('announcementTitle').textContent=phase()!=='gathering'?'Happy New Year, Black Python Devs.':'The Sky We Share';$('announcementCopy').textContent=announcementText();$('announcementImage').src=snapshot().toDataURL('image/png');let stats=$('announcementStats');stats.replaceChildren();for(let [n,v] of announcementCounts()){let div=document.createElement('div'),b=document.createElement('b');b.textContent=fmt(v);div.append(b,document.createTextNode(n));stats.append(div)}}
$('deskBtn').onclick=()=>{ $('phaseSelect').value=state.phase;$('timezoneSelect').value=state.tz;updateDesk();$('deskDialog').showModal() };
$('phaseSelect').onchange=e=>{state.phase=e.target.value;refreshCountdown();$('deskDialog').close();if(SERVER&&!locked())loadSky()};$('timezoneSelect').onchange=e=>{state.tz=e.target.value;nextTarget=zoneTarget(state.tz);save();refreshCountdown();updateDesk()};
$('copyAnnouncement').onclick=async()=>{const text='KOTOBUKI — THE SKY WE SHARE\n\n'+announcementText()+'\n\n'+announcementCounts().map(([n,v])=>fmt(v)+' '+n.toLowerCase()).join('\n')+'\n\n[Interactive Kotobuki campaign link]\n\nPrototype statistics — replace with live campaign data.';try{await navigator.clipboard.writeText(text);$('copyAnnouncement').textContent='✓ Announcement copied';setTimeout(()=>$('copyAnnouncement').textContent='Copy announcement text',2000)}catch{notify('Clipboard unavailable. Select and copy the announcement text.')}};
nextTarget=SERVER?SETTINGS.target||zoneTarget(state.tz):zoneTarget(state.tz);refreshCountdown();setInterval(refreshCountdown,1000);updateStats();requestAnimationFrame(renderFrame);
$('closeGate').onclick=()=>$('loginGate').classList.add('hidden');
if(SERVER){
 let official=new Image();official.onload=()=>{brandImage=official;shapeBrand=makeShape('BPD')};official.src='/logo.png';
 if(DEMO)$('footerMode').textContent='Local demo · Simulated members · SQLite history';else{
 $('deskBtn').classList.add('hidden');$('searchHint').textContent='Search discoverable member names or star numbers. Private stars remain anonymous.';
 $('footerMode').textContent='Verified BPD members · Shared universe';
 const error=new URLSearchParams(location.search).get('auth_error');
 const messages={not_member:'This experience is for verified Black Python Devs members. Join the community, then sign in again.',cancelled:'Discord sign-in was cancelled. Try again when ready.',expired:'Your sign-in expired. Please try again.',discord:'Discord could not verify the sign-in. Please try again.'};
 if(error){$('gateMessage').textContent=messages[error]||'Sign-in could not be completed.';history.replaceState(null,'','/');if(!locked()&&!embeddedActivity())$('loginGate').classList.remove('hidden')}
 }
 async function refreshPublic(){try{const r=await fetch('/api/config',{cache:'no-store'});if(!r.ok)return;const d=await r.json();globalStats=d.stats;if(d.server_now)clockOffset=d.server_now-Date.now();if(!loggedIn)resetAnonymous(globalStats.stars);updateStats();refreshCountdown()}catch{}}
 refreshPublic();if(!locked())loadSky();
 setInterval(()=>{refreshPublic();if(!locked()&&!busy&&!sequence)loadSky()},20000);
 $('logoutBtn').onclick=async()=>{try{const r=await fetch('/api/logout',{method:'POST',headers:{'X-Kotobuki-Request':'1',...previewHeaders()}});if(r.ok){window.KotobukiActivity?.clear();location.reload()}else notify('Could not sign out. Please try again.')}catch{notify('Could not sign out. Please try again.')}};
}

if(SERVER && window.KotobukiActivity){
 document.body?.classList.add('embedded-activity');
 $('footerMode').textContent=SETTINGS.test_open?'Private Discord test · early unlock enabled':'Verified community members · Discord Activity';
 let signing=false;
 $('loginLink').href='#';
 $('loginLink').onclick=async e=>{
   e.preventDefault();
   if(locked()){lockNote();return}
   if(signing)return;
   signing=true;$('loginLink').textContent='Connecting…';
   try{await window.KotobukiActivity.signIn();await loadSky()}
   catch(error){$('gateMessage').textContent=error.message||'Sign-in failed. Try again.';notify('Discord sign-in could not finish.')}
   finally{signing=false;$('loginLink').textContent='✦ Continue with Discord'}
 };
}
