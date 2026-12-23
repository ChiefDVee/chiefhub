/* Hall of Fame op ChiefToday (profielen ronde 4c, 2026-12-21), door build.py ingeplakt (HOFJS). Tab #hof naast "Vandaag"; de gegevens
   komen pas bij het openen, van de dispatcher (GET /chiefke/api/hof, no-store + noindex): geen naam staat ooit in de HTML van deze
   pagina, en zolang de tab open is staat er een robots-noindex in de kop. Namen enkel via textContent. De dailies, hun groepen en namen
   komen mee in het antwoord (bron 21_CHIEFKE/chiefke/dailies.json): hier staat geen lijst.
   locked = je eigen daily van vandaag is nog niet af; why = wel af, maar niet in het dagklassement. */
(()=>{
"use strict";
if(PageLang.leaving())return;
const API="/chiefke/api/hof",REPORT="/chiefletters/api/feedback",TIMEOUT=8000;
const CATS=["streak","finished","wins"];
const C=window.ChiefTodayCore,$=id=>document.getElementById(id);
const T=(k,o)=>PageLang.t(k,o);
const S={data:null,err:false,seq:0,board:"global",daily:"",open:{alltime:true},asked:0};
const li=()=>PageLang.lang()==="nl"?1:0;
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e}
const isOpen=()=>location.hash==="#hof";
const mmss=s=>Math.floor(s/60)+":"+String(Math.floor(s)%60).padStart(2,"0");

async function load(){
  const seq=++S.seq,ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),TIMEOUT);let d=null,status=0;
  try{
    const r=await fetch(API+"?board="+encodeURIComponent(S.board)+(S.daily?"&daily="+encodeURIComponent(S.daily):""),
      {credentials:"same-origin",cache:"no-store",signal:ctl.signal});
    status=r.status;d=r.ok?await r.json():null;
  }catch(e){d=null}
  clearTimeout(timer);
  if(seq!==S.seq)return;                                             // intussen een ander bord gekozen
  if(!d&&S.board!=="global"&&(status===403||status===400)){S.board="global";return load()}      // geen lid (meer) van die groep
  S.data=d;S.err=!d;render();
}

/* ---- tekenen */
function value(d,r){
  if(d.score==="time")return mmss(r.seconds);
  if(d.score==="points")return T("pts",{n:d.unit==="signed"?C.signed(r.score):r.score});
  return T(d.unit==="moves"?"moves":"hof_tries",{n:r.score})+" · "+mmss(r.seconds);
}
function list(box,rank,fmt){
  const ol=el("ol","hr");let last=0;
  for(const r of rank.rows){
    const row=el("li",r.me?"me":"");
    if(r.rank>last+1&&last>=10)row.classList.add("gap");
    last=r.rank;
    row.append(el("span","hr-n",String(r.rank)),el("span","hr-e",r.emoji||"👤"),el("span","hr-w",r.name===null?T("hof_deleted"):r.name),el("span","hr-v",fmt(r)));
    ol.appendChild(row);
  }
  box.appendChild(rank.rows.length?ol:el("p","hof-empty",T("hof_empty")));
}
function fold(id,title,body){
  const d=el("details","hg");d.dataset.group=id;d.open=!!S.open[id];
  d.appendChild(el("summary","",title));
  const box=el("div","hg-body");body(box);d.appendChild(box);
  d.addEventListener("toggle",()=>{S.open[id]=d.open});
  return d;
}
const label=d=>d.name[li()]+(d.lang?" · "+d.lang.toUpperCase():"");
/* puzzels met een eigen versie per taal: eerst de puzzeltaal van deze speler */
function ordered(rows){const pl=C.puzzleLang(PageLang.lang());return rows.slice().sort((a,b)=>(a.lang&&a.lang!==pl?1:0)-(b.lang&&b.lang!==pl?1:0))}
function allTime(box){
  const d=S.data;
  if(d.me)box.appendChild(el("p","hof-note",T("hof_now",{n:d.me.streak})));
  for(const c of CATS){
    const sec=el("section","hd");sec.dataset.cat=c;sec.appendChild(el("h3","",T("hof_"+c)));
    if(c==="finished"){
      const s=el("select");s.id="hof-daily";s.setAttribute("aria-label",T("hof_which"));
      s.appendChild(new Option(T("hof_all"),""));
      for(const x of ordered(d.dailies))s.appendChild(new Option(label(x),x.key));
      s.value=S.daily;s.addEventListener("change",()=>{S.daily=s.value;load()});sec.appendChild(s);
    }
    list(sec,d.alltime[c],r=>String(r.value));box.appendChild(sec);
  }
}
function daily(box,x){
  const sec=el("section","hd");sec.dataset.daily=x.key;sec.appendChild(el("h3","",label(x)));
  if(x.locked)sec.appendChild(el("p","hof-empty",T("hof_locked",{n:x.players})));
  else{if(x.why)sec.appendChild(el("p","hof-note",T("hof_why_"+x.why)));list(sec,x,r=>value(x,r))}
  box.appendChild(sec);
}
function render(){
  const on=isOpen(),d=S.data,box=$("hof-body");
  $("view-today").hidden=on;$("hof").hidden=!on;
  for(const b of document.querySelectorAll("[data-tab]"))b.setAttribute("aria-pressed",String((b.dataset.tab==="hof")===on));
  let m=document.querySelector('meta[name="robots"][data-hof]');
  if(on&&!m){m=el("meta");m.name="robots";m.content="noindex";m.dataset.hof="";document.head.appendChild(m)}else if(!on&&m)m.remove();
  if(!on)return;
  $("hof-err").hidden=!S.err;$("hof-load").hidden=!!d||S.err;
  const pills=$("hof-boards");pills.replaceChildren();box.replaceChildren();$("hof-guest").hidden=true;
  if(!d)return;
  if(d.boards.length>1)for(const b of d.boards){
    const p=el("button","pill",b.id==="global"?T("hof_global"):b.name);p.type="button";p.dataset.board=b.id;p.setAttribute("aria-pressed",String(b.id===d.board));
    p.addEventListener("click",()=>{S.board=b.id;for(const q of pills.children)q.setAttribute("aria-pressed",String(q===p));load()});pills.appendChild(p);
  }
  const g=$("hof-guest"),hiddenMe=d.me&&!d.me.shown&&d.board==="global";
  if(d.page&&(!d.me||hiddenMe)){
    const a=el("a","",T(hiddenMe?"hof_off":"hof_guest"));a.href=d.page+"?return="+encodeURIComponent(location.pathname);
    g.replaceChildren(a);g.hidden=false;
  }
  box.appendChild(fold("alltime",T("hof_alltime"),allTime));
  box.appendChild(el("h2","hof-h",T("hof_day")));
  for(const grp of d.groups){
    const rows=ordered(d.dailies.filter(x=>x.group===grp.id));
    if(rows.length)box.appendChild(fold(grp.id,grp.title[li()],b=>rows.forEach(x=>daily(b,x))));
  }
}
function show(){S.board="global";S.daily="";render();if(isOpen())load()}
for(const b of document.querySelectorAll("[data-tab]"))b.addEventListener("click",()=>{
  const want=b.dataset.tab==="hof"?"#hof":"";
  if(want===location.hash)return;
  history.replaceState(history.state,"",location.pathname+location.search+want);show();
});
$("hof-retry").addEventListener("click",()=>{S.err=false;render();load()});
window.addEventListener("hashchange",show);
document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="visible"&&isOpen())load()});

/* ---- een naam melden: zelfde meldkanaal als "Report a problem" in de spellen (CHIEFS_FEEDBACK_COMMAND.md), inline */
$("hof-report").addEventListener("click",()=>{const f=$("hof-form");f.hidden=!f.hidden;S.asked=Date.now();$("hof-msg").textContent="";if(!f.hidden)$("hof-text").focus()});
$("hof-form").addEventListener("submit",e=>{
  e.preventDefault();
  const text=$("hof-text").value.trim(),say=k=>{$("hof-msg").textContent=T(k)},b=$("hof-send");
  if(!text||b.disabled)return;
  b.disabled=true;
  fetch(REPORT,{method:"POST",credentials:"same-origin",headers:{"Content-Type":"application/json","X-Letters":"1"},signal:AbortSignal.timeout?AbortSignal.timeout(TIMEOUT):undefined,
    body:JSON.stringify({text:"[Hall of Fame] "+text,t:Date.now()-S.asked,hp:$("hof-hp").value,ctx:{sub:"hof",lang:PageLang.lang()}})})
    .then(r=>{if(r.ok){$("hof-text").value="";$("hof-form").hidden=true}say(r.ok?"hof_sent":r.status===429?"hof_rate":"hof_unsent")},()=>say("hof_unsent")).then(()=>{b.disabled=false});
});

window.ChiefHof={state:S,load,render};
PageLang.on(render);
show();
})();
