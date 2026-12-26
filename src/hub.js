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

/* ---- Plaats voor de groepskaart en voor "Met wie speel je?" (Met vrienden, enkel met twee groepen of meer). chiefhub.group_h en chiefhub.who_h = hoe
   hoog ze de vorige keer waren (enkel een getal, in px); het script in <head> hield die plaats al vrij (data-group, data-whos). in = gevuld en gemeten,
   enkel als ze zichtbaar zijn; anders gaan ze weg, en zonder groep ook de sleutels. */
const GROUP_H="chiefhub.group_h",WHO_H="chiefhub.who_h";
let grouped=false,whos=false;
const tall=id=>Math.round($(id).getBoundingClientRect().height);
function keepH(){
  const g=grouped&&tall("group-card"),w=whos&&tall("friends-who");
  if(g)lsSet(GROUP_H,g);
  if(w)lsSet(WHO_H,w);
}
function groupIn(nodes){
  $("group-card").replaceChildren(...nodes);
  root.style.removeProperty("--hub-group-h");root.dataset.group="";
  grouped=true;keepH();
}
function whoOut(forget){
  root.style.removeProperty("--hub-who-h");delete root.dataset.whos;whos=false;
  if(forget)lsDel(WHO_H);
}
function groupOut(forget){
  whoOut(forget);
  root.style.removeProperty("--hub-group-h");delete root.dataset.group;
  if(forget)lsDel(GROUP_H);
  if(forget&&pick){pick=null;keep();go()}
}

/* ---- Schermen. Gewone links naar #friends, #solo en #help, dus Terug van de browser werkt. homeY = waar de bezoeker op de startpagina stond,
   history.state.hub = hoeveel schermen er op deze pagina voor dit scherm open waren (dan is "Terug" een echte stap terug, anders een nieuwe stap
   naar de startpagina). Het staat bij de stap zelf: de terugknop van de browser en herladen tellen zo vanzelf mee.
   data-go = het adres dat meteen start: pas in href als het scherm opengaat, zodat robots geen spellen starten. */
const VIEWS=["friends","solo","help"];
let homeY=0,depth=0;
const anchor=()=>location.hash.slice(1);
/* Met wie: #friends-<groep> (Speel samen) opent Met vrienden met die groep gekozen; het adres wordt meteen #friends, de keuze staat bij de stap zelf
   (history.state.who), dus Terug en herladen houden ze. De groep gaat enkel in het fragment van de spellinks mee, nooit in de HTML of een query. */
const WHO=/^#friends-([A-Za-z0-9_-]{1,64})$/;
let pick=null,arrived=false;
function keep(){history.replaceState(pick?{hub:depth,who:pick}:{hub:depth},"")}
function go(){
  const v=now(),to=v==="friends"&&pick?"#group="+encodeURIComponent(pick):"";
  for(const a of all(".view--"+v+" [data-go]"))a.setAttribute("href",a.dataset.go+to);
  for(const b of all("#friends-who button"))b.setAttribute("aria-pressed",String(b.dataset.who===pick));
}
/* van Speel samen kom je om een spel te kiezen: op een gsm staan de vraag en de tegels dan meteen in beeld */
function aim(){if(!wide.matches)($("friends-who").offsetHeight?$("friends-who"):document.querySelector(".view--friends .group")).scrollIntoView()}
const now=()=>VIEWS.includes(anchor())?anchor():"home";
function show(focus){
  const v=now(),old=root.dataset.view;
  root.dataset.view=v;
  for(const a of all('a[href^="#"]')){
    const to=a.getAttribute("href").slice(1);
    if(to===v)a.setAttribute("aria-current","true");else if(VIEWS.includes(to))a.removeAttribute("aria-current");
  }
  go();
  if(v===old&&!arrived)return;
  if(v==="home"){
    keepH();
    const at=anchor()&&$(anchor());
    if(at)at.scrollIntoView();else scrollTo(0,homeY);
    return;
  }
  const h=document.querySelector(".view--"+v+" .view-title");
  if(!wide.matches||h.getBoundingClientRect().top<0)scrollTo(0,0);
  if(focus)h.focus({preventScroll:true});
  keepH();
  if(arrived){aim();arrived=waiting}
}
function step(){                                                                  // een nieuwe stap heeft nog geen telling, een oude wel
  const s=history.state,old=s&&Number.isInteger(s.hub),m=WHO.exec(location.hash);
  if(old)depth=s.hub;else depth++;
  pick=m?m[1]:old&&typeof s.who==="string"?s.who:null;
  if(m){arrived=true;history.replaceState(null,"",location.pathname+location.search+"#friends")}
  if(m||!old)keep();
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
let waiting=true;                                                                       // nog geen antwoord over de groepen
depth=-1;step();
show(false);

let D=null;
try{D=JSON.parse($("hub-data").textContent)}catch(e){waiting=false;groupOut();return}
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
/* Chat opent het tabblad van die groep: chat.js kiest bij het openen het kanaal in chiefke.chattab. De kanalen komen pas na haar eerste antwoord
   binnen: tot dan (hoogstens 4 s) wacht de tik. */
function openChat(id){
  const c=window.ChiefChat,t0=Date.now(),key="group:"+id;
  if(!c)return;
  lsSet("chiefke.chattab",key);
  if(c.state().open&&c.state().tab!==key)c.close();
  c.tick();
  (function wait(){
    const s=c.state();
    if(s.open)return;
    if(s.channels.some(x=>x.key===key))c.open();else if(Date.now()-t0<4000)setTimeout(wait,150);
  })();
}
const nameOf=g=>g.kind==="family"?T.grp_family:g.name;
/* Eén blok per groep: naam en aantal leden, haar spellen (R.spots), en de knoppen. Op de startpagina precies één regel en eerst Speel samen;
   op Met vrienden (list) alle regels, en geen Speel samen: daar kies je al een spel. */
function groupBlock(g,many,page,chat,list){
  const box=el("div","grp"),head=el("div","card-head"),row=el("div","pill-row"),name=nameOf(g),label=(e,s)=>{if(many)e.setAttribute("aria-label",s+": "+name);return e};
  head.append(document.querySelector(".choice--friends .icon").cloneNode(true),el("b","",name),
    el("span","muted small",g.members===1?T.grp_member1:fmt(T.grp_members,{n:g.members})));
  box.append(head);
  if(D.rooms.length){
    const spot=el("div",list?"room-list":"room-line");
    box.append(spot);R.spots.push({id:String(g.id),el:spot,list,sig:""});
  }
  if(!list){const a=pill("a",T.play,"#friends-"+encodeURIComponent(g.id));a.classList.add("is-key");row.append(label(a,T.play))}
  if(chat&&g.chat!==false){const b=pill("button",T.grp_chat);b.addEventListener("click",()=>openChat(g.id));row.append(label(b,T.grp_chat))}
  if(g.role==="owner"||g.role==="admin")row.append(label(pill("a",T.grp_invite,page+"#invite-"+encodeURIComponent(g.id)),T.grp_invite));
  if(row.firstChild)box.append(row);
  return box;
}
/* "Met wie speel je?" boven de tegels, enkel met twee groepen of meer. Nog een tik op de gekozen groep maakt de keuze ongedaan. */
function whoRow(groups){
  if(pick&&!groups.some(g=>String(g.id)===pick)){pick=null;keep()}
  if(groups.length<2)whoOut(true);
  else{
    const row=el("div","pill-row");
    row.append(...groups.map(g=>{
      const b=pill("button",nameOf(g));
      b.dataset.who=String(g.id);
      b.addEventListener("click",()=>{pick=pick===b.dataset.who?null:b.dataset.who;keep();go()});
      return b;
    }));
    $("friends-who").replaceChildren(el("h2","section-title",T.who),row);
    root.style.removeProperty("--hub-who-h");root.dataset.whos="";whos=true;keepH();
  }
  go();
}
/* Spellen en open kamers van mijn groepen: één GET per app (D.rooms, uit de mountmap) bij het laden en als het tabblad weer in beeld komt. Startpagina:
   per groep één regel met een vaste hoogte, het eerste dat geldt: een spel waar ik aan de beurt ben, een kamer van een ander met een vrije plaats, een
   spel dat bezig is, een kamer waar ik al in zit. "Met vrienden": alles, hoogstens 10 per groep. Tot het eerste antwoord staat de regel leeg op haar
   plaats; antwoordt een app niet, dan blijft haar vorige stand staan. */
const R={spots:[],last:[],seq:0};
const gameOf=r=>D.games[String(r.path).split("r/")[0]];
const rank=r=>r.is==="game"?(r.turn?0:2):r.seated?3:1;
/* tekst met {plaatshouders}; een naam krijgt een eigen stuk, zodat enkel zij ingekort wordt (hub.css) */
function say(into,text,vars){
  for(const s of String(text).split(/(\{\w+\})/)){
    const k=s.slice(1,-1);
    if(s.charAt(0)!=="{"||vars[k]===undefined)into.append(s);
    else into.append(k==="names"||k==="host"?el("span","who-name",vars[k]):String(vars[k]));
  }
  return into;
}
function roomRow(r){
  const row=el("div","room-line"),game=gameOf(r),n=Array.isArray(r.names)?r.names:[],vars={game,host:r.host,n:r.free,names:n.length>1?n[0]+" +"+(n.length-1):n[0]};
  const own=r.is==="room"&&r.seated,text=r.is==="room"&&!own?T.rooms_line:own&&r.free?T.rooms_own:
    ["{game}"].concat(n.length?T.rooms_with:[],r.turn?T.rooms_turn:[]).join(" · ");
  const label=own?T.rooms_open:r.is==="game"?T.again_go:T.rooms_join,a=pill("a",label,r.path);
  a.setAttribute("aria-label",label+": "+game+(own||!(r.host||n.length)?"":", "+(r.is==="game"?vars.names:r.host)));
  row.append(say(el("span"),text,vars),a);
  return row;
}
function drawRooms(){
  const known=R.last.some(x=>x),rows=R.last.flatMap(x=>x||[]).filter(r=>inner(r.path)&&gameOf(r)&&(r.is==="game"||r.seated||r.free>0))
    .sort((a,b)=>rank(a)-rank(b)||(b.at||b.created||0)-(a.at||a.created||0));
  for(const s of R.spots){
    const mine=rows.filter(r=>String(r.group)===s.id).slice(0,s.list?10:1),sig=JSON.stringify([known,mine]);
    if(sig===s.sig)continue;                                                     // niets nieuws: de knop onder een vinger blijft staan
    s.sig=sig;
    const had=s.el.contains(document.activeElement),none=el("div","room-line muted");
    none.append(el("span","",known?T.rooms_none:""));
    const out=mine.length?mine.map(roomRow):[none];
    if(s.list)s.el.replaceChildren(...out);else{s.el.replaceWith(out[0]);s.el=out[0]}
    if(had&&s.el.querySelector("a"))s.el.querySelector("a").focus({preventScroll:true});
  }
}
function loadRooms(){
  if(!R.spots.length)return;
  const seq=++R.seq,of=(d,k,is)=>(Array.isArray(d[k])?d[k]:[]).filter(r=>r).map(r=>({...r,is}));
  Promise.all(D.rooms.map(getJson)).then(ds=>{
    if(seq!==R.seq)return;
    R.last=ds.map((d,i)=>d&&Array.isArray(d.rooms)?of(d,"rooms","room").concat(of(d,"games","game")):R.last[i]||null);
    drawRooms();
  });
}
function account(){
  const me=$("hub-me"),card=$("friends-card");
  if(!window.fetch||!inner(D.status)){waiting=false;groupOut();return}
  getJson(D.status).then(d=>{
    if(!d||d.mode!=="on"||!d.profile)waiting=arrived=false;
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
      waiting=false;
      if(!p||!Array.isArray(p.groups)){groupOut();return}
      const groups=p.groups;
      if(!groups.length){
        groupOut(true);
        $("grp-text").textContent=T.grp_text_profile;
        $("grp-go").textContent=T.grp_new;$("grp-go").href=page+"#new-group";
        S.status="profile";
        return;
      }
      const blocks=(gs,list)=>gs.map(g=>groupBlock(g,groups.length>1,page,!!d.chat,list));
      card.replaceChildren(...blocks(groups,true));
      groupIn(blocks(groups.slice(0,D.groups_max),false));
      whoRow(groups);
      if(arrived&&now()==="friends")aim();
      arrived=false;
      loadRooms();
      $("no-account").className="muted";$("no-account").textContent=T.group_only;
      S.status="group";
    });
  });
}

/* terug uit de bfcache = verse stand (er kan intussen gespeeld zijn) */
addEventListener("pageshow",e=>{if(e.persisted){window.ChiefHubRunning();loadToday();loadRooms()}});
document.addEventListener("visibilitychange",()=>{if(!document.hidden)loadRooms()});
/* test- en consolehaak (headless-check) */
window.ChiefHub={state:()=>({view:root.dataset.view,who:root.dataset.who,running:window.ChiefHubRunning(),done:S.done,ms:S.ms,status:S.status}),choose,loadToday};
loadToday();account();
})();
