/* সময়রেখা — পাতার ছোট কাজগুলো */
(()=>{
const SR=(document.querySelector('meta[name=sr-root]')||{}).content||'/';
const L=u=>u&&u[0]==='/'?SR+u.slice(1)+(SR!=='/'&&u.endsWith('/')?'index.html':''):u;
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const BN=s=>String(s).replace(/\d/g,d=>'০১২৩৪৫৬৭৮৯'[d]);
const MON='জানুয়ারি ফেব্রুয়ারি মার্চ এপ্রিল মে জুন জুলাই আগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর'.split(' ');
const DAY='রবিবার সোমবার মঙ্গলবার বুধবার বৃহস্পতিবার শুক্রবার শনিবার'.split(' ');
const BMON='বৈশাখ জ্যৈষ্ঠ আষাঢ় শ্রাবণ ভাদ্র আশ্বিন কার্তিক অগ্রহায়ণ পৌষ মাঘ ফাল্গুন চৈত্র'.split(' ');
// ঢাকার সময় (দর্শক যেখানেই থাকুন)
const dhaka=(d=new Date())=>{const t=new Date(d.getTime()+(6*60+d.getTimezoneOffset())*60000);return t};
const period=h=>h<4||h>=20?'রাত':h<6?'ভোর':h<12?'সকাল':h<15?'দুপুর':h<18?'বিকেল':'সন্ধ্যা';
const hm=t=>`${period(t.getHours())} ${BN(t.getHours()%12||12)}:${BN(String(t.getMinutes()).padStart(2,'0'))}`;
function bangabda(t){const y=(t.getMonth()>3||(t.getMonth()==3&&t.getDate()>=14))?t.getFullYear():t.getFullYear()-1;
 let n=Math.round((Date.UTC(t.getFullYear(),t.getMonth(),t.getDate())-Date.UTC(y,3,14))/864e5);const ly=y+1;const leap=ly%4==0&&(ly%100!=0||ly%400==0);
 const L=[31,31,31,31,31,31,30,30,30,30,leap?30:29,30];for(let i=0;i<12;i++){if(n<L[i])return `${BN(n+1)} ${BMON[i]} ${BN(y-593)}`;n-=L[i]}}
function header(){const t=dhaka();const el=$('[data-today]');if(el)el.textContent=`${DAY[t.getDay()]}, ${BN(t.getDate())} ${MON[t.getMonth()]} ${BN(t.getFullYear())} · ${bangabda(t)}`;
 const c=$('[data-clock]');if(c)c.textContent=hm(t)}
header();setInterval(header,15000);
// "১২ মিনিট আগে"
function rel(){const now=Date.now();$$('[data-rel]').forEach(el=>{const d=new Date(el.getAttribute('datetime'));const m=Math.floor((now-d)/60000);let s;
 if(m<1)s='এইমাত্র';else if(m<60)s=`${BN(m)} মিনিট আগে`;else if(m<24*60)s=`${BN(Math.floor(m/60))} ঘণ্টা আগে`;
 else{const t=dhaka(d);s=el.hasAttribute('data-short')?`${BN(t.getDate())} ${MON[t.getMonth()]}`:`${BN(t.getDate())} ${MON[t.getMonth()]} ${BN(t.getFullYear())}, ${hm(t)}`}
 if(m<24*60)el.title=el.textContent;el.textContent=s})}
rel();setInterval(rel,60000);
// আটকে থাকা হেডার
const hd=$('[data-hdr]');if(hd){const f=()=>hd.classList.toggle('stuck',scrollY>40);addEventListener('scroll',f,{passive:true});f()}
// মেনু
const bg=$('[data-burger]');if(bg)bg.onclick=()=>{const n=$('.nav');n.classList.toggle('open');bg.setAttribute('aria-expanded',n.classList.contains('open'))};
const mb=$('[data-more]');if(mb){mb.onclick=e=>{e.stopPropagation();const p=mb.parentElement;p.classList.toggle('open');mb.setAttribute('aria-expanded',p.classList.contains('open'))};
 document.addEventListener('click',()=>mb.parentElement.classList.remove('open'))}
// ট্যাব
$$('[data-tabs]').forEach(b=>$$('[data-tab]',b).forEach(t=>t.onclick=()=>{$$('[data-tab]',b).forEach(x=>x.setAttribute('aria-selected',x===t));$$('[data-pane]',b).forEach(p=>p.hidden=p.dataset.pane!==t.dataset.tab)}));
// ব্রেকিং টিকার (প্রতি মিনিটে নতুন করে দেখে)
async function ticker(){try{const r=await fetch(L('/data/breaking.json')+'?t='+Math.floor(Date.now()/60000));const j=await r.json();const box=$('[data-ticker]');if(!box)return;
 j.items=(j.items||[]).filter(i=>!i.until||new Date(i.until)>new Date());   // সময় শেষ হলে নিজে সরে
 if(!j.items.length){box.hidden=true;return}
 const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
 const html=j.items.map(i=>i.url?`<a href="${esc(L(i.url))}">${esc(i.text)}</a>`:`<span>${esc(i.text)}</span>`).join('');
 const tk=$('.tkin',box);if(tk.dataset.h!==html){tk.innerHTML=html;tk.dataset.h=html;tk.style.setProperty('--dur',Math.max(25,j.items.reduce((a,i)=>a+i.text.length,0)/5)+'s')}box.hidden=false}catch(e){}}
ticker();setInterval(ticker,60000);
// শেয়ার
$$('[data-share]').forEach(s=>{const url=s.dataset.url,title=s.dataset.title;
 const cp=$('[data-copy]',s);cp&&(cp.onclick=async()=>{try{await navigator.clipboard.writeText(url)}catch(e){const i=document.createElement('input');i.value=url;document.body.append(i);i.select();document.execCommand('copy');i.remove()}
  cp.textContent='কপি হয়েছে ✓';cp.classList.add('ok');setTimeout(()=>{cp.textContent='লিংক কপি';cp.classList.remove('ok')},2200)});
 const nt=$('[data-native]',s);if(nt&&navigator.share){nt.hidden=false;nt.onclick=()=>navigator.share({title,url}).catch(()=>{})}
 const ms=$('[data-messenger]',s);if(ms&&!/Android|iPhone|iPad/i.test(navigator.userAgent)){ms.href='https://www.facebook.com/sharer/sharer.php?u='+encodeURIComponent(url);ms.target='_blank'}
 const pr=$('[data-print]',s);pr&&(pr.onclick=()=>print())});
// লেখার আকার
const body=$('.body');if(body){let fs=+(localStorage.getItem('sr-fs')||19);const set=()=>{document.documentElement.style.setProperty('--fs',fs+'px');try{localStorage.setItem('sr-fs',fs)}catch(e){}};set();
 $$('[data-fs]').forEach(b=>b.onclick=()=>{fs=Math.min(26,Math.max(15,fs+(+b.dataset.fs)));set()})}
// খোঁজা
const sf=$('[data-search]');if(sf){const q=new URLSearchParams(location.search).get('q')||'';const inp=$('input',sf);inp.value=q;let idx=null;
 const norm=s=>s.toLowerCase().normalize('NFC');
 async function run(){const v=norm(inp.value.trim());const out=$('[data-results]'),cnt=$('[data-count]');if(!v){out.innerHTML='';cnt.textContent='';return}
  idx=idx||await (await fetch(L('/search.json'))).json();const words=v.split(/\s+/);
  const hits=idx.map(a=>{const h=norm(a.t+' '+a.s+' '+a.c+' '+a.g.join(' '));let sc=0;for(const w of words){if(!h.includes(w))return null;sc+=norm(a.t).includes(w)?3:1}return [sc,a]}).filter(Boolean).sort((x,y)=>y[0]-x[0]||y[1].d.localeCompare(x[1].d)).slice(0,60);
  const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const mk=s=>{let r=esc(s);for(const w of words)if(w.length>1)r=r.split(esc(w)).join(`<mark>${esc(w)}</mark>`);return r};
  cnt.textContent=hits.length?`${BN(hits.length)}টি খবর পাওয়া গেছে`:'কিছু পাওয়া যায়নি। অন্য শব্দে চেষ্টা করুন।';
  out.innerHTML=hits.map(([,a])=>`<article class="c c-row"><a class="pic" href="${L(a.u)}"><img src="${L(a.i)}" alt="" loading="lazy"></a><div class="tx"><span class="kicker">${esc(a.c)}</span><h3><a href="${L(a.u)}">${mk(a.t)}</a></h3><p class="sum">${mk(a.s)}</p><time datetime="${a.d}" data-rel></time></div></article>`).join('');rel()}
 sf.onsubmit=e=>{e.preventDefault();history.replaceState(null,'','?q='+encodeURIComponent(inp.value));run()};run()}
// নামাজের সময় (করাচি পদ্ধতি ১৮°/১৮°, হানাফি আসর) — ইসলামিক ফাউন্ডেশনের সময়ের কাছাকাছি, আনুমানিক
const CITY={'ঢাকা':[23.8103,90.4125],'চট্টগ্রাম':[22.3569,91.7832],'রাজশাহী':[24.3745,88.6042],'খুলনা':[22.8456,89.5403],'সিলেট':[24.8949,91.8687],'বরিশাল':[22.701,90.3535],'রংপুর':[25.7439,89.2752],'ময়মনসিংহ':[24.7471,90.4203],'কুমিল্লা':[23.4607,91.1809]};
function prayer(lat,lng){const t=dhaka(),D=Date.UTC(t.getFullYear(),t.getMonth(),t.getDate())/864e5+2440587.5-2451545;
 const r=Math.PI/180,g=(357.529+.98560028*D)*r,q=280.459+.98564736*D,L=(q+1.915*Math.sin(g)+.02*Math.sin(2*g))*r,e=(23.439-3.6e-7*D)*r;
 const RA=Math.atan2(Math.cos(e)*Math.sin(L),Math.cos(L))/r/15,dec=Math.asin(Math.sin(e)*Math.sin(L)),fix=h=>((h%24)+24)%24;
 const eqt=q/15-fix(RA),noon=12+6-lng/15-(eqt-24*Math.round(eqt/24)),la=lat*r;
 const T=a=>Math.acos((-Math.sin(a*r)-Math.sin(dec)*Math.sin(la))/(Math.cos(dec)*Math.cos(la)))/r/15;
 const asrA=-Math.atan(1/(2+Math.tan(Math.abs(la-dec))))/r;
 return [['ফজর',noon-T(18)],['সূর্যোদয়',noon-T(.833)],['যোহর',noon+2/60],['আসর',noon+T(asrA)],['মাগরিব',noon+T(.833)+3/60],['এশা',noon+T(18)]]}
const pb=$('[data-prayer]');if(pb){const sel=$('[data-city]',pb);let c='ঢাকা';try{c=localStorage.getItem('sr-city')||c}catch(e){}
 sel.innerHTML=Object.keys(CITY).map(k=>`<option${k==c?' selected':''}>${k}</option>`).join('');
 const draw=()=>{const now=dhaka(),h=now.getHours()+now.getMinutes()/60;const rows=prayer(...CITY[sel.value]);let nx=rows.findIndex(([,v])=>v>h);
  $('table',pb).innerHTML=rows.map(([n,v],i)=>{const H=Math.floor(v),M=Math.round((v-H)*60),d=new Date(2000,0,1,H,M);return `<tr${i===nx?' class="now"':''}><th>${n}</th><td>${hm(d)}</td></tr>`}).join('')};
 sel.onchange=()=>{try{localStorage.setItem('sr-city',sel.value)}catch(e){}draw()};draw()}
// মুদ্রার দাম
const fx=$('[data-fx]');if(fx){fetch('https://open.er-api.com/v6/latest/USD').then(r=>r.json()).then(j=>{if(j.result!=='success')return;const b=j.rates.BDT;
 const C=[['USD','মার্কিন ডলার'],['EUR','ইউরো'],['GBP','ব্রিটিশ পাউন্ড'],['SAR','সৌদি রিয়াল'],['AED','আমিরাতি দিরহাম'],['MYR','মালয়েশিয়ান রিংগিত'],['INR','ভারতীয় রুপি']];
 $('table',fx).innerHTML=C.map(([k,n])=>`<tr><th>${n}</th><td>৳ ${BN((b/j.rates[k]).toFixed(2))}</td></tr>`).join('');
 const d=dhaka(new Date(j.time_last_update_unix*1000));$('.fine',fx).textContent=`আন্তর্জাতিক বাজারের রেট (${BN(d.getDate())} ${MON[d.getMonth()]})। ব্যাংক ও খোলা বাজারে দাম আলাদা হতে পারে।`;fx.hidden=false}).catch(()=>{})}
})();

// বিজ্ঞাপন: কোম্পানির (টাকা দেওয়া) বিজ্ঞাপন থাকলে সেটাই; না থাকলে AH Marketing আর সময়রেখার নিজের পালা করে
(function () {
  var today = new Date().toISOString().slice(0, 10);
  var slots = document.querySelectorAll('[data-rotate]');
  for (var i = 0; i < slots.length; i++) {
    var s = slots[i], ah = s.querySelector('.ahm:not(.ad-house)'), house = s.querySelector('.ad-house');
    var paid = [].filter.call(s.querySelectorAll('.ad-paid'), function (a) { var u = a.getAttribute('data-until'); return !u || u >= today; });
    if (paid.length) { if (ah) ah.hidden = true; paid[Math.floor(Math.random() * paid.length)].hidden = false; continue; }
    if (i === 0 || Math.random() < 0.6) continue;
    if (ah && house) { ah.hidden = true; house.hidden = false; }
  }
})();

// ইউটিউব: ছবিতে চাপলে সেখানেই ভিডিও চলবে (পাতা ভারী হয় না)
document.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('.ytv button');if(!b)return;var f=b.parentNode,id=f.getAttribute('data-yt');
 var i=document.createElement('iframe');i.src='https://www.youtube-nocookie.com/embed/'+id+'?autoplay=1&rel=0';i.allow='autoplay; encrypted-media; picture-in-picture';i.allowFullscreen=true;i.title=f.querySelector('figcaption').textContent;b.replaceWith(i)});
