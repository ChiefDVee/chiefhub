/* ChiefToday-kern (hub v2 fase 1, 2026-11-30). [2026-12-21, profielen ronde 4c] GROUPS en SOURCES zijn GEGENEREERD uit
   21_CHIEFKE/chiefke/dailies.json (enige bron van de dailies, ook voor de Hall of Fame): nooit hier bewerken. build.py inlinet dit bestand byte-identiek
   tussen de TODAYCORE-markers in today/index.html (ChiefToday) én index.html (Today-blok van de
   hub); --check bewaakt beide kopieën. Nooit in de HTML bewerken, enkel hier + build.py draaien.
   Een nieuwe daily = één regel in dailies.json (+ build.py) + het today-status-contract in die app.
   Contract: GET <api> → {date, items: [{id, status: not_started|in_progress|solved|failed|given_up, score, ready?, place?}],
   streak, best_streak, history: [{date, done}], session, family}. Paden pad-relatief vanaf de root (doelpad /chief<naam>/
   op chiefke.com), same-origin: de cookie van de app (Path=/) gaat mee, geen externe request; zonder sessie maakt een app
   niets aan. pl = puzzeltaal meesturen (ChiefDaily). place (optioneel, ChiefHearts): plaats aan tafel. Optioneel per bron:
   title [EN, NL] = koptekst zonder "Chief…", short [EN, NL] = naam in de deeltekst, unit "time" = score in seconden → m:ss, unit "signed" = punten met teken (ChiefKingen: +6, 0, −3; ook 0 en negatief zijn een score), family null = geen Family-pill.
   [2026-12-05] Optioneel per item: attempts + max_attempts (ChiefCode) → attemptsText "5/8" vóór de tijd ("5/8 · 2:14").
   [2026-12-05, hub Today-groepen] Verplicht per bron: group = id uit GROUPS (Today-blok van de hub = één kaart per groep,
   vaste volgorde = GROUPS). Items = [id, naam EN, naam NL, omschrijving EN, omschrijving NL, thumb] (omschrijving ≤ 30 tekens,
   feitelijk, enkel wat een gast kan). GROUPS: id, thumb (= 14_CHIEFHUB/src/thumbs/<thumb>.svg), title [EN, NL],
   desc [EN, NL] (≤ 40 tekens), geen merk- of puzzelnamen. build.py leest beide tabellen (één regel per groep/bron, deze
   vorm) en faalt (exit 2, ook bij --check) bij een bron zonder group, een onbekende group, een lege groep, een item
   zonder omschrijving of een te lange tekst.
   [2026-12-07, beeld per rij] Elk item heeft verplicht een 6e veld thumb = sleutel van 14_CHIEFHUB/src/thumbs/<thumb>.svg
   (hergebruik van een spelkaart) of src/thumbs/today/<thumb>.svg (daily-<kind> = kopie uit chiefletters via build.py, nooit
   met de hand); zonder sleutel of bestand = exit 2. thumbSvg(sleutel, klasse) = het beeld uit de sprite van de pagina. */
window.ChiefTodayCore=(function(){
"use strict";
const GROUPS=[
  {id:"words",thumb:"words",title:["Word puzzles","Woordpuzzels"],desc:["Six small word puzzles","Zes kleine woordpuzzels"]},
  {id:"solitaire",thumb:"solitaire",title:["Solitaire","Solitaire"],desc:["Three daily deals, always solvable","Drie dagelijkse deals, altijd oplosbaar"]},
  {id:"hearts",thumb:"hearts",title:["Hearts and Kingen","Harten en Kingen"],desc:["The same cards for everyone","Voor iedereen dezelfde kaarten"]},
  {id:"logic",thumb:"logic",title:["Logic puzzles","Logicapuzzels"],desc:["Four grids and a code to crack","Vier roosters en een code om te kraken"]}
];
const SOURCES=[
  {id:"daily",group:"words",name:"ChiefDaily",short:["Daily","Daily"],api:"/chiefdaily/api/today-status",home:"/chiefdaily/",family:"/chiefdaily/family",pl:true,
   items:[["guess","Guess","Raden","Guess the word in 6 tries","Raad het woord in 6 beurten","daily-guess"],
          ["ladder","Ladder","Ladder","Change one letter per step","Eén letter per stap wisselen","daily-ladder"],
          ["ring","Ring","Ring","Make words from 7 letters","Woorden uit 7 letters","daily-ring"],
          ["cipher","Cipher","Geheimschrift","Crack a coded sentence","Kraak een gecodeerde zin","daily-cipher"],
          ["swap","Swap","Wissel","Swap letters into 4 words","Wissel letters tot 4 woorden","daily-swap"],
          ["chain","Chain","Ketting","Link compound words","Koppel samengestelde woorden","daily-chain"]],link:id=>"/chiefdaily/"+id+"/"},
  {id:"solitaire",group:"solitaire",name:"ChiefSolitaire",short:["Solitaire","Solitaire"],api:"/chiefsolitaire/api/today-status",home:"/chiefsolitaire/",family:"/chiefsolitaire/family",pl:false,
   items:[["klondike","Klondike","Klondike","Draw 1, alternate colors","Trek 1, kleuren afwisselen","klondike"],
          ["freecell","FreeCell","FreeCell","Every card open, 4 free cells","Alles open, 4 vrije vakken","freecell"],
          ["spider","Spider","Spider","Build suits from King to Ace","Reeksen van heer tot aas","spider"]],link:()=>"/chiefsolitaire/"},
  {id:"hearts",group:"hearts",name:"ChiefHearts",short:["Hearts","Hearts"],api:"/chiefhearts/api/today-status",home:"/chiefhearts/",family:"/chiefhearts/family",pl:false,
   items:[["daily","Hearts daily","Harten van de dag","Four deals vs three bots","Vier deals tegen drie bots","hearts"]],link:()=>"/chiefhearts/"},
  {id:"kingen",group:"hearts",name:"ChiefKingen",short:["Kingen","Kingen"],api:"/chiefkingen/api/today-status",home:"/chiefkingen/",family:"/chiefkingen/family",pl:false,unit:"signed",
   items:[["daily","Kingen of the day","Kingen van de dag","Three games, one score","Drie spellen, één score","kingen"]],link:()=>"/chiefkingen/?start=daily"},
  {id:"puzzle",group:"logic",title:["Logic puzzles","Logicapuzzels"],short:["Puzzles","Puzzels"],api:"/chiefpuzzle/api/today-status",home:"/#puzzles",family:null,pl:false,unit:"time",
   items:[["bits","ChiefBits","ChiefBits","0s and 1s, balanced lines","0 en 1, elke lijn in balans","bits"],
          ["stars","ChiefStars","ChiefStars","One star per row and region","Eén ster per rij en gebied","stars"],
          ["six","ChiefSix","ChiefSix","1 to 6 in every row and box","1 tot 6 in elke rij en blok","six"],
          ["nine","ChiefNine","ChiefNine","Fill in 1 to 9","Vul 1 tot 9 in","nine"],
          ["code","ChiefCode","ChiefCode","Crack the code of shapes","Kraak de code van vormen","code"]],link:id=>"/chief"+id+"/"}
];
const DAYS=60,LS_PL="chiefdaily.pl";
const okLang=v=>v==="en"||v==="nl";
/* puzzeltaal ChiefDaily: chiefdaily.pl (localStorage) > de UI-taal — dezelfde regel als ChiefDaily zelf */
function puzzleLang(ui){try{const v=localStorage.getItem(LS_PL);if(okLang(v))return v}catch(e){}return okLang(ui)?ui:"en"}
/* [2026-12-16] producten met een eigen NL-adres: leeg in de bron, ingevuld door build.py uit langs in
   21_CHIEFKE/chiefke/mounts.json. langPath = /chief<naam>/… → /chief<naam>/nl/… voor zo'n product (landing, updates/ en elke
   subpagina <naam>/ zoals /chiefdaily/guess/; query en #anker blijven), anders de URL ongewijzigd. Een pad zonder slash op het
   einde (stats, family) of dieper (roomlink, api) heeft geen taaladres. */
const NL_PATHS=[];
/* [2026-12-24] een spel met één adres dat niet Engels is (langs ["nl"]: ChiefKingen), ook ingevuld door build.py: in zijn eigen
   taal de URL zelf, vanaf een pagina in een andere taal lang=<taal> erbij. Zelfde regel als lang_url in build.py. */
const OWN_LANG={};
const addLang=(u,lang)=>u.replace(/^([^#]*)/,b=>b+(b.indexOf("?")<0?"?":"&")+"lang="+lang);
function langPath(u,lang){
  const m=/^(\/chief[a-z0-9]+\/)((?:(?!nl\/)[a-z]+\/)?(?:[?#].*)?)$/.exec(u);
  if(m&&OWN_LANG[m[1]])return OWN_LANG[m[1]]===lang?u:addLang(u,lang);
  return lang==="nl"&&m&&NL_PATHS.includes(m[1])?m[1]+"nl/"+m[2]:u;
}
/* de hub: zoals langPath, maar in het Nederlands krijgt ook een product zonder NL-adres lang=nl mee */
function langLink(u,lang){
  const to=langPath(u,lang),own=/^\/chief[a-z0-9]+\//.exec(u);
  return lang==="nl"&&to===u&&!(own&&OWN_LANG[own[0]])?addLang(u,lang):to;
}
const signed=n=>n>0?"+"+n:n<0?"−"+(-n):"0";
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
/* langste reeks: over de apps heen binnen het venster, of de langste van één bron als die langer is (kan van vóór het venster zijn).
   De Hall of Fame rekent met dezelfde definitie op de volledige historiek (streaks in 21_CHIEFKE/chiefke/halloffame.py, test). */
function bestStreak(datas){
  const done=new Set();let b=0;
  for(const d of datas){
    if(!d)continue;
    if(Number.isInteger(d.best_streak))b=Math.max(b,d.best_streak);
    if(Array.isArray(d.history))for(const h of d.history)if(h&&h.done)done.add(h.date);
  }
  for(const x of done){let n=1,y=prev(x);while(done.has(y)){n++;y=prev(y)}b=Math.max(b,n)}
  return b;
}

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

/* items van een groep in SOURCES-volgorde → [{src, item}] (Today-blok van de hub) */
function groupItems(gid){const out=[];for(const src of SOURCES)if(src.group===gid)for(const item of src.items)out.push({src,item});return out}

/* één decoratief beeld uit de inline sprite van de pagina (build.py, <symbol id="th-<key>">); geen request */
const SVGNS="http://www.w3.org/2000/svg";
function thumbSvg(key,cls){
  const svg=document.createElementNS(SVGNS,"svg");svg.setAttribute("class",cls);svg.setAttribute("viewBox","0 0 96 64");
  svg.setAttribute("aria-hidden","true");svg.setAttribute("focusable","false");
  const use=document.createElementNS(SVGNS,"use");use.setAttribute("href","#th-"+key);svg.appendChild(use);return svg;
}

return {GROUPS,SOURCES,DAYS,okLang,puzzleLang,langPath,langLink,signed,itemLink,brussels,prev,dayOf,streak,bestStreak,fetchStatus,attemptsText,groupItems,thumbSvg};
})();
