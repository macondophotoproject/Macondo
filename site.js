// Phone menu: opens over the page, which fades behind it
(function(){
  const head=document.querySelector('.site-head'),b=head.querySelector('.menu'),root=document.documentElement;
  const set=on=>{root.classList.toggle('menu-open',on);b.setAttribute('aria-expanded',on);b.setAttribute('aria-label',on?'Close menu':'Menu')};
  b.addEventListener('click',()=>set(!root.classList.contains('menu-open')));
  addEventListener('keydown',e=>{if(e.key==='Escape'&&root.classList.contains('menu-open')){set(false);b.focus()}});
  document.addEventListener('click',e=>{if(root.classList.contains('menu-open')&&!head.contains(e.target)){e.preventDefault();e.stopPropagation();set(false)}},true);
  addEventListener('pageshow',()=>set(false));
})();

// A series: one photograph at a time (#3) or all together (#all). On phones the thumbnails sit under the photograph.
(function(){
  const box=document.querySelector('.series');if(!box)return;
  const q=s=>box.querySelector(s),shots=[...box.querySelectorAll('.shot')],phone=matchMedia('(max-width:760px)');
  const img=q('.stage img'),cap=q('.caption'),count=q('.count'),toggle=q('.toggle'),from=q('.from'),all=q('.all'),st=q('.stage');
  const total=count.textContent,start=box.dataset.start,home=box.classList.contains('home');
  let k=0,turn=0;
  const mod=n=>(n+shots.length)%shots.length,two=n=>String(n).padStart(2,'0');
  const single=()=>!box.classList.contains('grid');
  const load=n=>{const p=new Image();p.src=shots[mod(n)].dataset.full;return p};
  const align=()=>{cap.style.width=img.offsetWidth+'px'};
  addEventListener('resize',align);img.addEventListener('load',align);

  function show(n,now){
    k=mod(n);const s=shots[k],mine=++turn;
    box.classList.remove('grid');
    count.textContent=home?two(k+1)+'/'+two(shots.length):(k+1)+' / '+shots.length;
    if(toggle)toggle.setAttribute('aria-label','Show all photographs');
    const put=()=>{if(mine!==turn)return;
      img.width=s.dataset.w;img.height=s.dataset.h;img.src=s.dataset.full;img.alt=s.querySelector('img').alt;
      if(from){from.textContent=s.dataset.caption;from.href=s.dataset.link}else cap.textContent=s.dataset.caption||'';
      img.classList.remove('out');align()};
    if(now)put();
    else{img.classList.add('out');const p=load(k),wait=new Promise(r=>setTimeout(r,280));
      Promise.all([p.decode().catch(()=>{}),wait]).then(put)}
    load(k+1);load(k-1);
  }
  function grid(){turn++;box.classList.add('grid');count.textContent=total;toggle.setAttribute('aria-label','Show one photograph at a time')}
  function route(){
    const h=location.hash.slice(1);
    if(/^\d+$/.test(h)&&+h>=1&&+h<=shots.length){show(+h-1,!single());scrollTo(0,0)}
    else if(!home&&(h||start==='grid')){grid();const m=h&&document.getElementById(h);if(m)m.scrollIntoView()}
    else show(0,true);
  }
  // Paging replaces the address, so the Back button leaves the series in one step
  const go=n=>{if(shots.length<2)return;show(n);history.replaceState(null,'','#'+(k+1))};
  const toGrid=()=>{grid();history.pushState(null,'','#all');shots[k].scrollIntoView({block:'center'})};
  q('.prev').addEventListener('click',()=>go(k-1));
  q('.next').addEventListener('click',()=>go(k+1));
  if(shots.length<2)st.querySelectorAll('button').forEach(b=>b.hidden=true);
  if(toggle){
    toggle.hidden=shots.length<2;
    toggle.addEventListener('click',()=>{
      if(!single())location.hash=k+1;
      else if(phone.matches)q('.bar').scrollIntoView({behavior:'smooth'});
      else toGrid()});
  }
  addEventListener('hashchange',route);
  addEventListener('keydown',e=>{if(!single()||e.metaKey||e.ctrlKey||e.altKey)return;
    if(e.key==='ArrowLeft')go(k-1);else if(e.key==='ArrowRight')go(k+1);else if(e.key==='Escape'&&toggle&&shots.length>1&&!phone.matches)toGrid()});
  let x0=null,y0=0;
  st.addEventListener('touchstart',e=>{x0=e.touches.length===1?e.touches[0].clientX:null;y0=e.touches[0].clientY},{passive:true});
  st.addEventListener('touchend',e=>{if(x0===null)return;const t=e.changedTouches[0],dx=t.clientX-x0,dy=t.clientY-y0;x0=null;
    if(Math.abs(dx)>40&&Math.abs(dx)>Math.abs(dy)){e.preventDefault();go(k+(dx<0?1:-1))}});
  route();
})();

(function(){
  const f=document.getElementById('contact-form');if(!f)return;
  const st=document.getElementById('contact-status'),b=f.querySelector('button');
  f.addEventListener('submit',async e=>{
    e.preventDefault();b.disabled=true;st.textContent='Sending…';
    try{
      const r=await fetch(f.action,{method:'POST',headers:{'Accept':'application/json'},body:new FormData(f)});
      const d=await r.json();
      if(r.ok&&d.success){f.reset();st.textContent='Thank you — your message has been sent.'}
      else{st.textContent='Sorry, the message could not be sent. Please try again later.'}
    }catch(_){st.textContent='Sorry, the message could not be sent. Please try again later.'}
    b.disabled=false;
  });
})();
