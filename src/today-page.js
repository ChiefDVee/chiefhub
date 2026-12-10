(()=>{
"use strict";
/* Bronnen, streak, datums en ophalen komen uit window.ChiefTodayCore (src/today-core.js, door build.py hierboven
   ingeplakt; dezelfde kern voedt het Today-blok op de hub). Een nieuwe daily = één regel in SOURCES van die kern +
   het today-status-contract in die app + TODAY_APIS in chiefke_dispatch_check.py. Deze pagina: weergave, taal, share. */
const C=window.ChiefTodayCore,SOURCES=C.SOURCES,streak=C.streak,bestStreak=C.bestStreak,brussels=C.brussels;
const SHARE_URL="https://www.chiefke.com/chieftoday/",TIMEOUT=8000,LS_LANG="chiefke.lang";
const T={
  en:{title:"Today",lead:"All of today's daily puzzles on one page.",share:"Share today",howto:"How to play",home:"All games",language:"Language",close:"Close",shareText:"Share text",
      foot:"Your status comes straight from each game. This page only remembers your language on this device.",
      not_started:"Not played yet",in_progress:"In progress",solved:"Solved",failed:"Failed",given_up:"Gave up",soon:"Coming soon",
      loading:"Loading…",err:"Couldn't load",retry:"Retry",family:"Family",pts:"{n} pts",moves:"{n} moves",
      places:["1st","2nd","3rd","4th"],
      streak1:"day streak",streakN:"day streak",streak0:"Start your streak today",best:"Best: {n}",
      copied:"Copied — paste it anywhere.",manual:"Select the text below and copy it.",nothing:"Nothing to share yet.",
      months:["January","February","March","April","May","June","July","August","September","October","November","December"]},
  nl:{title:"Vandaag",lead:"Alle dagpuzzels van vandaag op één pagina.",share:"Deel vandaag",howto:"Hoe speel je",home:"Alle spellen",language:"Taal",close:"Sluiten",shareText:"Deeltekst",
      foot:"Je status komt rechtstreeks uit elk spel. Deze pagina onthoudt enkel je taal op dit toestel.",
      not_started:"Nog niet gespeeld",in_progress:"Bezig",solved:"Opgelost",failed:"Mislukt",given_up:"Opgegeven",soon:"Binnenkort",
      loading:"Laden…",err:"Kon niet laden",retry:"Opnieuw",family:"Familie",pts:"{n} ptn",moves:"{n} zetten",
      places:["1e","2e","3e","4e"],
      streak1:"dag op rij",streakN:"dagen op rij",streak0:"Begin vandaag aan je reeks",best:"Beste: {n}",
      copied:"Gekopieerd — plak het waar je wil.",manual:"Selecteer de tekst hieronder en kopieer hem.",nothing:"Nog niets om te delen.",
      months:["januari","februari","maart","april","mei","juni","juli","augustus","september","oktober","november","december"]}
};
const MARK={not_started:"○",in_progress:"◐",solved:"✓",failed:"✕",given_up:"–",soon:"…"};
const SQ={solved:"🟧",in_progress:"🔲"};          // share: al de rest (niet gespeeld, mislukt, opgegeven) = ⬛
const $=id=>document.getElementById(id);
const S={lang:"en",data:{},err:{},busy:{},seq:0};

/* ---- taal: geldige ?lang= > localStorage chiefke.lang > en (gedeelde key over alle producten) */
const okLang=v=>v==="en"||v==="nl";
function urlLang(){try{const m=/[?&]lang=([^&#]*)/.exec(location.search);const v=m?decodeURIComponent(m[1]):null;return okLang(v)?v:null}catch(e){return null}}
function initLang(){
  const u=urlLang();
  if(u){S.lang=u;try{localStorage.setItem(LS_LANG,u)}catch(e){}return}
  try{const s=localStorage.getItem(LS_LANG);if(okLang(s))S.lang=s}catch(e){}
}
function setLang(l){
  if(!okLang(l)||l===S.lang)return;
  const oldPl=pl();S.lang=l;
  try{localStorage.setItem(LS_LANG,l)}catch(e){}
  try{if(/[?&]lang=/.test(location.search))history.replaceState(history.state,"",location.pathname+location.search.replace(/([?&]lang=)[^&#]*/,"$1"+l)+location.hash)}catch(e){}
  paintChrome();render();
  if(pl()!==oldPl)load("daily");       // puzzeltaal volgt de UI-taal zolang chiefdaily.pl niet gekozen is
}
/* puzzeltaal ChiefDaily: chiefdaily.pl (localStorage) > de UI-taal (C.puzzleLang, dezelfde regel als ChiefDaily zelf) */
function pl(){return C.puzzleLang(S.lang)}
const t=(k,n)=>{const s=(T[S.lang][k]!==undefined?T[S.lang][k]:T.en[k]);return n===undefined?s:String(s).replace("{n}",n)};

/* ---- datum van de server (eerste bron met een geldige datum), anders Brussel (C.dayOf) */
function today(){return C.dayOf(SOURCES.map(s=>S.data[s.id]))}
function fmtDay(iso){const p=iso.split("-").map(Number);return p[2]+" "+t("months")[p[1]-1]+" "+p[0]}

/* ---- ophalen: per bron via C.fetchStatus, time-out 8 s, geen eindeloze retry (enkel Retry, visibilitychange, pageshow) */
async function load(id){
  const src=SOURCES.find(s=>s.id===id);if(!src)return;
  const seq=++S.seq;S.busy[id]=seq;S.err[id]=false;render();
  const data=await C.fetchStatus(src,{timeout:TIMEOUT,pl:pl()});
  if(S.busy[id]!==seq)return;                    // een nieuwere load van deze bron loopt al
  delete S.busy[id];
  if(data){S.data[id]=data;S.err[id]=false}else{S.err[id]=true}
  render();
}
function loadAll(){SOURCES.forEach(s=>load(s.id))}

/* ---- tekenen (DOM-API's + textContent, nooit innerHTML met data) */
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
function itemsOf(src){const d=S.data[src.id];const map={};if(d)for(const it of d.items)if(it&&typeof it.id==="string")map[it.id]=it;return map}
function mmss(s){s=Math.max(0,Math.floor(s));return Math.floor(s/60)+":"+String(s%60).padStart(2,"0")}
function scoreText(it,src){
  if(!it)return "";
  if(src&&src.unit==="time"){                                  // seconden, enkel opgelost; ChiefCode: "5/8 · 2:14"
    if(it.status!=="solved"||typeof it.score!=="number")return "";
    const att=C.attemptsText(it);return (att?att+" · ":"")+mmss(it.score);
  }
  if(Number.isInteger(it.place)&&it.place>=1&&typeof it.score==="number"){      // plaats aan tafel (lager = beter)
    const pl=t("places")[it.place-1];return t("pts",it.score)+(pl?" · "+pl:"");
  }
  if(typeof it.score==="number"&&it.score>0)return t("pts",it.score);
  if(it.status!=="not_started"&&typeof it.moves==="number"&&it.moves>0)return t("moves",it.moves);
  return "";
}
function card(src,item,it){
  const loaded=!!S.data[src.id];
  const soon=loaded&&it&&it.ready===false;
  const st=soon?"soon":(it&&T.en[it.status]!==undefined?it.status:"not_started");
  const a=soon||!loaded?el("div","card"):el("a","card");
  if(a.tagName==="A")a.href=src.link(item[0])+(src.pl?"?pl="+pl():"");
  a.classList.add("st-"+st);if(!loaded)a.classList.add("loading");
  a.dataset.item=item[0];a.dataset.status=loaded?st:"loading";
  a.appendChild(C.thumbSvg(item[5],"cv"));                       // [2026-12-07] beeld per puzzel (decoratief)
  const ct=el("span","ct");ct.appendChild(el("span","cn",S.lang==="nl"?item[2]:item[1]));
  const cs=el("span","cs");const i=el("i","",loaded?MARK[st]:"·");i.setAttribute("aria-hidden","true");
  cs.appendChild(i);cs.appendChild(el("span","",loaded?t(st):(S.err[src.id]?t("err"):t("loading"))));ct.appendChild(cs);a.appendChild(ct);
  a.appendChild(el("span","cp",soon?"":scoreText(it,src)));
  const li=el("li");li.appendChild(a);return li;
}
function group(src){
  const sec=el("section","src");sec.dataset.src=src.id;sec.setAttribute("aria-labelledby","h-"+src.id);
  const head=el("div","src-head");const h=el("h2");h.id="h-"+src.id;
  const ha=el("a");ha.href=src.home+(src.pl?"?pl="+pl():"");
  if(src.title){ha.appendChild(document.createTextNode(S.lang==="nl"?src.title[1]:src.title[0]))}
  else{ha.appendChild(document.createTextNode("Chief"));ha.appendChild(el("span","",src.name.slice(5)))}
  h.appendChild(ha);head.appendChild(h);
  const links=el("div","src-links");
  const d=S.data[src.id];
  if(d&&d.family===true&&src.family){const f=el("a","pill",t("family"));f.href=src.family+(src.pl?"?pl="+pl():"");links.appendChild(f)}
  head.appendChild(links);sec.appendChild(head);
  const ul=el("ul","cards");const map=itemsOf(src);
  for(const item of src.items)ul.appendChild(card(src,item,map[item[0]]));
  sec.appendChild(ul);
  if(S.err[src.id]&&!S.busy[src.id]){
    const p=el("p","src-err");p.setAttribute("role","status");p.appendChild(el("span","",t("err")));
    const b=el("button","pill retry",t("retry"));b.type="button";b.dataset.retry=src.id;p.appendChild(b);sec.appendChild(p);
  }
  return sec;
}
function render(){
  const day=today();
  $("day").textContent=fmtDay(day);$("day").setAttribute("datetime",day);
  const box=$("sources");const focusRetry=document.activeElement&&document.activeElement.dataset?document.activeElement.dataset.retry:null;
  box.replaceChildren(...SOURCES.map(group));
  if(focusRetry){const b=box.querySelector('[data-retry="'+focusRetry+'"]');if(b)b.focus()}
  const datas=SOURCES.map(s=>S.data[s.id]).filter(Boolean);
  const n=streak(datas,day),best=bestStreak(datas);
  $("streak-n").textContent=String(n);$("streak").classList.toggle("on",n>0);
  $("streak-l").textContent=n===0?t("streak0"):(n===1?t("streak1"):t("streakN"));
  $("streak-best").textContent=best>0?t("best",Math.max(best,n)):"";
  $("share").disabled=!datas.length;
}
function paintChrome(){
  document.documentElement.lang=S.lang;
  document.querySelectorAll("[data-t]").forEach(e=>{e.textContent=t(e.dataset.t)});
  document.querySelectorAll(".chief-lang [data-lang]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.lang===S.lang?"true":"false"));
  document.querySelectorAll("[data-ta]").forEach(e=>e.setAttribute("aria-label",t(e.dataset.ta)));
  const foot=$("today-foot");if(foot)foot.textContent=t("foot");      // regel in de brand-sync-footer (EN-tekst + id in chief_brand_targets.json)
  const home=$("btn-home");home.setAttribute("aria-label",t("home"));home.title=t("home");
  $("btn-help").setAttribute("aria-label",t("howto"));
  for(const id of ["help-body","howto-d-body"]){
    const frag=$("howto-src").content.cloneNode(true);
    if(S.lang==="nl")frag.querySelectorAll("li[data-nl]").forEach(li=>{li.textContent=li.dataset.nl});
    $(id).replaceChildren(frag);
  }
  $("share-msg").textContent="";$("share-text").hidden=true;
}

/* ---- delen: enkel statussen + streak, nooit een antwoord of score per puzzel */
function shareText(){
  const day=today(),lines=[];
  const datas=SOURCES.map(s=>S.data[s.id]).filter(Boolean);
  lines.push("ChiefToday · "+day+" · 🔥 "+streak(datas,day));
  for(const src of SOURCES){
    if(!S.data[src.id])continue;
    const map=itemsOf(src);
    const sq=src.items.filter(it=>!(map[it[0]]&&map[it[0]].ready===false)).map(it=>SQ[(map[it[0]]||{}).status]||"⬛").join("");
    if(sq)lines.push(src.short[S.lang==="nl"?1:0]+"  "+sq);
  }
  lines.push(SHARE_URL);
  return lines.join("\n");
}
function shareFallback(txt){const ta=$("share-text");ta.value=txt;ta.hidden=false;$("share-msg").textContent=t("manual");try{ta.focus();ta.select()}catch(e){}}
function share(){
  if(!SOURCES.some(s=>S.data[s.id])){$("share-msg").textContent=t("nothing");return}
  const txt=shareText();$("share-text").hidden=true;
  try{if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(txt).then(()=>{$("share-msg").textContent=t("copied")},()=>shareFallback(txt));return}}catch(e){}
  shareFallback(txt);
}

/* ---- ?-sheet (onder de kop via --chief-gamebar-h, zoals dice/bingo): ✕, Escape, tik ernaast; ⌂ met open sheet = enkel sluiten */
const help=$("help"),helpBtn=$("btn-help");
function placeHelp(){document.body.style.setProperty("--chief-gamebar-h",Math.max(0,Math.ceil($("hdr").getBoundingClientRect().bottom))+"px")}
function openHelp(){placeHelp();help.hidden=false;helpBtn.setAttribute("aria-expanded","true");try{$("btn-help-close").focus({preventScroll:true})}catch(e){}}
function closeHelp(){if(help.hidden)return;help.hidden=true;helpBtn.setAttribute("aria-expanded","false");try{helpBtn.focus({preventScroll:true})}catch(e){}}
helpBtn.onclick=()=>help.hidden?openHelp():closeHelp();
$("btn-help-close").onclick=closeHelp;
help.addEventListener("click",e=>{if(e.target===help)closeHelp()});
$("btn-home").addEventListener("click",e=>{if(!help.hidden){e.preventDefault();closeHelp()}});
document.addEventListener("keydown",e=>{if(!help.hidden&&e.key==="Escape"){e.preventDefault();closeHelp()}});
window.addEventListener("resize",()=>{if(!help.hidden)placeHelp()});
if(window.ResizeObserver)try{new ResizeObserver(placeHelp).observe($("hdr"))}catch(e){}

document.querySelector(".chief-lang").addEventListener("click",e=>{const b=e.target.closest("[data-lang]");if(b)setLang(b.dataset.lang)});
$("sources").addEventListener("click",e=>{const b=e.target.closest("[data-retry]");if(b)load(b.dataset.retry)});
$("share").onclick=share;
/* resync: terug naar het tabblad of uit de bfcache = verse status (de puzzel kan intussen gespeeld zijn) */
document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible")loadAll()});
window.addEventListener("pageshow",e=>{if(e.persisted)loadAll()});

/* test/console-hook (headless-check) */
window.ChiefToday={SOURCES,shareText,streak,load,loadAll,state:()=>JSON.parse(JSON.stringify(S)),lang:()=>S.lang,pl};

initLang();paintChrome();render();loadAll();
})();
