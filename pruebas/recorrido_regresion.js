// Recorrido de regresión: pegar en la consola del navegador con la sesión del actor abierta.
// Sigue los enlaces internos con GET y excluye los que cambian datos. Resultado en window.__res.
(() => { window.__crawl = async (maxPages=400) => {
  const SKIP=/logout|salir|eliminar|desactivar|activar|delete|borrar|export|descargar|download|toggle|aprobar|rechazar|revocar|cerrar|reabrir|seguimiento\/|\/media\/|\.pdf|\.xlsx|\.csv|ajax|json|api\//i;
  const start=[...document.querySelectorAll('a.sidebar-link')].map(a=>a.getAttribute('href')).filter(h=>h&&h.startsWith('/'));
  const seen=new Set(), keys=new Set(), queue=[...new Set(start)], res=[]; const t0=performance.now();
  while(queue.length && res.length<maxPages){
    const u=queue.shift(); if(seen.has(u)) continue; seen.add(u);
    const s=performance.now(); let st=0, html='';
    try{const r=await fetch(u,{cache:'no-store',redirect:'manual'}); st=r.status; if(st===200) html=await r.text();}catch(e){st=-1}
    res.push({u,st,ms:Math.round(performance.now()-s)});
    if(st===200){
      const doc=new DOMParser().parseFromString(html,'text/html');
      for(const a of doc.querySelectorAll('a[href]')){
        let h=a.getAttribute('href'); if(!h||!h.startsWith('/')||h.startsWith('//')||SKIP.test(h)) continue;
        const base=h.split('#')[0]; const path=base.split('?')[0];
        const key=base.includes('?')? path+'?'+base.split('?')[1].split('&').map(p=>p.split('=')[0]).sort().join('&') : path;
        if(!seen.has(base) && !keys.has(key)){ keys.add(key); queue.push(base); }
      }
    }
  }
  const by={}; for(const r of res){by[r.st]=(by[r.st]||0)+1}
  const ms=res.map(r=>r.ms).sort((a,b)=>a-b);
  return {host:location.host,paginas:res.length,estados:by,p50:ms[Math.floor(ms.length/2)],p95:ms[Math.floor(ms.length*.95)],seg:Math.round((performance.now()-t0)/1000),no200:res.filter(r=>r.st!==200).slice(0,25)};
}; window.__res=null; window.__crawl(400).then(r=>window.__res=r); return location.pathname; })()
