/* Hub (2026-12-25): vier schermen in één pagina (home, #friends, #solo, #help). De teksten en links staan in de HTML (build.py); dit script doet
   enkel de schermwissel, "Verras me", de dagstand, 👤 en de groepskaart. Data en teksten voor het script = #hub-data (build.py).
   Enkel DOM-API's + textContent; localStorage altijd in try/catch. Het script in <head> (LANGBOOT) zette al data-view en data-who op <html>. */
(()=>{
"use strict";
const $=id=>document.getElementById(id),root=document.documentElement,all=s=>[...document.querySelectorAll(s)];
const wide=matchMedia("(min-width: 1040px)"),back=root.dataset.who==="back";
function lsGet(k){try{return localStorage.getItem(k)}catch(e){return null}}
function lsSet(k,v){try{localStorage.setItem(k,v)}catch(e){}}
function lsDel(k){try{localStorage.removeItem(k)}catch(e){}}
try{localStorage.removeItem("chiefke.hubfilter")}catch(e){}                     // sleutel van de vroegere filterknoppen
/* #today = de knop bovenaan; voor wie al speelde staat daar de kaart met de dagstand */
if(back){$("today").removeAttribute("id");$("today-card").id="today"}

/* ---- Plaats voor de groepskaart. chiefhub.group_h = hoe hoog ze de vorige keer was (enkel een getal, in px); het script in <head> hield die plaats
   al vrij met een lege kaart (data-group). in = gevuld en gemeten, enkel als ze zichtbaar is; anders gaat de kaart weg, en zonder groep ook de sleutel. */
const GROUP_H="chiefhub.group_h";
let grouped=false;
function keepGroupH(){const h=Math.round($("group-card").getBoundingClientRect().height);if(grouped&&h)lsSet(GROUP_H,h)}
function groupIn(nodes){
  $("group-card").replaceChildren(...nodes);
  root.style.removeProperty("--hub-group-h");root.dataset.group="";
  grouped=true;keepGroupH();
}
function groupOut(forget){
  root.style.removeProperty("--hub-group-h");delete root.dataset.group;
  if(forget)lsDel(GROUP_H);
}

/* ---- Schermen. Gewone links naar #friends, #solo en #help, dus Terug van de browser werkt. homeY = waar de bezoeker op de startpagina stond,
   history.state.hub = hoeveel schermen er op deze pagina voor dit scherm open waren (dan is "Terug" een echte stap terug, anders een nieuwe stap
   naar de startpagina). Het staat bij de stap zelf: de terugknop van de browser en herladen tellen zo vanzelf mee.
   data-go = het adres dat meteen start: pas in href als het scherm opengaat, zodat robots geen spellen starten. */
const VIEWS=["friends","solo","help"];
let homeY=0,depth=0;
const anchor=()=>location.hash.slice(1);
const now=()=>VIEWS.includes(anchor())?anchor():"home";
function show(focus){
  const v=now(),old=root.dataset.view;
  root.dataset.view=v;
  for(const a of all('a[href^="#"]')){
    const to=a.getAttribute("href").slice(1);
    if(to===v)a.setAttribute("aria-current","true");else if(VIEWS.includes(to))a.removeAttribute("aria-current");
  }
  for(const a of all(".view--"+v+" [data-go]"))a.setAttribute("href",a.dataset.go);
  if(v===old)return;
  if(v==="home"){
    keepGroupH();
    const at=anchor()&&$(anchor());
    if(at)at.scrollIntoView();else scrollTo(0,homeY);
    return;
  }
  const h=document.querySelector(".view--"+v+" .view-title");
  if(!wide.matches||h.getBoundingClientRect().top<0)scrollTo(0,0);
  if(focus)h.focus({preventScroll:true});
}
function step(){                                                                  // een nieuwe stap heeft nog geen telling, een oude wel
  const s=history.state;
  if(s&&Number.isInteger(s.hub))depth=s.hub;
  else{depth++;history.replaceState({hub:depth},"")}
}
function home(){history.pushState({hub:0},"",location.pathname+location.search);depth=0;show(true)}
addEventListener("scroll",()=>{if(root.dataset.view==="home"&&now()==="home")homeY=scrollY},{passive:true});
document.addEventListener("click",e=>{
  const a=e.target.closest("a");
  if(!a||e.defaultPrevented||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||e.button)return;
  if(a.hasAttribute("data-home")||a.hasAttribute("data-back")){
    e.preventDefault();
    if(now()==="home")scrollTo(0,0);
    else if(a.hasAttribute("data-back")&&!wide.matches&&depth>0)history.back();
    else home();
  }
});
addEventListener("hashchange",()=>{step();show(true)});                                   // niet op popstate: dan zet de browser de focus nadien terug op de pagina
addEventListener("keydown",e=>{if(e.key==="Escape"&&!e.defaultPrevented&&now()==="help")home()});
/* het nieuws staat op een breed scherm open (de drie eerste, hub.css), op een gsm dicht */
function news(){$("latest").open=wide.matches||anchor()==="latest";$("latest").firstElementChild.tabIndex=wide.matches?-1:0}
wide.addEventListener("change",news);
news();
depth=-1;step();
show(false);

let D=null;
try{D=JSON.parse($("hub-data").textContent)}catch(e){groupOut();return}
const C=window.ChiefTodayCore,T=D.t;
const fmt=(s,o)=>String(s).replace(/\{(\w+)\}/g,(m,k)=>o[k]!==undefined?String(o[k]):m);
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}

/* ---- Verras me: bij elke tik een willekeurig spel (crypto.getRandomValues) uit de apps met play_now, nooit twee keer na elkaar hetzelfde
   (chiefhub.playnow_last; zonder opslag enkel in het geheugen van deze pagina). In de HTML staat de landing van het eerste spel. */
const LAST="chiefhub.playnow_last";
let lastMem=null;
function rnd(n){try{const a=new Uint32Array(1);crypto.getRandomValues(a);return a[0]%n}catch(e){return 0}}
function choose(){
  const last=lsGet(LAST)||lastMem,pool=D.play_now.filter(p=>p.name!==last),from=pool.length?pool:D.play_now;
  return from[rnd(from.length)];
}
function surprise(e){
  const a=e.target.closest("[data-random]");
  if(!a||e.button>1)return;
  const p=choose();
  lastMem=p.name;lsSet(LAST,p.name);
  a.setAttribute("href",p.url);
}
document.addEventListener("click",surprise);
document.addEventListener("auxclick",surprise);

/* ---- Puzzels van vandaag, enkel voor wie al speelde: "Elke dag N nieuwe" tot elke bron geantwoord heeft (time-out D.timeout per bron), daarna de
   echte stand op dezelfde plaats en in dezelfde hoogte. Enkel opgelost telt als klaar; antwoordt een bron niet, dan verandert er niets. */
const S={seq:0,done:null,ms:null,status:"wait"};
const ui=root.lang==="nl"?"nl":"en";
function loadToday(){
  if(!back)return;
  const seq=++S.seq,t0=Date.now(),pl=C.puzzleLang(ui);
  Promise.all(C.SOURCES.map(s=>C.fetchStatus(s,{timeout:D.timeout,pl}))).then(ds=>{
    if(seq!==S.seq)return;
    S.ms=Date.now()-t0;
    if(ds.some(d=>!d))return;
    let k=0,m=0;
    C.SOURCES.forEach((s,i)=>{for(const item of s.items){
      const it=ds[i].items.find(o=>o&&o.id===item[0]);
      if(it&&it.ready===false)continue;
      m++;
      if(it&&it.status==="solved")k++;
    }});
    const days=C.streak(ds,C.dayOf(ds));
    S.done=[k,m];
    $("today-bar").style.width=(m?100*k/m:0)+"%";
    $("today-count").textContent=!k?T.today_new:k===m?fmt(T.today_all,{m}):fmt(T.today_done,{k,m});
    $("today-streak").textContent=days>1?fmt(T.today_streak,{n:days}):days===1?T.today_streak1:"";
  });
}

/* ---- 👤 en de groep. Eén GET naar de status van de dispatcher (zelfde origin); enkel met een profiel ook de groepen. Drie standen onder de tegels van
   "Met vrienden": geen profiel (staat in de HTML), een profiel zonder groep, in een groep. Mislukt een aanvraag, dan blijft de stand zonder profiel. */
const inner=u=>typeof u==="string"&&u.charAt(0)==="/"&&u.charAt(1)!=="/";
function getJson(url){
  const ctl=typeof AbortController==="function"?new AbortController():null,t=setTimeout(()=>ctl&&ctl.abort(),8000);
  return fetch(url,{credentials:"same-origin",cache:"no-store",signal:ctl?ctl.signal:undefined}).then(r=>r.ok?r.json():null).catch(()=>null).then(d=>{clearTimeout(t);return d});
}
function pill(tag,text,href){const e=el(tag,"pill-link",text);if(href)e.setAttribute("href",href);else e.type="button";return e}
/* de kanalen van de chat komen pas na haar eerste antwoord binnen: tot dan (hoogstens 4 s) wacht de tik */
function openChat(){
  const c=window.ChiefChat,t0=Date.now();
  if(!c)return;
  c.tick();
  (function go(){
    const s=c.state();
    if(s.open)return;
    if(s.channels.length)c.open();else if(Date.now()-t0<4000)setTimeout(go,150);
  })();
}
function groupCard(groups,page,chat){
  const out=[],talk=()=>{const b=pill("button",T.grp_chat);b.addEventListener("click",openChat);return b};
  for(const g of groups){
    const head=el("div","card-head"),row=el("div","pill-row"),name=g.kind==="family"?T.grp_family:g.name;
    head.append(document.querySelector(".choice--friends .icon").cloneNode(true),el("b","",name),
      el("span","muted small",g.members===1?T.grp_member1:fmt(T.grp_members,{n:g.members})));
    if(chat&&groups.length===1)row.append(talk());
    if(g.role==="owner"||g.role==="admin"){
      const a=pill("a",T.grp_invite,page+"#invite-"+encodeURIComponent(g.id));
      if(groups.length>1)a.setAttribute("aria-label",T.grp_invite+": "+name);
      row.append(a);
    }
    out.push(head);
    if(row.firstChild)out.push(row);
  }
  if(chat&&groups.length>1){const row=el("div","pill-row is-apart");row.append(talk());out.push(row)}
  return out;
}
/* Open kamers van mijn groepen: één GET per app (D.rooms, uit de mountmap) bij het laden en als het tabblad weer in beeld komt. Startpagina: één
   regel met een vaste hoogte, de nieuwste kamer of "Nu geen kamer open"; tot het antwoord er is, staat ze leeg op haar plaats. "Met vrienden": alles.
   Antwoordt een app niet, dan blijft haar vorige stand staan. */
const R={line:null,list:null,last:[],seq:0,sig:"",groups:[]};
const gameOf=r=>D.games[String(r.path).split("r/")[0]];
function roomRow(r){
  const row=el("div","room-line"),a=pill("a",T.rooms_join,r.path),name=gameOf(r);
  a.setAttribute("aria-label",T.rooms_join+": "+name+", "+r.host);
  row.append(el("span","",fmt(T.rooms_line,{game:name,host:r.host,n:r.free})),a);
  return row;
}
function drawRooms(){
  const rows=R.last.flatMap(x=>x||[]).filter(r=>r&&inner(r.path)&&gameOf(r)).sort((a,b)=>b.created-a.created).slice(0,10);
  const known=R.last.some(x=>x),sig=JSON.stringify([known,rows]);
  if(sig===R.sig)return;                                                         // niets nieuws: de knop onder een vinger blijft staan
  R.sig=sig;
  const none=()=>{const e=el("div","room-line muted");e.append(el("span","",known?T.rooms_none:""));return e};
  const first=rows.length?roomRow(rows[0]):none();
  R.line.replaceWith(first);R.line=first;
  const out=[];
  for(const g of R.groups){
    const mine=rows.filter(r=>r.group===g.id);
    if(mine.length)out.push(el("h3","",fmt(T.rooms_title,{group:g.kind==="family"?T.grp_family:g.name})),...mine.map(roomRow));
  }
  R.list.replaceChildren(...(out.length?out:[none()]));
}
function loadRooms(){
  if(!R.line)return;
  const seq=++R.seq;
  Promise.all(D.rooms.map(getJson)).then(ds=>{
    if(seq!==R.seq)return;
    R.last=ds.map((d,i)=>d&&Array.isArray(d.rooms)?d.rooms:R.last[i]||null);
    drawRooms();
  });
}
function account(){
  const me=$("hub-me"),card=$("friends-card");
  if(!window.fetch||!inner(D.status)){groupOut();return}
  getJson(D.status).then(d=>{
    if(!d){groupOut();S.status="none";return}                                                // geen antwoord = de stand zonder profiel
    if(d.mode!=="on"||!inner(d.page)){me.classList.add("is-off");card.classList.add("is-off");groupOut(true);S.status="off";return}
    const chat=()=>{if(window.ChiefChat)window.ChiefChat.me(d)};                 // assets/chat/chat.js is defer: kan na dit antwoord pas geladen zijn
    if(window.ChiefChat)chat();else document.addEventListener("DOMContentLoaded",chat);
    const page=d.page+"?return="+encodeURIComponent(location.pathname);
    me.href=$("grp-go").href=page;
    S.status="none";
    if(!d.profile){groupOut(true);return}
    if(d.profile.emoji)me.textContent=d.profile.emoji;
    if(d.profile.name){me.setAttribute("aria-label",d.profile.name);me.title=d.profile.name}
    getJson(D.status.replace(/status$/,"profiles")).then(p=>{
      if(!p||!Array.isArray(p.groups)){groupOut();return}
      const groups=p.groups.slice(0,D.groups_max);
      if(!groups.length){
        groupOut(true);
        $("grp-text").textContent=T.grp_text_profile;
        $("grp-go").textContent=T.grp_new;$("grp-go").href=page+"#new-group";
        S.status="profile";
        return;
      }
      const home=groupCard(groups,page,!!d.chat),all=groupCard(groups,page,!!d.chat);
      if(D.rooms.length){
        R.groups=p.groups;R.line=el("div","room-line");R.list=el("div","room-list");
        home.push(R.line);all.push(R.list);
      }
      card.replaceChildren(...all);
      groupIn(home);
      loadRooms();
      $("no-account").className="muted";$("no-account").textContent=T.group_only;
      S.status="group";
    });
  });
}

/* terug uit de bfcache = verse stand (er kan intussen gespeeld zijn) */
addEventListener("pageshow",e=>{if(e.persisted){window.ChiefHubRunning();loadToday()}});
document.addEventListener("visibilitychange",()=>{if(!document.hidden)loadRooms()});
/* test- en consolehaak (headless-check) */
window.ChiefHub={state:()=>({view:root.dataset.view,who:root.dataset.who,running:window.ChiefHubRunning(),done:S.done,ms:S.ms,status:S.status}),choose,loadToday};
loadToday();account();
})();
