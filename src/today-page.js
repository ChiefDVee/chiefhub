(()=>{
"use strict";
if(PageLang.leaving())return;   // op weg naar het adres van de bewaarde taal: hier niets starten
/* Bronnen, streak, datums en ophalen komen uit window.ChiefTodayCore (src/today-core.js, door build.py hierboven
   ingeplakt; dezelfde kern voedt het Today-blok op de hub). Een nieuwe daily = één regel in 21_CHIEFKE/chiefke/dailies.json +
   het today-status-contract in die app. Deze pagina: weergave, taal, share; de tab Hall of Fame = src/today-hof.js. */
const C=window.ChiefTodayCore,SOURCES=C.SOURCES,streak=C.streak,bestStreak=C.bestStreak,brussels=C.brussels;
const SHARE_URL="https://www.chiefke.com/chieftoday/",TIMEOUT=8000;   // + "nl/" in het Nederlands (shareText)
const STATUSES=["not_started","in_progress","solved","failed","given_up"];
const MARK={not_started:"○",in_progress:"◐",solved:"✓",failed:"✕",given_up:"–",soon:"…"};
const SQ={solved:"🟧",in_progress:"🔲"};          // share: al de rest (niet gespeeld, mislukt, opgegeven) = ⬛
const $=id=>document.getElementById(id);
const S={lang:PageLang.lang(),pl:"en",data:{},err:{},busy:{},seq:0};

/* ---- taal (2026-12-16, ronde 3b): adres per taal via page-lang.js (/chieftoday/ = EN, /chieftoday/nl/ = NL). De taalknop wisselt
   ter plaatse en haalt NIETS opnieuw op: de statussen blijven staan. Puzzeltaal ChiefDaily = chiefdaily.pl (localStorage) > de UI-taal,
   voor het ophalen vastgelegd in loadAll. De links volgen de schermtaal van nu (linkPl): koos de speler geen puzzeltaal, dan opent een tik
   na een taalwissel de puzzel in die taal, zoals ChiefDaily zelf zou doen; een gekozen puzzeltaal blijft (2026-12-17, ronde 3c). */
function pl(){return S.pl}
function linkPl(){return C.puzzleLang(S.lang)}
const T=(k,n)=>PageLang.t(k,n===undefined?undefined:{n});
const at=u=>C.langPath(u,S.lang);                                      // NL → het NL-adres waar dat bestaat
const home=u=>S.lang==="nl"&&/^\/#/.test(u)?"/nl/"+u.slice(1):at(u);   // "/#puzzles" → "/nl/#puzzles"

/* ---- datum van de server (eerste bron met een geldige datum), anders Brussel (C.dayOf) */
function today(){return C.dayOf(SOURCES.map(s=>S.data[s.id]))}
function fmtDay(iso){const p=iso.split("-").map(Number);return p[2]+" "+T("month_"+p[1])+" "+p[0]}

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
function loadAll(){S.pl=C.puzzleLang(S.lang);SOURCES.forEach(s=>load(s.id))}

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
  const num=n=>src&&src.unit==="signed"?C.signed(n):n;          // ChiefKingen: +6, 0, −3 (hoger = beter)
  if(Number.isInteger(it.place)&&it.place>=1&&typeof it.score==="number"){      // plaats aan tafel
    const pl=it.place<=4?T("place_"+it.place):"";return T("pts",num(it.score))+(pl?" · "+pl:"");
  }
  if(typeof it.score==="number"&&(it.score>0||(src&&src.unit==="signed"&&it.status==="solved")))return T("pts",num(it.score));
  if(it.status!=="not_started"&&typeof it.moves==="number"&&it.moves>0)return T("moves",it.moves);
  return "";
}
function card(src,item,it){
  const loaded=!!S.data[src.id];
  const soon=loaded&&it&&it.ready===false;
  const st=soon?"soon":(it&&STATUSES.includes(it.status)?it.status:"not_started");
  const a=soon||!loaded?el("div","card"):el("a","card");
  if(a.tagName==="A")a.href=at(C.itemLink(src,item[0],linkPl()));                    // [2026-12-16] NL → het NL-adres waar dat bestaat
  a.classList.add("st-"+st);if(!loaded)a.classList.add("loading");
  a.dataset.item=item[0];a.dataset.status=loaded?st:"loading";
  a.appendChild(C.thumbSvg(item[5],"cv"));                       // [2026-12-07] beeld per puzzel (decoratief)
  const ct=el("span","ct");ct.appendChild(el("span","cn",S.lang==="nl"?item[2]:item[1]));
  const cs=el("span","cs");const i=el("i","",loaded?MARK[st]:"·");i.setAttribute("aria-hidden","true");
  cs.appendChild(i);cs.appendChild(el("span","",loaded?T(st):(S.err[src.id]?T("err"):T("loading"))));ct.appendChild(cs);a.appendChild(ct);
  a.appendChild(el("span","cp",soon?"":scoreText(it,src)));
  const li=el("li");li.appendChild(a);return li;
}
function group(src){
  const sec=el("section","src");sec.dataset.src=src.id;sec.setAttribute("aria-labelledby","h-"+src.id);
  const head=el("div","src-head");const h=el("h2");h.id="h-"+src.id;
  const ha=el("a");ha.href=home(src.home+(src.pl?"?pl="+linkPl():""));
  if(src.title){ha.appendChild(document.createTextNode(S.lang==="nl"?src.title[1]:src.title[0]))}
  else{ha.appendChild(document.createTextNode("Chief"));ha.appendChild(el("span","",src.name.slice(5)))}
  h.appendChild(ha);head.appendChild(h);
  const links=el("div","src-links");
  const d=S.data[src.id];
  if(d&&d.family===true&&src.family){const f=el("a","pill",T("family"));f.href=src.family+(src.pl?"?pl="+linkPl():"");links.appendChild(f)}
  head.appendChild(links);sec.appendChild(head);
  const ul=el("ul","cards");const map=itemsOf(src);
  for(const item of src.items)ul.appendChild(card(src,item,map[item[0]]));
  sec.appendChild(ul);
  if(S.err[src.id]&&!S.busy[src.id]){
    const p=el("p","src-err");p.setAttribute("role","status");p.appendChild(el("span","",T("err")));
    const b=el("button","pill retry",T("retry"));b.type="button";b.dataset.retry=src.id;p.appendChild(b);sec.appendChild(p);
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
  $("streak-l").textContent=n===0?T("streak0"):(n===1?T("streak1"):T("streakN"));
  $("streak-best").textContent=best>0?T("best",Math.max(best,n)):"";
  $("share").disabled=!datas.length;
}
function paintChrome(){
  for(const id of ["help-body","howto-d-body"])$(id).replaceChildren($("howto-src").content.cloneNode(true));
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
  lines.push(SHARE_URL+(S.lang==="nl"?"nl/":""));
  return lines.join("\n");
}
function shareFallback(txt){const ta=$("share-text");ta.value=txt;ta.hidden=false;$("share-msg").textContent=T("manual");try{ta.focus();ta.select()}catch(e){}}
function share(){
  if(!SOURCES.some(s=>S.data[s.id])){$("share-msg").textContent=T("nothing");return}
  const txt=shareText();$("share-text").hidden=true;
  try{if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(txt).then(()=>{$("share-msg").textContent=T("copied")},()=>shareFallback(txt));return}}catch(e){}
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

$("sources").addEventListener("click",e=>{const b=e.target.closest("[data-retry]");if(b)load(b.dataset.retry)});
$("share").onclick=share;
/* resync: terug naar het tabblad of uit de bfcache = verse status (de puzzel kan intussen gespeeld zijn) */
document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible")loadAll()});
window.addEventListener("pageshow",e=>{if(e.persisted)loadAll()});

/* test/console-hook (headless-check) */
window.ChiefToday={SOURCES,shareText,streak,load,loadAll,state:()=>JSON.parse(JSON.stringify(S)),lang:()=>S.lang,pl};

PageLang.on(l=>{S.lang=l;paintChrome();render()});
paintChrome();render();loadAll();
})();
