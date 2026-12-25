// A series: one photograph at a time (#3) or all together (#all)
(function(){
  const box=document.querySelector('.series');if(!box)return;
  const q=s=>box.querySelector(s),shots=[...box.querySelectorAll('.shot')];
  const all=q('.all'),one=q('.one'),img=q('.stage img'),cap=q('.caption'),count=q('.count'),toggle=q('.toggle');
  const total=count.textContent,start=box.dataset.start;
  let k=0,turn=0;
  const mod=n=>(n+shots.length)%shots.length;
  const load=n=>{const p=new Image();p.src=shots[mod(n)].dataset.full;return p};

  const align=()=>{cap.style.width=img.offsetWidth+'px'};
  addEventListener('resize',align);img.addEventListener('load',align);

  function show(n,now){
    k=mod(n);const s=shots[k],mine=++turn;
    all.hidden=true;one.hidden=false;box.classList.remove('grid');
    count.textContent=(k+1)+' / '+shots.length;
    toggle.setAttribute('aria-label','Show all photographs');
    const put=()=>{if(mine!==turn)return;
      img.width=s.dataset.w;img.height=s.dataset.h;img.src=s.dataset.full;img.alt=s.querySelector('img').alt;
      cap.textContent=s.dataset.caption||'';img.classList.remove('out');align()};
    if(now)put();
    else{img.classList.add('out');const p=load(k),wait=new Promise(r=>setTimeout(r,280));
      Promise.all([p.decode().catch(()=>{}),wait]).then(put)}
    load(k+1);load(k-1);
  }
  function grid(){turn++;one.hidden=true;all.hidden=false;box.classList.add('grid');count.textContent=total;toggle.setAttribute('aria-label','Show one photograph at a time')}
  function route(){
    const h=location.hash.slice(1);
    if(/^\d+$/.test(h)&&+h>=1&&+h<=shots.length){show(+h-1,one.hidden);scrollTo(0,0)}
    else if(h||start==='grid'){grid();const m=h&&document.getElementById(h);if(m)m.scrollIntoView()}
    else show(0,true);
  }
  // Paging replaces the address, so the Back button leaves the series in one step
  const go=n=>{show(n);history.replaceState(null,'','#'+(k+1))};
  q('.prev').addEventListener('click',()=>go(k-1));
  q('.next').addEventListener('click',()=>go(k+1));
  toggle.hidden=shots.length<2;
  const toGrid=()=>{grid();history.pushState(null,'','#all');shots[k].scrollIntoView({block:'center'})};
  toggle.addEventListener('click',()=>{if(one.hidden)location.hash=k+1;else toGrid()});
  addEventListener('hashchange',route);
  addEventListener('keydown',e=>{if(one.hidden||e.metaKey||e.ctrlKey||e.altKey)return;
    if(e.key==='ArrowLeft')go(k-1);else if(e.key==='ArrowRight')go(k+1);else if(e.key==='Escape'&&shots.length>1)toGrid()});
  let x0=null,y0=0;const st=q('.stage');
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
