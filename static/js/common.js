
const $=i=>document.getElementById(i),TF=Object.fromEntries([1,2,3,4,5,10,15,30,45,60,120,180,240,360,480,720,1440,10080,43200].map(m=>[m,m*60])),TFN={1:'1m',2:'2m',3:'3m',4:'4m',5:'5m',10:'10m',15:'15m',30:'30m',45:'45m',60:'1H',120:'2H',180:'3H',240:'4H',360:'6H',480:'8H',720:'12H',1440:'1D',10080:'1W',43200:'1M'},IST=19800;
const p2=n=>String(n).padStart(2,'0'),MN=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const SES=(id,name,a,b,tz,col)=>({id,name,on:true,tz,a,b,bg:{on:true,col,op:.09},high:{on:false,col,ext:true},low:{on:false,col,ext:true},mid:{on:false,col:'#cfd6e0',ext:false},label:{on:true,col},range:{on:false},prices:{on:false},extMode:'day',lw:1});
const DEF=()=>({tz:'Asia/Kolkata',chart:{gridV:true,gridH:true,crosshair:true,ohlc:true,watermark:true,priceScale:true,timeScale:true},sessions:[SES('asia','Asia','05:30','12:30','Asia/Kolkata','#ffb74d'),SES('london','London','08:00','17:00','Europe/London','#4c8dff'),SES('newyork','New York','08:00','17:00','America/New_York','#e05cff')],drawings:{trend:true,hline:true,vline:true,ray:true,rect:true,measure:true,fib:true,text:true,arrow:true,brush:true,long:true,short:true},trading:{balance:10000,pip:0,contract:100000},replay:{speed:'1'},view:{log:false},indicators:{volume:{on:true},sma:{on:false,period:20,col:'#f59e0b'},ema:{on:false,period:50,col:'#8b5cf6'},bb:{on:false,period:20,mult:2,col:'#0ea5e9'}},trades:{entry:true,sl:true,tp:true,exit:true,labels:true,open:true,closed:true}});
function mergeS(d,s){for(const k in s){if(k==='sessions'&&Array.isArray(s[k]))d.sessions=s[k].map(x=>mergeS(d.sessions.find(y=>y.id===x.id)||SES(x.id,x.name||'Custom',x.a||'10:00',x.b||'12:00',x.tz||'UTC','#26c6da'),x));else if(d[k]&&typeof d[k]==='object'&&s[k]&&typeof s[k]==='object')mergeS(d[k],s[k]);else if(typeof d[k]===typeof s[k]||!(k in d))d[k]=s[k]}return d}
let S=(()=>{try{return mergeS(DEF(),JSON.parse(localStorage.getItem('btp.settings.v1')||'{}'))}catch(e){return DEF()}})();
const saveS=()=>{try{localStorage.setItem('btp.settings.v1',JSON.stringify(S))}catch(e){}};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fm={},oc={};
function off(z,t){if(z==='UTC')return 0;t=Math.floor(t);const k=z+'|'+(t/3600|0);if(k in oc)return oc[k];const f=fm[z]||(fm[z]=new Intl.DateTimeFormat('en-US',{timeZone:z,hourCycle:'h23',year:'numeric',month:'numeric',day:'numeric',hour:'numeric',minute:'numeric',second:'numeric'})),p={};f.formatToParts(t*1000).forEach(x=>p[x.type]=+x.value);return oc[k]=Date.UTC(p.year,p.month-1,p.day,p.hour,p.minute,p.second)/1000-t}
function fmtT(t){const d=new Date((t+off(S.tz,t))*1000);return d.getUTCFullYear()+'-'+p2(d.getUTCMonth()+1)+'-'+p2(d.getUTCDate())+' '+p2(d.getUTCHours())+':'+p2(d.getUTCMinutes())}
function tkf(t,ty){const d=new Date((t+off(S.tz,t))*1000);return ty<1?d.getUTCFullYear():ty<2?MN[d.getUTCMonth()]:ty<3?d.getUTCDate():p2(d.getUTCHours())+':'+p2(d.getUTCMinutes())}
const hm=s=>{const[h,m]=s.split(':');return +h*60+ +m};
function stats(src=trades){const T=src.filter(t=>t.st==='closed').sort((a,b)=>a.t1-b.t1),W=T.filter(t=>t.pnl>0),L=T.filter(t=>t.pnl<0),S=a=>a.reduce((s,t)=>s+t.pnl,0),gw=S(W),gl=-S(L);let eq=0,pk=0,dd=0;const E=[0];T.forEach(t=>{eq+=t.pnl;pk=Math.max(pk,eq);dd=Math.max(dd,pk-eq);E.push(eq)});return{T,W,L,gw,gl,eq,dd,E}}
const fmtD=t=>fmtT(t).slice(0,10),fmtSz=n=>n>1e6?(n/1e6).toFixed(1)+' MB':Math.max(1,Math.round(n/1e3))+' KB',tfName=s=>({60:'M1',300:'M5',900:'M15',1800:'M30',3600:'H1',14400:'H4',86400:'D1'}[s]||Math.round(s/60)+'m'),fx=v=>v==null?'':+(+v).toFixed(5);
let DSL=[],ALL=[];
async function refreshDS(){try{DSL=await (await fetch('/api/datasets')).json()}catch(e){DSL=[]}}
async function loadAll(){if(typeof flush==='function')await flush();try{ALL=await (await fetch('/api/trades')).json()}catch(e){ALL=[]}}
const uniq=f=>[...new Set(ALL.map(t=>t[f]).filter(Boolean))];
// ---- shared UI: page transitions, nav indicator, import dialog, small animations ----
async function nav(href){const p=document.querySelector('main.page');if(p)p.classList.add('leave');try{if(typeof flush==='function')await flush()}catch(e){}setTimeout(()=>{location.href=href},150)}
document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[data-nav]');if(!a||e.metaKey||e.ctrlKey||e.shiftKey||e.button)return;e.preventDefault();if(a.href!==location.href)nav(a.href)});
addEventListener('pageshow',()=>{const p=document.querySelector('main.page');if(p)p.classList.remove('leave')});
function initNav(){const sd=$('side');if(sd&&localStorage.getItem('btp.side')==='1')sd.classList.add('collapsed');const cb=$('collapse');if(cb)cb.onclick=()=>{const c=sd.classList.toggle('collapsed');try{localStorage.setItem('btp.side',c?'1':'0')}catch(e){}requestAnimationFrame(()=>{moveInd(true)});setTimeout(()=>dispatchEvent(new Event('resize')),320)};
requestAnimationFrame(()=>requestAnimationFrame(()=>{document.body&&document.body.classList.remove('preload')}));
const n=$('nav');if(!n)return;const a=n.querySelector('a.on'),ind=n.querySelector('.ind');if(!a||!ind)return;let prev=null;try{prev=JSON.parse(sessionStorage.getItem('btp.nav'))}catch(e){}
if(prev){ind.style.transition='none';ind.style.transform='translateY('+prev.y+'px)';ind.offsetWidth;ind.style.transition=''}
function moveInd(save){if(typeof getComputedStyle==='function')ind.style.background='color-mix(in srgb,'+(getComputedStyle(a).getPropertyValue('--c').trim()||'#2563eb')+' 14%,#fff)';ind.style.height=a.offsetHeight+'px';ind.style.transform='translateY('+a.offsetTop+'px)';if(save)try{sessionStorage.setItem('btp.nav',JSON.stringify({y:a.offsetTop}))}catch(e){}}
requestAnimationFrame(()=>moveInd(true))}
function stagger(root){if(!root)return;root.querySelectorAll('tr,.cells>div').forEach((r,i)=>{if(i<40){r.style.animationDelay=i*18+'ms';r.classList.add('rise')}})}
function countUp(el){const m=el.textContent.match(/^(-?)([\d,]*\.?\d+)(.*)$/);if(!m||matchMedia('(prefers-reduced-motion:reduce)').matches)return;const to=parseFloat(m[2].replace(/,/g,'')),dec=(m[2].split('.')[1]||'').length,t0=performance.now(),tick=t=>{const k=Math.min(1,(t-t0)/600);el.textContent=m[1]+(to*(1-Math.pow(1-k,3))).toFixed(dec)+m[3];if(k<1)requestAnimationFrame(tick)};requestAnimationFrame(tick)}
function initImport(){const d=$('dimp');if(!d)return;[$('imp'),$('imp2')].forEach(b=>b&&(b.onclick=()=>d.showModal()));document.addEventListener('click',e=>{if(e.target.closest&&e.target.closest('[data-imp]'))d.showModal()});$('cancel').onclick=()=>d.close();
$('up').onclick=async()=>{const f=$('fi').files[0],m=$('msg');if(!f){m.textContent='Choose a CSV file first';return}const fd=new FormData();fd.append('file',f);fd.append('sym',$('sym').value);fd.append('offset',$('off').value);fd.append('dayfirst',$('df').checked?'1':'0');m.textContent='Importing… large files can take a few seconds';
let r,j;try{r=await fetch('/api/csv',{method:'POST',body:fd});j=await r.json()}catch(e){m.textContent='Import failed — is the server still running?';return}if(!r.ok){m.textContent='Error: '+j.error;return}
localStorage.setItem('btp.last',j.id);try{sessionStorage.setItem('btp.info',JSON.stringify(j.info))}catch(e){}m.textContent='';d.close();nav('/workspace')}}
initNav();initImport();
