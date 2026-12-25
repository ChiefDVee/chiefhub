/* Hub v2 fase 1 (2026-11-30): Play now (willekeurig uit apps.json play_now), Today-blok (window.ChiefTodayCore = dezelfde
   bron als ChiefToday, src/today-core.js), Continue (whitelist uit apps.json: key + regex, de waarde wordt nooit getoond).
   Data + teksten = #hub-data (build.py). Enkel DOM-API's + textContent, localStorage altijd in try/catch, geen spinner:
   een bron die faalt of de time-out haalt, laat zijn groepkaart zonder voortgang en zijn rijen op "Play" staan. */
(()=>{
"use strict";
const $=id=>document.getElementById(id);

/* ---- Rails + filterchips (2026-12-20, fase 2). Staat vóór #hub-data: de rails werken ook als de rest faalt. html.js en
   data-filter staan al op <html> (LANGBOOT-blok, vóór de eerste render); het verbergen zelf doet hub.css op data-tags. */
const FILTER="chiefke.hubfilter";
function rails(){
  const root=document.documentElement,still=matchMedia("(prefers-reduced-motion: reduce)");
  const chips=[...document.querySelectorAll(".filter-chip")];
  const list=[...document.querySelectorAll(".apps-section")].map(sec=>({sec,ul:sec.querySelector(".grid"),all:sec.querySelector(".rail-all"),
    n:sec.querySelector(".rail-n"),btns:[...sec.querySelectorAll(".rail-btn")],cards:[...sec.querySelectorAll(".card-item")]}));
  const shown=(r,f)=>r.cards.filter(c=>f==="all"||c.dataset.tags.split(" ").includes(f));
  /* ‹ › weg als alles past of de rail open is; aan een uiteinde aria-disabled (geen disabled: de focus blijft staan).
     "All N" (2026-12-20, P45) volgt dezelfde meting: enkel als er kaarten buiten beeld zitten, of als de rail open is (om te sluiten). */
  function arrows(r){
    const max=r.ul.scrollWidth-r.ul.clientWidth,open=r.ul.classList.contains("is-open"),off=open||max<=1;
    r.all.hidden=!open&&max<=1;
    for(const b of r.btns){b.hidden=off;b.setAttribute("aria-disabled",(b.dataset.dir==="1"?r.ul.scrollLeft>=max-1:r.ul.scrollLeft<=1)?"true":"false")}
  }
  function paint(f){
    root.dataset.filter=f;
    for(const c of chips)c.setAttribute("aria-pressed",c.dataset.filter===f?"true":"false");
    for(const r of list){r.n.textContent=String(shown(r,f).length);r.ul.scrollLeft=0;arrows(r)}
  }
  for(const c of chips)c.addEventListener("click",()=>{lsSet(FILTER,c.dataset.filter);paint(c.dataset.filter)});
  for(const r of list){
    r.all.addEventListener("click",()=>{r.all.setAttribute("aria-expanded",r.ul.classList.toggle("is-open")?"true":"false");arrows(r)});
    for(const b of r.btns)b.addEventListener("click",()=>{
      const c=shown(r,root.dataset.filter)[0];
      r.ul.scrollBy({left:Number(b.dataset.dir)*(c.offsetWidth+parseFloat(getComputedStyle(r.ul).columnGap)),behavior:still.matches?"auto":"smooth"});
    });
    r.ul.addEventListener("scroll",()=>arrows(r),{passive:true});
  }
  if(window.ResizeObserver){const ro=new ResizeObserver(es=>{for(const e of es)arrows(list.find(r=>r.ul===e.target))});for(const r of list)ro.observe(r.ul)}
  else window.addEventListener("resize",()=>list.forEach(arrows));
  paint(root.dataset.filter||"all");
  const on=chips.find(c=>c.getAttribute("aria-pressed")==="true"),box=$("filters");      // bewaarde chip in beeld in de chiprij
  if(on)box.scrollLeft=on.offsetLeft+on.offsetWidth-box.offsetLeft-box.clientWidth+16;
}
rails();

let D=null;
try{D=JSON.parse($("hub-data").textContent)}catch(e){return}
const C=window.ChiefTodayCore,T=D.t;
const fmt=(s,o)=>String(s).replace(/\{(\w+)\}/g,(m,k)=>o[k]!==undefined?String(o[k]):m);
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function nameNode(name){
  const f=document.createDocumentFragment();
  if(name.indexOf("Chief")===0&&name.length>5){f.appendChild(document.createTextNode("Chief"));f.appendChild(el("span","name-accent",name.slice(5)))}
  else f.appendChild(document.createTextNode(name));
  return f;
}
function lsGet(k){try{return localStorage.getItem(k)}catch(e){return null}}
function lsSet(k,v){try{localStorage.setItem(k,v)}catch(e){}}

/* ---- Play now: willekeurig (crypto.getRandomValues) uit de apps met play_now; zonder JS = de eerste (href van build.py).
   Nooit twee keer na elkaar hetzelfde spel (2026-11-30): de laatste keuze staat in chiefhub.playnow_last (try/catch; zonder
   storage enkel in het geheugen van deze pagina) en valt uit de trekking. Na een tik meteen een nieuwe keuze (na de
   navigatie: setTimeout, zodat de tik zelf naar het getoonde doel gaat), ook bij terugkeren via bfcache (pageshow). */
const LAST="chiefhub.playnow_last";
let lastMem=null,pick=null;
function rnd(n){try{const a=new Uint32Array(1);crypto.getRandomValues(a);return a[0]%n}catch(e){return 0}}
function choose(){
  const all=D.play_now,last=lsGet(LAST)||lastMem;
  const pool=all.length>1?all.filter(p=>p.name!==last):all;
  const from=pool.length?pool:all;
  return from.length?from[rnd(from.length)]:null;
}
function setPick(){pick=choose();if(pick){const b=$("play-now");b.setAttribute("href",pick.url);b.dataset.game=pick.name}}
setPick();
$("play-now").addEventListener("click",()=>{if(pick){lastMem=pick.name;lsSet(LAST,pick.name)}setTimeout(setPick,0)});
window.addEventListener("pageshow",e=>{if(e.persisted)setPick()});

/* ---- Continue: enkel whitelisted keys, max continue_max, zonder lopend spel = rij weg */
function running(){
  const out=[];
  for(const c of D.continue){
    if(out.length>=D.continue_max)break;
    let re=null;try{re=new RegExp(c.pattern)}catch(e){continue}
    const v=lsGet(c.key);
    if(typeof v==="string"&&re.test(v))out.push(c);
  }
  return out;
}
function paintContinue(){
  const list=running();
  $("continue-list").replaceChildren(...list.map(c=>{
    const a=el("a","pill-link");a.href=c.url;a.dataset.game=c.name;
    a.appendChild(nameNode(c.name));
    const sep=el("span","pill-sep"," · ");sep.setAttribute("aria-hidden","true");a.appendChild(sep);
    a.appendChild(el("span","pill-short",T.continue_label));
    const li=el("li");li.appendChild(a);return li;
  }));
  $("continue").hidden=!list.length;
}

/* ---- Today (2026-12-05): één kaart per groep (C.GROUPS, vaste volgorde; items via C.groupItems = SOURCES-volgorde).
   Kaart = beeld (sprite #th-<thumb>) + titel + omschrijving + "N of M done"/"Done ✓" (enkel als alle bronnen van de groep
   binnen zijn). Meerdere items = <button aria-expanded> die inline rijen openklapt (max. één groep open); één item = link.
   DOM één keer opgebouwd (buildToday), statussen in place bijgewerkt (paintToday): open/focus blijven staan bij nieuwe data.
   Status per bron parallel, time-out D.timeout per bron; faalt een bron → kaart zonder voortgang, rijen op "Play". */
const S={data:{},seq:0,t0:0,ms:null,open:null};
/* [2026-12-05, NL-hub] taal = die van de pagina (/ = en, /nl/ = nl; <html lang> van build.py), niet localStorage: LANGBOOT
   heeft de bezoeker al naar de juiste URL gestuurd. LI = index in de [EN, NL]-paren van today-core; links naar een spel op
   /nl/ gaan naar het NL-adres van dat product (C.langLink) of krijgen lang=nl (zoals de kaarten van build.py: lang_url). */
const uiLang=document.documentElement.lang==="nl"?"nl":"en",LI=uiLang==="nl"?1:0;
const L=u=>C.langLink(u,uiLang);
function mmss(s){s=Math.max(0,Math.floor(s));return Math.floor(s/60)+":"+String(s%60).padStart(2,"0")}
function scoreText(it,src){
  if(!it||it.status!=="solved")return "";
  if(src.unit==="time"){if(typeof it.score==="number"){const att=C.attemptsText(it);return (att?att+" · ":"")+mmss(it.score)}return ""}   // ChiefCode: "5/8 · 2:14"
  if(src.unit==="signed")return typeof it.score==="number"?fmt(T.today_pts,{n:C.signed(it.score)}):"";                        // ChiefKingen: ook 0 en negatief
  if(typeof it.score==="number"&&it.score>0)return fmt(T.today_pts,{n:it.score});
  return "";
}
const G=C.GROUPS.map(g=>({g,items:C.groupItems(g.id),li:null,card:null,prog:null,rows:[],list:null}));
function setOpen(id){
  S.open=id;
  for(const x of G){if(!x.list)continue;const on=x.g.id===id;x.list.hidden=!on;x.card.setAttribute("aria-expanded",on?"true":"false");x.li.classList.toggle("is-open",on)}
}
function buildToday(){
  const lis=[];
  for(const x of G){
    const li=el("li","tg");li.dataset.group=x.g.id;li.dataset.status="none";
    const multi=x.items.length>1;
    const card=multi?el("button","tg-card"):el("a","tg-card");
    if(multi){card.type="button";card.id="tg-btn-"+x.g.id;card.setAttribute("aria-expanded","false");card.setAttribute("aria-controls","tg-rows-"+x.g.id)}
    card.appendChild(C.thumbSvg(x.g.thumb,"tg-thumb"));
    const txt=el("span","tg-text");txt.appendChild(el("span","tg-title",x.g.title[LI]));txt.appendChild(el("span","tg-desc",x.g.desc[LI]));
    const prog=el("span","tg-prog");txt.appendChild(prog);card.appendChild(txt);
    const side=multi?el("span","tg-chev"):el("span","tg-go","→");side.setAttribute("aria-hidden","true");card.appendChild(side);
    li.appendChild(card);
    if(multi){
      const ul=el("ul","tg-rows");ul.id="tg-rows-"+x.g.id;ul.hidden=true;
      for(const {src,item} of x.items){
        const row=el("a","tg-row");row.dataset.src=src.id;row.dataset.item=item[0];row.dataset.status="none";
        row.appendChild(C.thumbSvg(item[5],"tg-row-thumb"));          // [2026-12-07] beeld per rij
        const rt=el("span","tg-row-text");rt.appendChild(el("span","tg-row-name",item[1+LI]));rt.appendChild(el("span","tg-row-desc",item[3+LI]));
        const chip=el("span","chip chip--play",T.today_play);row.appendChild(rt);row.appendChild(chip);
        const rli=el("li");rli.appendChild(row);ul.appendChild(rli);x.rows.push({src,item,row,chip});
      }
      li.appendChild(ul);x.list=ul;
      card.addEventListener("click",()=>setOpen(S.open===x.g.id?null:x.g.id));
    }
    x.li=li;x.card=card;x.prog=prog;lis.push(li);
  }
  $("today-groups").replaceChildren(...lis);
}
function itemState(src,id){
  const d=S.data[src.id];if(!d)return {st:"none",it:null};
  const it=d.items.find(o=>o&&o.id===id)||null;
  if(it&&it.ready===false)return {st:"soon",it};
  return {st:it&&it.status==="solved"?"done":it&&it.status==="given_up"?"gave":it&&it.status==="failed"?"failed":"play",it};   // [2026-12-25] opgegeven of verloren = nooit "Speel" (telt niet als klaar)
}
function paintToday(){
  const pl=C.puzzleLang(uiLang);
  for(const x of G){
    let n=0,m=0;const loaded=x.items.every(({src})=>!!S.data[src.id]);
    for(const {src,item} of x.items){const {st}=itemState(src,item[0]);if(st!=="soon"){m++;if(st==="done")n++}}
    if(x.rows.length){
      for(const r of x.rows){
        const {st,it}=itemState(r.src,r.item[0]);
        r.row.dataset.status=st;r.row.classList.toggle("tg-row--soon",st==="soon");
        if(st==="soon"){r.row.removeAttribute("href");r.row.setAttribute("aria-disabled","true")}
        else{r.row.href=L(C.itemLink(r.src,r.item[0],pl));r.row.removeAttribute("aria-disabled")}
        r.chip.className="chip chip--"+(st==="none"?"play":st);
        r.chip.textContent=st==="soon"?T.today_soon:st==="gave"?T.today_gave_up:st==="failed"?T.today_failed:(st==="done"?fmt(T.today_row_done,{x:scoreText(it,r.src)||T.today_done}):T.today_play);
      }
    }else{const {src,item}=x.items[0];x.card.href=L(C.itemLink(src,item[0],pl))}
    const all=loaded&&m>0&&n===m;
    x.li.dataset.status=loaded?(all?"done":"play"):"none";
    x.prog.textContent=loaded&&m>0?(all?T.today_all_done:fmt(T.today_sum,{n,m})):"";
  }
  const datas=C.SOURCES.map(s=>S.data[s.id]).filter(Boolean);
  const k=datas.length?C.streak(datas,C.dayOf(datas)):0;
  $("today-streak").textContent=k>0?fmt(k===1&&T.today_streak1?T.today_streak1:T.today_streak,{n:k}):"";
}
function loadToday(){
  const seq=++S.seq,pl=C.puzzleLang(uiLang);let left=C.SOURCES.length;
  S.t0=Date.now();S.ms=null;
  for(const src of C.SOURCES){
    C.fetchStatus(src,{timeout:D.timeout,pl}).then(d=>{
      if(seq!==S.seq)return;
      if(d)S.data[src.id]=d;
      paintToday();
      if(--left===0)S.ms=Date.now()-S.t0;
    });
  }
}

/* terug uit de bfcache = verse status en Continue (er kan intussen gespeeld zijn) */
window.addEventListener("pageshow",e=>{if(e.persisted){paintContinue();loadToday()}});
/* test/console-hook (headless-check) */
window.ChiefHub={state:()=>({ms:S.ms,loaded:Object.keys(S.data),open:S.open,playNow:pick,continue:running().map(c=>c.name)}),loadToday,paintContinue};

/* ---- 👤 (profielen ronde 3): enkel in stand "on". Eén GET naar de status van de dispatcher (zelfde origin, geen query, niets
   bewaard); faalt hij of is de stand iets anders, dan blijft de knop verborgen. Emoji van het actieve profiel via textContent. */
function profileButton(){
  const a=$("hub-me");
  if(!a||!window.fetch||typeof D.status!=="string"||D.status.charAt(0)!=="/"||D.status.charAt(1)==="/")return;
  fetch(D.status,{credentials:"same-origin",cache:"no-store"}).then(r=>r.ok?r.json():null).then(d=>{
    if(!d||d.mode!=="on"||typeof d.page!=="string"||d.page.charAt(0)!=="/"||d.page.charAt(1)==="/")return;
    const chat=()=>{if(window.ChiefChat)window.ChiefChat.me(d)};                 // [ronde 5] chatknop vóór het profiel (assets/chat/chat.js, defer:
    if(window.ChiefChat)chat();else document.addEventListener("DOMContentLoaded",chat);      // kan na dit antwoord pas geladen zijn)
    a.href=d.page+"?return="+encodeURIComponent(location.pathname);
    if(d.profile&&d.profile.emoji)a.textContent=d.profile.emoji;
    if(d.profile&&d.profile.name){a.setAttribute("aria-label",d.profile.name);a.title=d.profile.name}
    a.hidden=false;
  }).catch(()=>{});
}

/* ---- melding uit notice.json (2026-12-22, P51): enkel op de vrije lijn naast het wordmark, dus als de knoppen al op een tweede rij staan
   (gsm met chatknop), tot en met data-until (datum van het toestel). Past hij daar niet, dan blijft hij weg. Niets bewaard. */
function notice(){
  const a=$("hub-note"),now=new Date();
  if(!a||[now.getFullYear(),String(now.getMonth()+1).padStart(2,"0"),String(now.getDate()).padStart(2,"0")].join("-")>a.dataset.until)return;
  const box=a.parentNode,mark=a.previousElementSibling,right=a.nextElementSibling;
  const fit=()=>{
    a.hidden=true;
    const high=box.offsetHeight;
    if(right.getBoundingClientRect().top<mark.getBoundingClientRect().bottom)return;
    a.hidden=false;
    if(box.offsetHeight>high||box.scrollWidth>box.clientWidth)a.hidden=true;
  };
  fit();
  if(window.ResizeObserver){const ro=new ResizeObserver(fit);ro.observe(right);ro.observe(box)}
  else window.addEventListener("resize",fit);
}

buildToday();paintToday();paintContinue();loadToday();profileButton();notice();
})();
