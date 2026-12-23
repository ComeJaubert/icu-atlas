/* Analyse locale des instantanés CSV générés au build. */
(()=>{
'use strict';
const get=id=>document.getElementById(id);
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const normalize=value=>String(value??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const missing=value=>['','{}','[]','null'].includes(String(value??'').trim());
const numeric=value=>{if(missing(value))return null;const n=Number(String(value).replace(',','.'));return Number.isFinite(n)?n:null;};
const loads=new Map();
function load(src){
  if(!loads.has(src))loads.set(src,new Promise((resolve,reject)=>{
    const script=document.createElement('script');script.src=src;script.onload=resolve;script.onerror=()=>{loads.delete(src);script.remove();reject(new Error('Chargement impossible : '+src));};document.head.appendChild(script);
  }));
  return loads.get(src);
}
let ready=false,initializing=false,dataset=null,page=0,request=0,revision=0;
const selected=()=>get('csv-table').value;
function filteredRows(){
  if(!dataset)return [];
  const tokens=normalize(get('csv-search').value).split(/\s+/).filter(Boolean),column=get('csv-column').value,presence=get('csv-presence').value,value=get('csv-value').value;
  return dataset.lignes.filter(r=>tokens.every(t=>normalize(Object.values(r).join(' ')).includes(t))&&
    (!presence||(presence==='missing'?missing(r[column]):presence==='present'?!missing(r[column]):String(r[column])===value)));
}
function profile(columns,rows){
  return columns.map(name=>{
    const present=rows.filter(r=>!missing(r[name])).length;
    return {name,present,missing:rows.length-present};
  });
}
window.AtlasAnalytics={missing,numeric,profile,filteredRows};
const layout={paper_bgcolor:'#182230',plot_bgcolor:'#182230',font:{color:'#dce5f1',size:12},margin:{l:145,r:20,t:20,b:80},legend:{orientation:'h',y:-0.15},autosize:true};
const config={responsive:true,displaylogo:false,modeBarButtonsToRemove:['sendDataToCloud'],toImageButtonOptions:{format:'png',filename:'icu-atlas-analyse'}};
const table=(headers,rows)=>`<div class="dev-table-scroll"><table class="t"><thead><tr>${headers.map(h=>`<th scope="col">${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
function populateValues(){
  const column=get('csv-column').value;
  const values=[...new Set(dataset.lignes.map(r=>r[column]).filter(v=>!missing(v)))].sort((a,b)=>a.localeCompare(b,'fr',{numeric:true}));
  get('csv-value').innerHTML=values.map(v=>`<option value="${esc(v)}">${esc(v.length>100?v.slice(0,100)+'…':v)}</option>`).join('');
  get('csv-value').disabled=get('csv-presence').value!=='value';
}
async function chooseTable(){
  const current=++request,name=selected();get('analytics-status').textContent='Chargement de '+name+'…';
  try{
    await load('data/analyses/'+encodeURIComponent(name)+'.js');if(current!==request)return;
    dataset=window.ATLAS_TABLES[name];page=0;
    get('csv-search').value='';get('csv-presence').value='';get('csv-chart-type').value='bar';
    get('csv-column').innerHTML=dataset.champs.map(c=>`<option value="${esc(c)}">${esc(c)}</option>`).join('');
    const defaultColumn=dataset.champs.includes('statut_tri')?'statut_tri':dataset.champs.includes('etat')?'etat':dataset.champs[0];
    get('csv-column').value=defaultColumn;get('csv-description').textContent=dataset.description;populateValues();await render();
  }catch(error){get('analytics-status').textContent=error.message;}
}
function renderRows(rows){
  const size=25,pages=Math.max(1,Math.ceil(rows.length/size));page=Math.min(page,pages-1);
  get('csv-count').textContent=`${rows.length} ligne(s) sur ${dataset.lignes.length} · page ${page+1} / ${pages}`;
  get('csv-rows').innerHTML=table(dataset.champs,rows.slice(page*size,(page+1)*size).map(r=>dataset.champs.map(c=>{
    const value=r[c];
    return missing(value)?'<span class="analytics-missing">Manquant</span>':value.length>160?`<details><summary>${esc(value.slice(0,120))}…</summary><div class="analytics-cell-full">${esc(value)}</div></details>`:esc(value);
  })));
  get('csv-pages').innerHTML=`<button id="csv-prev" ${page===0?'disabled':''}>Précédent</button><span>${page+1} / ${pages}</span><button id="csv-next" ${page===pages-1?'disabled':''}>Suivant</button>`;
  get('csv-prev').onclick=()=>{page--;renderRows(rows);};get('csv-next').onclick=()=>{page++;renderRows(rows);};
}
async function render(){
  if(!dataset)return;
  const version=++revision,rows=filteredRows(),columns=dataset.champs,column=get('csv-column').value,counts=profile(columns,rows);
  const cells=rows.length*columns.length,present=counts.reduce((n,c)=>n+c.present,0);
  get('csv-kpis').innerHTML=[[rows.length,'Lignes filtrées'],[columns.length,'Colonnes'],[cells?Math.round(100*present/cells)+' %':'—','Cellules renseignées'],[cells-present,'Cellules manquantes']].map(([n,label])=>`<div class="kpi"><b>${n}</b><span>${label}</span></div>`).join('');
  get('csv-profile').innerHTML=table(['Colonne','Présentes','Manquantes','Complétude','Schéma / description'],counts.map(c=>{
    const meta=dataset.profil.colonnes.find(m=>m.nom===c.name);
    return [`<button type="button" class="lit-link" data-csv-column="${esc(c.name)}">${esc(c.name)}</button>`,String(c.present),String(c.missing),rows.length?Math.round(100*c.present/rows.length)+' %':'—',esc((meta.obligatoire?'Obligatoire dans le schéma. ':'')+meta.description)];
  }));
  get('csv-profile').querySelectorAll('[data-csv-column]').forEach(button=>button.onclick=()=>{get('csv-column').value=button.dataset.csvColumn;get('csv-presence').value='';page=0;populateValues();render();});
  renderRows(rows);
  const ordered=[...counts].sort((a,b)=>b.missing-a.missing||a.name.localeCompare(b.name));
  const y=ordered.map(c=>esc(c.name));
  const completePlot=get('csv-completeness'),distribution=get('csv-distribution');
  const bars=[{type:'bar',orientation:'h',name:'Présentes',y,x:ordered.map(c=>c.present),customdata:ordered.map(c=>c.name),marker:{color:'#57d6aa'}},
    {type:'bar',orientation:'h',name:'Manquantes',y,x:ordered.map(c=>c.missing),customdata:ordered.map(c=>c.name),marker:{color:'#f6be62'}}];
  const frequency=new Map();rows.forEach(r=>{const v=missing(r[column])?'(manquant)':r[column];frequency.set(v,(frequency.get(v)||0)+1);});
  const categories=[...frequency].sort((a,b)=>b[1]-a[1]);
  let traces,chartLayout;
  if(get('csv-chart-type').value==='histogram'){
    const numbers=rows.map(r=>numeric(r[column])).filter(v=>v!==null);
    traces=[{type:'histogram',x:numbers,marker:{color:'#8bb5ff'},name:esc(column)}];
    chartLayout={...layout,height:420,margin:{l:65,r:15,t:40,b:90},title:{text:`${numbers.length} valeur(s) numérique(s) sur ${rows.length}`},xaxis:{title:{text:esc(column)}},yaxis:{title:{text:'Lignes'}}};
  }else{
    const top=categories.slice(0,20);
    traces=[{type:'bar',orientation:'h',y:top.map(([v])=>esc(v.length>70?v.slice(0,70)+'…':v)),x:top.map(([,n])=>n),customdata:top.map(([v])=>v),marker:{color:'#8bb5ff'}}];
    chartLayout={...layout,height:Math.max(300,top.length*27+110),margin:{l:170,r:15,t:40,b:60},title:{text:categories.length>20?`20 valeurs sur ${categories.length} distinctes`:'Toutes les valeurs'},yaxis:{autorange:'reversed',automargin:true},xaxis:{title:{text:'Lignes'}}};
  }
  await Promise.all([window.Plotly.react(completePlot,bars,{...layout,barmode:'stack',height:Math.max(330,columns.length*25+110),yaxis:{autorange:'reversed',automargin:true},xaxis:{title:{text:'Cellules / lignes'}}},config),window.Plotly.react(distribution,traces,chartLayout,config)]);
  if(version!==revision)return;
  completePlot.removeAllListeners('plotly_click');completePlot.on('plotly_click',event=>{
    const point=event.points[0];get('csv-column').value=point.customdata;get('csv-presence').value=point.curveNumber===1?'missing':'present';page=0;populateValues();render();
  });
  distribution.removeAllListeners('plotly_click');distribution.on('plotly_click',event=>{
    if(get('csv-chart-type').value!=='bar')return;
    const value=event.points[0].customdata;
    get('csv-presence').value=value==='(manquant)'?'missing':'value';get('csv-value').value=value;get('csv-value').disabled=value==='(manquant)';page=0;render();
  });
  get('analytics-status').textContent=`Analyse de ${selected()} · ${dataset.lignes.length} ligne(s) dans le dernier build. Les graphiques et profils portent sur les lignes filtrées. Un taux de remplissage n’est pas une mesure de qualité scientifique.`;
}
function exportRows(){
  const quote=value=>{
    let text=String(value??'');if(/^[=+@\-\t\r]/.test(text))text="'"+text;
    return '"'+text.replace(/"/g,'""')+'"';
  };
  const csv='\ufeff'+[dataset.champs,...filteredRows().map(r=>dataset.champs.map(c=>r[c]))].map(row=>row.map(quote).join(';')).join('\r\n');
  const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'})),a=document.createElement('a');a.href=url;a.download=selected()+'-filtre.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
get('csv-analytics').addEventListener('toggle',async()=>{
  if(!get('csv-analytics').open||ready||initializing)return;initializing=true;get('analytics-status').textContent='Chargement des profils et de Plotly…';
  try{
    await Promise.all([load('data/analyses/profils.js'),load('assets/vendor/plotly-basic-4.1.1.min.js')]);
    get('csv-table').innerHTML=Object.entries(window.ATLAS_PROFILES).map(([name,data])=>`<option value="${esc(name)}">${esc(name)} (${data.lignes} lignes)</option>`).join('');
    get('csv-table').value='couverture_publications';get('analytics-tools').hidden=false;
    const summaries=Object.entries(window.ATLAS_PROFILES).filter(([name])=>name!=='couverture_publications');
    const fractions=summaries.map(([,data])=>{const total=data.lignes*data.colonnes.length;return total?100*data.colonnes.reduce((n,c)=>n+c.presents,0)/total:0;});
    await window.Plotly.newPlot(get('csv-overview'),[
      {type:'bar',orientation:'h',name:'Renseignées (%)',y:summaries.map(([name])=>name),x:fractions,customdata:summaries.map(([name])=>name),marker:{color:'#57d6aa'}},
      {type:'bar',orientation:'h',name:'Manquantes (%)',y:summaries.map(([name])=>name),x:summaries.map(([,data],i)=>data.lignes?100-fractions[i]:0),customdata:summaries.map(([name])=>name),marker:{color:'#f6be62'}}
    ],{...layout,barmode:'stack',height:520,xaxis:{range:[0,100],title:{text:'% des cellules de la table'}},yaxis:{autorange:'reversed',automargin:true}},config);
    get('csv-overview').on('plotly_click',event=>{get('csv-table').value=event.points[0].customdata;chooseTable();});
    await chooseTable();ready=true;
  }catch(error){get('analytics-status').textContent=error.message+' Fermez puis rouvrez le panneau pour réessayer.';}
  finally{initializing=false;}
});
get('csv-table').onchange=chooseTable;
get('csv-column').onchange=()=>{get('csv-presence').value='';page=0;populateValues();render();};
for(const id of ['csv-search','csv-presence','csv-value','csv-chart-type'])get(id).addEventListener(id==='csv-search'?'input':'change',()=>{page=0;get('csv-value').disabled=get('csv-presence').value!=='value';render();});
get('csv-reset').onclick=()=>{get('csv-search').value='';get('csv-presence').value='';page=0;populateValues();render();};
get('csv-export').onclick=exportRows;
})();
