/* ChiefToday-kern (hub v2 fase 1, 2026-11-30) = de ENIGE plek met de dailies. build.py inlinet dit bestand byte-identiek
   tussen de TODAYCORE-markers in today/index.html (ChiefToday) én index.html (Today-blok van de
   hub); --check bewaakt beide kopieën. Nooit in de HTML bewerken, enkel hier + build.py draaien.
   Een nieuwe daily = één regel in SOURCES hieronder + het today-status-contract in die app + één pad in TODAY_APIS
   (CROSS_FETCH) in 00_SCRIPTS/engines/chiefke_dispatch_check.py.
   Contract: GET <api> → {date, items: [{id, status: not_started|in_progress|solved|failed|given_up, score, ready?, place?}],
   streak, best_streak, history: [{date, done}], session, family}. Paden pad-relatief vanaf de root (doelpad /chief<naam>/
   op chiefke.com), same-origin: de cookie van de app (Path=/) gaat mee, geen externe request; zonder sessie maakt een app
   niets aan. pl = puzzeltaal meesturen (ChiefDaily). place (optioneel, ChiefHearts): plaats aan tafel. Optioneel per bron:
   title [EN, NL] = koptekst zonder "Chief…", unit "time" = score in seconden → m:ss, family null = geen Family-pill.
   [2026-12-05] Optioneel per item: attempts + max_attempts (ChiefCode) → attemptsText "5/8" vóór de tijd ("5/8 · 2:14"). */
window.ChiefTodayCore=(function(){
"use strict";
const SOURCES=[
  {id:"daily",name:"ChiefDaily",short:"Daily",api:"/chiefdaily/api/today-status",home:"/chiefdaily/",family:"/chiefdaily/family",pl:true,
   items:[["guess","Guess","Raden"],["ladder","Ladder","Ladder"],["ring","Ring","Ring"],["cipher","Cipher","Geheimschrift"],
          ["swap","Swap","Wissel"],["chain","Chain","Ketting"]],link:id=>"/chiefdaily/"+id+"/"},
  {id:"solitaire",name:"ChiefSolitaire",short:"Solitaire",api:"/chiefsolitaire/api/today-status",home:"/chiefsolitaire/",family:"/chiefsolitaire/family",pl:false,
   items:[["klondike","Klondike","Klondike"],["freecell","FreeCell","FreeCell"],["spider","Spider","Spider"]],link:()=>"/chiefsolitaire/"},
  {id:"hearts",name:"ChiefHearts",short:"Hearts",api:"/chiefhearts/api/today-status",home:"/chiefhearts/",family:"/chiefhearts/family",pl:false,
   items:[["daily","Daily","Daily"]],link:()=>"/chiefhearts/"},
  {id:"puzzle",title:["Logic puzzles","Logicapuzzels"],short:"Puzzles",api:"/chiefpuzzle/api/today-status",home:"/#puzzles",family:null,pl:false,unit:"time",
   items:[["bits","ChiefBits","ChiefBits"],["stars","ChiefStars","ChiefStars"],["six","ChiefSix","ChiefSix"],["code","ChiefCode","ChiefCode"]],link:id=>"/chief"+id+"/"}
];
const DAYS=60,LS_PL="chiefdaily.pl";
const okLang=v=>v==="en"||v==="nl";
/* puzzeltaal ChiefDaily: chiefdaily.pl (localStorage) > de UI-taal — dezelfde regel als ChiefDaily zelf */
function puzzleLang(ui){try{const v=localStorage.getItem(LS_PL);if(okLang(v))return v}catch(e){}return okLang(ui)?ui:"en"}
/* link naar één puzzel (ChiefDaily met ?pl=<puzzeltaal>) */
function itemLink(src,id,pl){return src.link(id)+(src.pl?"?pl="+pl:"")}

/* ---- datums: ISO YYYY-MM-DD, rekenen op 12:00 UTC (geen DST-gedoe) */
function brussels(){
  try{return new Intl.DateTimeFormat("en-CA",{timeZone:"Europe/Brussels",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date())}
  catch(e){const d=new Date();return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0")}
}
const prev=iso=>new Date(Date.parse(iso+"T12:00:00Z")-864e5).toISOString().slice(0,10);
/* dag van de server (eerste bron met een geldige datum), anders Brussel */
function dayOf(datas){for(const d of datas){if(d&&/^\d{4}-\d{2}-\d{2}$/.test(d.date))return d.date}return brussels()}

/* ---- streak over de apps heen: een dag telt als minstens één bron hem done heeft. Vandaag nog niets → tot gisteren.
   Begrensde historiek (DAYS): loopt de reeks tot het begin van het venster, dan minstens de langste reeks van één bron. */
function streak(datas,day){
  const done=new Set();let start=null,own=0;
  for(const d of datas){
    if(!d||!Array.isArray(d.history))continue;
    for(const h of d.history){if(h&&h.done)done.add(h.date)}
    if(d.history.length&&(start===null||d.history[0].date<start))start=d.history[0].date;
    if(Number.isInteger(d.streak))own=Math.max(own,d.streak);
  }
  let x=done.has(day)?day:prev(day),n=0;
  while(done.has(x)){n++;x=prev(x)}
  if(n>0&&start!==null&&x<start)n=Math.max(n,own);
  return n;
}
function bestStreak(datas){let b=0;for(const d of datas)if(d&&Number.isInteger(d.best_streak))b=Math.max(b,d.best_streak);return b}

/* ---- één bron ophalen, enkel lezen. Harde bovengrens = timeout (ms): AbortController + Promise.race (ook zonder
   AbortController of bij een hangende body). → data (contract) of null (fout, time-out, geen JSON). Nooit een retry hier. */
function fetchStatus(src,opt){
  opt=opt||{};
  const ms=opt.timeout||8000;
  const ctl=typeof AbortController==="function"?new AbortController():null;
  let timer=null;
  const cap=new Promise(res=>{timer=setTimeout(()=>{if(ctl)ctl.abort();res(null)},ms)});
  const go=(async()=>{
    try{
      const q="?days="+DAYS+(src.pl?"&pl="+(opt.pl||"en"):"");
      const r=await fetch(src.api+q,{credentials:"same-origin",cache:"no-store",headers:{Accept:"application/json"},signal:ctl?ctl.signal:undefined});
      const ct=r.headers.get("Content-Type")||"";
      if(r.ok&&ct.indexOf("json")>=0){const j=await r.json();if(j&&Array.isArray(j.items))return j}
    }catch(e){/* netwerk, abort, ongeldige JSON */}
    return null;
  })();
  return Promise.race([go,cap]).then(d=>{clearTimeout(timer);return d});
}

/* pogingen van een opgelost item ("5/8"), enkel met gehele attempts/max_attempts (ChiefCode), anders "" */
function attemptsText(it){return it&&Number.isInteger(it.attempts)&&Number.isInteger(it.max_attempts)&&it.max_attempts>0?it.attempts+"/"+it.max_attempts:""}

return {SOURCES,DAYS,okLang,puzzleLang,itemLink,brussels,prev,dayOf,streak,bestStreak,fetchStatus,attemptsText};
})();
