/* Verder spelen (2026-12-25): build.py zet dit script direct na de rijen in de pagina, zodat er bij het laden niets verspringt. Elke rij hoort bij
   een sleutel uit de whitelist (continue_key + continue_pattern in apps.json); de waarde wordt enkel getoetst, nooit getoond of verstuurd.
   Hoogstens data-max rijen; geen lopend spel = geen blok. hub.js roept dezelfde functie opnieuw op na terugkeren uit de bfcache. */
window.ChiefHubRunning=(()=>{
  const list=document.getElementById("continue-list"),max=Number(list.dataset.max);
  const run=()=>{
    const on=[];
    for(const li of list.children){
      let ok=false;
      try{const v=localStorage.getItem(li.dataset.key);ok=on.length<max&&typeof v==="string"&&new RegExp(li.dataset.re).test(v)}catch(e){}
      li.hidden=!ok;
      if(ok)on.push(li.dataset.game);
    }
    document.getElementById("continue").hidden=!on.length;
    return on;
  };
  run();
  return run;
})();
