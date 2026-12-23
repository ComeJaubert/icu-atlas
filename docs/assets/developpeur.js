'use strict';
const atlas=window.ATLAS_DATA, dev=window.ATLAS_DEV;
const $=id=>document.getElementById(id);
const escapeHTML=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const norm=value=>String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const labels={liens_candidats_a_examiner:'Couples candidats à examiner',rattachements_sans_interpretation:'Rattachements sans interprétation',publications_a_trier:'Publications à trier',publications_documentation_insuffisante:'Documentation insuffisante',publications_retenues_sans_question:'Publications retenues sans question',strategies_a_evaluer:'Stratégies à évaluer',questions_a_ranger:'Questions à ranger',questions_sans_requete:'Questions sans requête',questions_avec_publications_sans_statut:'Questions avec publications sans maturité',questions_sans_publication:'Questions sans rattachement accepté'};
const publications=Object.values(atlas.publications||{}), relations=new Map(), incoming=new Map(), outgoing=new Map();
for(const r of dev.relations){if(!relations.has(r.publication))relations.set(r.publication,[]);relations.get(r.publication).push(r);}
for(const edge of atlas.citations_publications?.liens||[]){
  if(!outgoing.has(edge.citant))outgoing.set(edge.citant,[]);outgoing.get(edge.citant).push(edge);
  if(!incoming.has(edge.cite))incoming.set(edge.cite,[]);incoming.get(edge.cite).push(edge);
}
const questionLink=id=>{
  const q=dev.questions[id];
  return q?.thematique?`<a href="index.html#//${encodeURIComponent(id)}">${escapeHTML(id)} · ${escapeHTML(q.titre)}</a>`:`${escapeHTML(id)} · ${escapeHTML(q?.titre||'Question inconnue')} <small>(${q?.thematique?'hors carte':'hors carte / à ranger'})</small>`;
};
const publicationLink=id=>`<button type="button" class="lit-link" data-dev-pub="${escapeHTML(id)}">${escapeHTML(id)}</button>`;
const table=(headers,rows)=>`<div class="dev-table-scroll"><table class="t"><thead><tr>${headers.map(h=>`<th scope="col">${escapeHTML(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(cells=>`<tr>${cells.map(c=>`<td>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
let page=0,taskPage=0;
function renderTasks(){
  const key=$('dev-task').value,items=dev.travaux[key]||[],size=30,pages=Math.max(1,Math.ceil(items.length/size));
  taskPage=Math.min(taskPage,pages-1);
  const rows=items.slice(taskPage*size,(taskPage+1)*size).map(id=>{
    if(key.startsWith('questions_')||key==='strategies_a_evaluer')return [questionLink(id)];
    if(key.startsWith('liens_')||key==='rattachements_sans_interpretation'){
      const split=id.lastIndexOf('/');return [publicationLink(id.slice(0,split))+' → '+questionLink(id.slice(split+1))];
    }
    return [publicationLink(id)+' · '+escapeHTML(atlas.publications[id]?.titre||'')];
  });
  $('dev-task-results').innerHTML=`<p>${items.length} élément(s)</p>${rows.length?table(['Élément à traiter'],rows):'<p>Aucun travail dans cette catégorie.</p>'}<nav class="browse-pages" aria-label="Pages des travaux"><button id="task-prev" ${taskPage===0?'disabled':''}>Précédent</button><span>${taskPage+1} / ${pages}</span><button id="task-next" ${taskPage===pages-1?'disabled':''}>Suivant</button></nav>`;
  $('task-prev').onclick=()=>{taskPage--;renderTasks();};$('task-next').onclick=()=>{taskPage++;renderTasks();};
}
function renderPublications(){
  const tokens=norm($('dev-search').value).split(/\s+/).filter(Boolean),status=$('dev-status').value,relation=$('dev-relation').value;
  const rows=publications.filter(p=>tokens.every(t=>norm([p.pub_id,p.titre,p.acronyme,p.premier_auteur,p.pmid,p.doi].join(' ')).includes(t))&&(!status||p.statut_tri===status)&&(!relation||(relation==='with')===relations.has(p.pub_id)));
  const size=25,pages=Math.max(1,Math.ceil(rows.length/size));page=Math.min(page,pages-1);
  $('dev-count').textContent=`${rows.length} publication(s) · nombres de questions distinctes par type de relation`;
  $('dev-results').innerHTML=table(['Publication','Tri','Sources / rattachements / candidatures / bibliographie','Citations sortantes / entrantes'],rows.slice(page*size,(page+1)*size).map(p=>{
    const rr=relations.get(p.pub_id)||[];
    const counts=['source','rattachement','candidature','bibliographie'].map(kind=>new Set(rr.filter(r=>r.nature===kind).map(r=>r.question)).size);
    return [publicationLink(p.pub_id)+'<br>'+escapeHTML(p.titre),escapeHTML(p.statut_tri),counts.join(' / '),`${outgoing.get(p.pub_id)?.length||0} / ${incoming.get(p.pub_id)?.length||0}`];
  }));
  $('dev-pages').innerHTML=`<button id="dev-prev" ${page===0?'disabled':''}>Précédent</button><span>${page+1} / ${pages}</span><button id="dev-next" ${page===pages-1?'disabled':''}>Suivant</button>`;
  $('dev-prev').onclick=()=>{page--;renderPublications();};$('dev-next').onclick=()=>{page++;renderPublications();};
}
function showPublication(id){
  const p=atlas.publications[id],rr=relations.get(id)||[],out=outgoing.get(id)||[],inc=incoming.get(id)||[];
  const group=kind=>rr.filter(r=>r.nature===kind);
  const edges=(title,values,field)=>`<details><summary>${title} (${values.length})</summary>${values.map(e=>`<p>${publicationLink(e[field])} · ${escapeHTML(atlas.publications[e[field]]?.titre||'')}<br><small>Provenance : ${escapeHTML((e.sources||[]).join(', '))}</small></p>`).join('')||'<p>Aucun lien collecté.</p>'}</details>`;
  $('dev-publication').innerHTML=`<article class="sec"><h4>${escapeHTML(id)} · ${escapeHTML(p?.titre||'Notice absente')}</h4><p>${p?.pmid?`<a href="https://pubmed.ncbi.nlm.nih.gov/${encodeURIComponent(p.pmid)}/" target="_blank" rel="noopener">PubMed</a>`:''} ${p?.doi?`<a href="https://doi.org/${encodeURIComponent(p.doi)}" target="_blank" rel="noopener">DOI</a>`:''} ${p?.type==='reco'?`<a href="index.html?reco=${encodeURIComponent(id)}">résumé de la reco</a>`:''}</p>
    ${['source','rattachement','candidature','bibliographie'].map(kind=>`<details><summary>${kind} (${group(kind).length} ligne(s))</summary>${table(['Question','État','Source bibliographique'],group(kind).map(r=>[questionLink(r.question),escapeHTML(r.etat||'—'),r.source?publicationLink(r.source):'—']))}</details>`).join('')}
    ${edges('Références connues : cet article cite',out,'cite')}${edges('Citations connues : cet article est cité par',inc,'citant')}<p>La présence d’une citation ne démontre pas une pertinence clinique. Les références non résolues sont comptées pour la base entière.</p></article>`;
  $('dev-publication').focus();$('dev-publication').scrollIntoView({block:'start',behavior:'smooth'});
}
const attachmentStates={propose:'Proposé',a_reexaminer:'À réexaminer',accepte:'Accepté',rejete:'Rejeté',en_conflit:'En conflit'};
const attachmentColors={propose:'#8bb5ff',a_reexaminer:'#f6be62',accepte:'#57d6aa',rejete:'#ac9aa3',en_conflit:'#f89b9b'};
const attachmentCandidates=dev.relations.filter(r=>r.nature==='candidature');
let attachmentPage=0,attachmentSelection=null;
function attachmentRows(){
  const tokens=norm($('attach-search').value).split(/\s+/).filter(Boolean),state=$('attach-state').value;
  return attachmentCandidates.filter(r=>{
    const p=atlas.publications[r.publication],q=dev.questions[r.question];
    return (!state||(state==='pending'?['propose','a_reexaminer'].includes(r.etat):r.etat===state)) &&
      tokens.every(t=>norm([r.publication,r.question,p?.titre,p?.doi,p?.pmid,q?.titre].join(' ')).includes(t));
  }).sort((a,b)=>(Number(b.score)||0)-(Number(a.score)||0)||a.publication.localeCompare(b.publication)||a.question.localeCompare(b.question));
}
function attachmentLines(text,max=42,limit=3){
  const words=String(text||'').split(/\s+/),lines=[];let line='';
  for(const word of words){if(line&&line.length+word.length+1>max){lines.push(line);line=word;}else line+=(line?' ':'')+word;}
  if(line)lines.push(line);
  if(lines.length>limit){lines.length=limit;lines[limit-1]+='…';}
  return lines;
}
function renderAttachments(){
  const rows=attachmentRows(),size=12,pages=Math.max(1,Math.ceil(rows.length/size));
  attachmentPage=Math.min(attachmentPage,pages-1);
  const visible=rows.slice(attachmentPage*size,(attachmentPage+1)*size);
  const pubs=[...new Set(visible.map(r=>r.publication))],questions=[...new Set(visible.map(r=>r.question))];
  const height=80+Math.max(pubs.length,questions.length)*100;
  const y=(ids,id)=>85+ids.indexOf(id)*100;
  $('attach-count').textContent=`${rows.length} proposition(s) · ${visible.length} affichée(s) · ${pubs.length} publication(s) et ${questions.length} question(s) sur cette page. Tri par score de présélection décroissant ; ce score n’est pas une probabilité de pertinence.`;
  const nodes=(ids,kind,x)=>ids.map((id,index)=>{
    const title=kind==='publication'?atlas.publications[id]?.titre:dev.questions[id]?.titre;
    const lines=attachmentLines(title);
    return `<g class="attach-node" role="button" tabindex="0" data-attach-kind="${kind}" data-attach-id="${escapeHTML(id)}" aria-label="${escapeHTML(id+' · '+title)}"><title>${escapeHTML(id+' · '+title)}</title><rect x="${x}" y="${y(ids,id)-36}" width="340" height="88" rx="10"/><text x="${x+12}" y="${y(ids,id)-17}" class="attach-id">${escapeHTML(id)}</text>${lines.map((line,i)=>`<text x="${x+12}" y="${y(ids,id)+3+i*16}">${escapeHTML(line)}</text>`).join('')}</g>`;
  }).join('');
  const edges=visible.map(r=>{
    const index=attachmentCandidates.indexOf(r),from=y(pubs,r.publication),to=y(questions,r.question),color=attachmentColors[r.etat]||'#8bb5ff';
    return `<g class="attach-edge${attachmentSelection===index?' is-selected':''}" role="button" tabindex="0" data-attach-edge="${index}" aria-label="${escapeHTML(r.publication+' → '+r.question+' · '+(attachmentStates[r.etat]||r.etat))}"><title>${escapeHTML(r.publication+' → '+r.question+' · '+r.etat)}</title><path class="attach-edge-hit" d="M 360 ${from} C 460 ${from}, 520 ${to}, 620 ${to}"/><path class="attach-edge-line" style="stroke:${color}" d="M 360 ${from} C 460 ${from}, 520 ${to}, 620 ${to}"/><text x="490" y="${(from+to)/2-8}" text-anchor="middle" style="fill:${color}">${escapeHTML(attachmentStates[r.etat]||r.etat)} · ${escapeHTML(r.score||'—')}</text></g>`;
  }).join('');
  $('attach-graph').innerHTML=visible.length?`<svg viewBox="0 0 980 ${height}" role="group" aria-label="Graphe des propositions : publications à gauche, questions à droite"><text x="20" y="24" class="attach-heading">PUBLICATIONS</text><text x="620" y="24" class="attach-heading">QUESTIONS</text>${edges}${nodes(pubs,'publication',20)}${nodes(questions,'question',620)}</svg>`:'<p>Aucune proposition pour ces filtres.</p>';
  $('attach-pages').innerHTML=`<button id="attach-prev" ${attachmentPage===0?'disabled':''}>Précédent</button><span>${attachmentPage+1} / ${pages}</span><button id="attach-next" ${attachmentPage===pages-1?'disabled':''}>Suivant</button>`;
  $('attach-prev').onclick=()=>{attachmentPage--;renderAttachments();};$('attach-next').onclick=()=>{attachmentPage++;renderAttachments();};
  const activate=el=>{
    const index=el.dataset.attachEdge;
    attachmentSelection=index!==undefined?Number(index):null;
    const chosen=index!==undefined?[attachmentCandidates[Number(index)]]:rows.filter(r=>r[el.dataset.attachKind]===el.dataset.attachId);
    showAttachments(chosen);renderAttachments();
  };
  $('attach-graph').querySelectorAll('[data-attach-edge],[data-attach-kind]').forEach(el=>{
    el.onclick=()=>activate(el);
    el.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();activate(el);}};
  });
}
function showAttachments(rows){
  $('attach-detail').innerHTML=`<h4>${rows.length} proposition(s) sélectionnée(s)</h4>${rows.map(r=>`<article class="attachment-detail"><p>${publicationLink(r.publication)} → ${questionLink(r.question)}</p><p><b>${escapeHTML(attachmentStates[r.etat]||r.etat)}</b> · Score de présélection : ${escapeHTML(r.score||'non renseigné')}</p><p>${escapeHTML(atlas.publications[r.publication]?.titre||'')}</p><p><b>Justification de la proposition</b><br>${escapeHTML(r.justification||'Non documentée')}</p>${r.decision_motif?`<p><b>Motif de la décision</b><br>${escapeHTML(r.decision_motif)}</p>`:''}<small>Proposée le ${escapeHTML(r.date_proposition||'date inconnue')}${r.date_decision?' · décision le '+escapeHTML(r.date_decision):''}</small></article>`).join('')}`;
  $('attach-detail').focus();
}
$('attach-state').innerHTML+= [...new Set(attachmentCandidates.map(r=>r.etat))].sort().map(state=>`<option value="${escapeHTML(state)}">${escapeHTML(attachmentStates[state]||state)}</option>`).join('');
for(const id of ['attach-search','attach-state'])$(id).addEventListener(id==='attach-search'?'input':'change',()=>{
  attachmentPage=0;attachmentSelection=null;$('attach-detail').innerHTML='';renderAttachments();
});
renderAttachments();
$('dev-date').textContent=`Données du ${atlas.genere_le}`;
const graph=atlas.citations_publications;
$('dev-kpis').innerHTML=[[publications.length,'Publications'],[Object.keys(dev.questions).length,'Questions (tous états)'],[dev.relations.length,'Lignes de relations publication–question'],[graph?.liens?.length||0,'Citations orientées connues'],[graph?.references_non_resolues||0,'Références non résolues']].map(([n,label])=>`<div class="kpi"><b>${n.toLocaleString('fr-FR')}</b><span>${escapeHTML(label)}</span></div>`).join('');
$('dev-pipeline').innerHTML=`<p>En attente : ${dev.file.publications.length} publication(s), ${dev.file.questions.length} question(s), ${(dev.file.sources||[]).length} source(s).</p><p>${Object.keys(dev.traitement).length?Object.entries(dev.traitement).map(([k,v])=>escapeHTML(k)+': '+escapeHTML(v)).join(' · '):'Aucun état de traitement enregistré.'}</p><p>Citations collectées le ${escapeHTML(graph?.date||'date inconnue')}. Couverture : ${escapeHTML(JSON.stringify(graph?.couverture||{}))}</p>`;
$('dev-task').innerHTML=Object.entries(dev.travaux).map(([key,items])=>`<option value="${escapeHTML(key)}">${escapeHTML(labels[key]||key)} (${items.length})</option>`).join('');
$('dev-status').innerHTML+=Object.keys(dev.tri).sort().map(s=>`<option value="${escapeHTML(s)}">${escapeHTML(s)} (${dev.tri[s]})</option>`).join('');
$('dev-table-counts').innerHTML=table(['Table','Lignes'],Object.entries(dev.tables).map(([name,n])=>[escapeHTML(name),String(n)]))+table(['Tri des publications','Nombre'],Object.entries(dev.tri).map(([name,n])=>[escapeHTML(name),String(n)]));
$('dev-task').onchange=()=>{taskPage=0;renderTasks();};
for(const id of ['dev-search','dev-status','dev-relation'])$(id).addEventListener(id==='dev-search'?'input':'change',()=>{page=0;renderPublications();});
document.addEventListener('click',e=>{const button=e.target.closest('[data-dev-pub]');if(button)showPublication(button.dataset.devPub);});
renderTasks();renderPublications();
