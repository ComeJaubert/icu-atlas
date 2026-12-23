/* Consultation d'une question. Une sélection commune relie frise, citations et fiches.
   Les visualisations utilisent les données collectées ; elles ne produisent aucun jugement clinique. */
const QUESTION_UI = new Map();
const PUBLICATION_TYPES = [
  {key:'physio',label:'Physiologie',color:'#b39afa'},
  {key:'obs',label:'Observationnel',color:'#65c8ec'},
  {key:'essai',label:'Essais',color:'#78a8ff'},
  {key:'revue',label:'Revues',color:'#eab96b'},
  {key:'reco',label:'Recommandations',color:'#6dd4b1'},
  {key:'essai_en_cours',label:'Registre',color:'#ed9ccd'},
  {key:'non_classe',label:'Type à préciser',color:'#a3aab9'}
];
const PUBLICATION_STATES = {non_evalue:'Non évaluée',propose:'Candidate',a_reexaminer:'À réévaluer',
  accepte:'Rattachement accepté',a_evaluer:'Acceptée · interprétation à compléter',interprete:'Résultats interprétés',
  en_conflit:'Pertinence indéterminée',rejete:'Non retenue pour cette question',externe:'Hors du corpus de la question'};
const FACT_LABELS = {population:'Population',intervention:'Intervention',comparateur:'Comparateur',exposition:'Exposition',
  critere_principal:'Critère principal',randomise:'Randomisé',pilote:'Essai pilote',plan:'Plan',hypothese:'Hypothèse',
  aveugle:'Insu',n:'Effectif randomisé',n_prevu:'Effectif prévu',nb_patients:'Nombre de patients',nb_centres:'Centres',
  pays:'Pays',resultat:'Résultat codé du critère principal',taux_intervention:'Résultat du bras intervention',
  taux_controle:'Résultat du bras contrôle',effet_type:'Mesure d’effet',effet:'Estimation',ic95_bas:'IC 95 % · borne basse',
  ic95_haut:'IC 95 % · borne haute',p:'Valeur p',risque_biais:'Risque de biais',type_revue:'Type de revue',
  nb_etudes:'Nombre d’études',i2:'Hétérogénéité I²',certitude_grade:'Certitude publiée',amstar2:'AMSTAR 2',
  societe:'Société',force:'Force publiée',origine:'Origine',statut_registre:'Statut du registre',fin_prevue:'Fin prévue',
  modele:'Modèle',prospectif:'Prospectif',ajustement:'Ajustement',arret_precoce:'Arrêt précoce',
  date_fin_recherche:'Fin de recherche',etudes_incluses:'Études incluses',fragility_index:'Indice de fragilité'};

function publicationType(p){ return PUBLICATION_TYPES.find(t=>t.key===p.type)||PUBLICATION_TYPES.at(-1); }
function publicationYear(p){ const n=Number(p.annee); return Number.isInteger(n)&&n>=1500&&n<=2200?n:null; }
function publicationName(p){ return p.acronyme||[p.premier_auteur,p.annee].filter(Boolean).join(' ')||p.pub_id; }
function publicationEvaluated(p){ return ['accepte','a_evaluer','interprete','en_conflit'].includes(p.etat); }
function publicationColor(p){ return p.etat==='rejete'?'#777f90':p.pertinence==='directe'?'#57d6aa':p.pertinence==='indirecte'?'#f6be62':'#78a8ff'; }
function corpusPublications(q){
  return (q.corpus||[]).map(r=>({...((D.publications||{})[r.pub_id]||{pub_id:r.pub_id,titre:r.pub_id,type:'non_classe'}),...r}));
}
function questionUI(q){
  if(!QUESTION_UI.has(q.id)){
    const pubs=corpusPublications(q);
    const first=pubs.find(p=>['accepte','a_evaluer','interprete'].includes(p.etat))||pubs.find(p=>p.source_question);
    QUESTION_UI.set(q.id,{tab:'frise',scope:'corpus',type:'tous',from:'',to:'',pub:first?.pub_id||null,
      neighbors:false,direction:'les_deux',graphPage:0,listPage:0,edge:null,wide:false});
  }
  return QUESTION_UI.get(q.id);
}
function filteredPublications(q){
  const ui=questionUI(q);
  return corpusPublications(q).filter(p=>{
    if(p.etat==='rejete'&&!p.source_question)return false;
    if(ui.scope==='evaluees'&&!p.source_question&&!['accepte','a_evaluer','interprete','en_conflit'].includes(p.etat))return false;
    if(ui.type!=='tous'&&publicationType(p).key!==ui.type)return false;
    const year=publicationYear(p);
    return (!ui.from||(year!==null&&year>=Number(ui.from)))&&(!ui.to||(year!==null&&year<=Number(ui.to)));
  }).sort((a,b)=>(publicationYear(a)??9999)-(publicationYear(b)??9999)||a.pub_id.localeCompare(b.pub_id));
}
function publicationButton(p,label){
  return `<button type="button" class="lit-link" data-lit-pub="${esc(p.pub_id)}">${esc(label||publicationName(p))}</button>`;
}
function publicationSymbol(p,x,y,r=7,muted=false){
  const color=muted?'#9299a5':publicationColor(p),type=publicationType(p);
  const attr=`fill="${color}" stroke="${muted?'#9299a5':type.color}" stroke-width="2"${['propose','non_evalue','a_reexaminer'].includes(p.etat)?' stroke-dasharray="3 2"':''}`;
  if(p.type==='reco')return `<path d="M ${x} ${y-r-2} L ${x+r+2} ${y} L ${x} ${y+r+2} L ${x-r-2} ${y} Z" ${attr}/>`;
  if(p.type==='revue')return `<rect x="${x-r}" y="${y-r}" width="${r*2}" height="${r*2}" rx="2" ${attr}/>`;
  if(p.type==='essai_en_cours')return `<path d="M ${x} ${y-r-2} L ${x+r+2} ${y+r} L ${x-r-2} ${y+r} Z" ${attr}/>`;
  return `<circle cx="${x}" cy="${y}" r="${r}" ${attr}/>`;
}
function publicationNode(p,x,y,ui,r=7,showLabel=true,muted=false){
  const selected=ui.pub===p.pub_id;
  const label=p.acronyme||p.pub_id;
  return `<g class="lit-node${muted?' is-documentary':''}${selected?' is-selected':''}" role="button" tabindex="0" data-lit-pub="${esc(p.pub_id)}" aria-label="${esc(p.titre)} · ${esc(PUBLICATION_STATES[p.etat]||'Citation documentaire')}" aria-pressed="${selected}">
    <title>${esc(p.titre)} · ${esc(p.annee||'Année inconnue')} · ${esc(p.pertinence||PUBLICATION_STATES[p.etat]||'Citation documentaire')}</title>
    <circle class="lit-node-hit" cx="${x}" cy="${y}" r="${Math.max(15,r+7)}"/>
    ${selected?`<circle cx="${x}" cy="${y}" r="${r+6}" fill="none" stroke="#fff" stroke-width="2"/>`:''}
    ${publicationSymbol(p,x,y,r,muted)}${showLabel?`<text${publicationEvaluated(p)?` style="fill:${publicationColor(p)};font-weight:700"`:''} x="${x}" y="${y-r-11}" text-anchor="middle">${esc(label.length>24?label.slice(0,22)+'…':label)}</text>`:''}</g>`;
}

function questionChronology(q,pubs){
  const ui=questionUI(q),dated=pubs.filter(p=>publicationYear(p)!==null),undated=pubs.filter(p=>publicationYear(p)===null);
  if(!dated.length)return `<p class="empty">Aucune publication datée dans cette sélection.</p>${undated.length?`<p>Année non documentée : ${undated.map(p=>publicationButton(p)).join(' · ')}</p>`:''}`;
  const years=dated.map(publicationYear),min=Math.min(...years),max=Math.max(...years),lo=min-1,hi=max+1;
  const X=y=>160+(y-lo)/(hi-lo)*710;
  const lanes=PUBLICATION_TYPES.filter(t=>dated.some(p=>publicationType(p).key===t.key));
  // Reserve a full label interval on each row, including between neighboring years.
  const positions=new Map(),ys=new Map();
  let y=64;
  for(const lane of lanes){
    ys.set(lane.key,y);
    const lanePubs=dated.filter(p=>publicationType(p).key===lane.key);
    let rowOffset=0;
    // Evaluated publications occupy the first rows; documentary references follow.
    for(const evaluated of [true,false]){
      const rows=[];
      for(const p of lanePubs.filter(p=>publicationEvaluated(p)===evaluated).sort((a,b)=>publicationYear(a)-publicationYear(b))){
        const x=X(publicationYear(p)),left=x-96,right=x+96;
        let row=rows.findIndex(end=>end+12<=left);
        if(row<0)row=rows.length;
        rows[row]=right;
        positions.set(p.pub_id,{x,y:y+7+(rowOffset+row)*54});
      }
      rowOffset+=rows.length;
    }
    y+=Math.max(78,rowOffset*54+24);
  }
  const H=y+30,step=max-min<=10?1:max-min<=50?5:max-min<=100?10:25;
  let svg=`<svg class="lit-chart lit-chronology" viewBox="0 0 920 ${H}" role="group" aria-label="Publications par année et type. Sélectionner un symbole pour ouvrir sa fiche.">`;
  for(let year=Math.ceil(lo/step)*step;year<=hi;year+=step){
    svg+=`<line x1="${X(year)}" x2="${X(year)}" y1="25" y2="${H-25}" class="lit-grid"/><text x="${X(year)}" y="16" text-anchor="middle">${year}</text>`;
  }
  for(const lane of lanes)svg+=`<text x="8" y="${ys.get(lane.key)+10}" fill="${lane.color}">${esc(lane.label)}</text><line x1="150" x2="890" y1="${ys.get(lane.key)+7}" y2="${ys.get(lane.key)+7}" class="lit-grid"/>`;
  for(const p of dated){
    const position=positions.get(p.pub_id);
    const n=['essai','obs','physio'].includes(p.type)?Number(p.faits?.n||p.faits?.nb_patients):0;
    const muted=!publicationEvaluated(p);
    const r=muted?4:n>0?6+Math.min(8,Math.sqrt(n)/12):6;
    svg+=publicationNode(p,position.x,position.y,ui,r,true,muted);
  }
  svg+='</svg>';
  return `<div class="lit-chart-scroll">${svg}</div><p class="lit-note">En couleur et en tête de chaque catégorie : publications évaluées pour cette question. En gris et plus petit : références documentaires ou publications en attente d’évaluation. Année de publication · pour les publications évaluées, taille indicative de l’effectif (échelle en racine carrée) lorsqu’il est renseigné pour une étude primaire ; taille fixe sinon. Un symbole ne représente pas un niveau de preuve.</p>${undated.length?`<p>Sans année documentée (${undated.length}) : ${undated.map(p=>publicationButton(p)).join(' · ')}</p>`:''}`;
}

function citationModel(q,pubs){
  const ui=questionUI(q),catalog=D.publications||{},all=D.citations_publications?.liens||[];
  const core=new Map(pubs.map(p=>[p.pub_id,p]));
  const chosen=ui.pub&&catalog[ui.pub]?({...catalog[ui.pub],etat:'externe'}):null;
  const nodes=new Map(core);
  if(ui.neighbors&&chosen&&!nodes.has(chosen.pub_id))nodes.set(chosen.pub_id,chosen);
  if(ui.neighbors&&ui.pub){
    for(const e of all){
      const targets=[];
      if(e.citant===ui.pub&&ui.direction!=='citants')targets.push(e.cite);
      if(e.cite===ui.pub&&ui.direction!=='references')targets.push(e.citant);
      for(const id of targets)if(catalog[id]&&!nodes.has(id))nodes.set(id,{...catalog[id],etat:'externe'});
    }
  }
  const ordered=[...nodes.values()].sort((a,b)=>(core.has(b.pub_id)?1:0)-(core.has(a.pub_id)?1:0)||a.pub_id.localeCompare(b.pub_id));
  const focus=nodes.get(ui.pub),others=ordered.filter(p=>p.pub_id!==focus?.pub_id),size=focus?24:25;
  const pages=Math.max(1,Math.ceil(others.length/size));ui.graphPage=Math.min(ui.graphPage,pages-1);
  const shown=[...(focus?[focus]:[]),...others.slice(ui.graphPage*size,(ui.graphPage+1)*size)];
  const shownIds=new Set(shown.map(p=>p.pub_id));
  const edges=all.map((e,index)=>({...e,index})).filter(e=>shownIds.has(e.citant)&&shownIds.has(e.cite));
  return {nodes:shown,edges,total:nodes.size,pages,page:ui.graphPage,core:core.size};
}
function questionCitations(q,pubs){
  const ui=questionUI(q),graph=citationModel(q,pubs),data=D.citations_publications;
  const controls=`<div class="lit-controls"><label><input type="checkbox" data-lit-neighbors ${ui.neighbors?'checked':''}> Explorer les voisins de la publication sélectionnée</label><label>Voisins à ajouter <select data-lit-direction ${ui.neighbors?'':'disabled'}><option value="les_deux" ${ui.direction==='les_deux'?'selected':''}>Références et articles citants</option><option value="references" ${ui.direction==='references'?'selected':''}>Références citées</option><option value="citants" ${ui.direction==='citants'?'selected':''}>Articles qui la citent</option></select></label></div>`;
  if(!data)return controls+'<p class="empty">Aucun graphe de citations collecté. La présence d’une publication dans le corpus ne documente pas ses références.</p>';
  if(!graph.nodes.length)return controls+'<p class="empty">Aucune publication dans cette sélection.</p>';
  const positions=new Map(),center=graph.nodes.find(p=>p.pub_id===ui.pub);
  const others=graph.nodes.filter(p=>p!==center);
  if(center)positions.set(center.pub_id,{x:460,y:310});
  others.forEach((p,i)=>{
    const ring=i<10?0:1,start=ring===0?0:10,n=Math.min(ring===0?10:15,others.length-start);
    const a=-Math.PI/2+2*Math.PI*(i-start)/n;
    positions.set(p.pub_id,{x:460+Math.cos(a)*(ring?350:175),y:310+Math.sin(a)*(ring?250:135)});
  });
  let svg='<svg class="lit-chart lit-graph" viewBox="0 0 920 620" role="group" aria-label="Graphe orienté des citations documentées. Flèches du document citant vers le document cité."><defs><marker id="lit-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#8a9cb6"/></marker></defs>';
  for(const e of graph.edges){
    const a=positions.get(e.citant),b=positions.get(e.cite),dx=b.x-a.x,dy=b.y-a.y,length=Math.hypot(dx,dy)||1;
    const path=`M ${a.x+dx/length*17} ${a.y+dy/length*17} Q ${(a.x+b.x)/2-dy*.09} ${(a.y+b.y)/2+dx*.09} ${b.x-dx/length*18} ${b.y-dy/length*18}`;
    svg+=`<g class="lit-edge${ui.edge===e.index?' is-selected':''}" role="button" tabindex="0" data-lit-edge="${e.index}" aria-label="${esc(e.citant)} cite ${esc(e.cite)}"><title>${esc(e.citant)} → ${esc(e.cite)}</title><path d="${path}" class="lit-edge-hit"/><path d="${path}" class="lit-edge-line" marker-end="url(#lit-arrow)"/></g>`;
  }
  for(const p of graph.nodes){const pos=positions.get(p.pub_id);svg+=publicationNode(p,pos.x,pos.y,ui,9,true);}
  svg+='</svg>';
  const edge=graph.edges.find(e=>e.index===ui.edge);
  const proof=edge?`<aside class="lit-edge-proof"><b>${publicationButton(D.publications[edge.citant])} cite ${publicationButton(D.publications[edge.cite])}</b><p>Sources : ${esc(edge.sources?.join(', ')||'non précisées')}</p>${(edge.preuves||[]).map(p=>p.texte?`<blockquote>${esc(p.texte)}</blockquote>`:p.passages?.length?sourcePassages(p.passages):p.question_id?`<p>Citation contextualisée pour ${esc(p.question_id)}.</p>`:'').join('')}<small>Une citation ne démontre ni soutien, ni contradiction, ni inclusion dans une méta-analyse.</small></aside>`:'';
  return `${controls}<p class="lit-note">Flèche : document citant → document cité. ${graph.nodes.length}/${graph.total} publications affichées · ${graph.edges.length} lien(s) entre ces publications.${ui.neighbors?' Les voisins supplémentaires restent hors du corpus clinique de la question.':''}</p><div class="lit-chart-scroll">${svg}</div>${graph.pages>1?`<div class="lit-pagination"><button type="button" data-lit-graph-page="${graph.page-1}" ${graph.page===0?'disabled':''}>Précédent</button><span>Page ${graph.page+1}/${graph.pages} · publication sélectionnée conservée</span><button type="button" data-lit-graph-page="${graph.page+1}" ${graph.page===graph.pages-1?'disabled':''}>Suivant</button></div>`:''}${!graph.edges.length?'<p>Aucun lien documenté entre les publications affichées. Cela ne signifie pas qu’aucune citation n’existe.</p>':''}${proof}<details><summary>Couverture du graphe</summary><p>Collecte : ${esc(data.date)}. ${esc(data.couverture)}</p><p>${esc(data.references_non_resolues)} références non résolues dans la base entière. La collecte des articles citants n’est pas exhaustive.</p><p>Les liens affichés relient des publications identifiées dans la base. Les cibles non résolues ou absentes de la base ne sont pas représentées.</p></details>`;
}

function questionPublicationList(q,pubs){
  const ui=questionUI(q),size=20,pages=Math.max(1,Math.ceil(pubs.length/size));
  ui.listPage=Math.min(ui.listPage,pages-1);
  const shown=pubs.slice(ui.listPage*size,(ui.listPage+1)*size);
  return shown.length?`<div class="lit-table-scroll"><table class="t"><thead><tr><th>Publication</th><th>Année / type</th><th>État pour la question</th></tr></thead><tbody>${shown.map(p=>`<tr class="${ui.pub===p.pub_id?'is-selected':''}"><td>${publicationButton(p)}<small>${esc(p.titre)}<br>${esc(p.revue||'Revue non renseignée')}</small></td><td>${esc(p.annee||'Non datée')}<br>${esc(publicationType(p).label)}</td><td>${esc(PUBLICATION_STATES[p.etat]||p.etat)}${p.source_question?'<br>Origine de la question':''}${p.pertinence?'<br>Portée : '+esc(p.pertinence):''}</td></tr>`).join('')}</tbody></table></div>${pages>1?`<div class="lit-pagination"><button type="button" data-lit-list-page="${ui.listPage-1}" ${ui.listPage===0?'disabled':''}>Précédent</button><span>Page ${ui.listPage+1}/${pages} · ${pubs.length} publications</span><button type="button" data-lit-list-page="${ui.listPage+1}" ${ui.listPage===pages-1?'disabled':''}>Suivant</button></div>`:''}`:'<p class="empty">Aucune publication dans cette sélection.</p>';
}

function questionPublicationCard(q){
  const ui=questionUI(q),p=(D.publications||{})[ui.pub];
  if(!p)return '<aside class="lit-publication"><h4>Fiche de publication</h4><p>Sélectionner une publication dans la frise, le graphe ou la liste.</p></aside>';
  const relation=corpusPublications(q).find(r=>r.pub_id===p.pub_id),facts=p.faits||{},synth=q.dossier?.synthese;
  const hasFacts=Object.entries(facts).some(([k,v])=>k!=='pub_id'&&v);
  const claims=synth?.actualisee?synth.constats.filter(c=>c.preuves.some(proof=>synth.parties[proof.partie].pub_id===p.pub_id)):[];
  const recommendations=(q.recommandations_documentaires||[]).filter(r=>r.pub_id===p.pub_id);
  const access=q.dossier?.acces?.find(a=>a.pub_id===p.pub_id);
  const metrics=D.bibliometrie_publications?.[p.pub_id];
  return `<aside class="lit-publication" data-publication-card aria-label="Fiche de la publication sélectionnée"><div class="lit-eyebrow">Publication sélectionnée · ${esc(p.pub_id)}</div><h4>${esc(p.titre)}</h4><p>${esc([p.revue,p.annee].filter(Boolean).join(' · '))} · ${esc(publicationType(p).label)}</p>
    <div class="lit-badges"><span class="pill">${esc(PUBLICATION_STATES[relation?.etat||'externe'])}</span>${relation?.pertinence?`<span class="pill">Portée ${esc(relation.pertinence)}</span>`:''}${relation?.source_question?'<span class="pill">Origine de la question</span>':''}${relation?.cite_dans_source?'<span class="pill">Citée dans l’argumentaire source</span>':''}</div>
    ${relation?.justification?`<p>${esc(relation.justification)}</p>`:''}${!relation?'<p>Cette publication est reliée par citation ; sa pertinence clinique pour cette question n’est pas établie.</p>':''}
    <p class="lit-links">${p.pmid?`<a href="https://pubmed.ncbi.nlm.nih.gov/${encodeURIComponent(p.pmid)}/" target="_blank" rel="noopener noreferrer">PubMed ↗</a>`:''}${p.doi?`<a href="https://doi.org/${encodeURIComponent(p.doi)}" target="_blank" rel="noopener noreferrer">DOI ↗</a>`:''}${recommendationLink(p)}${p.nct?`<a href="https://clinicaltrials.gov/study/${encodeURIComponent(p.nct)}" target="_blank" rel="noopener noreferrer">Registre ↗</a>`:''}</p>
    ${p.editions?.length>1?`<details><summary>Publications dans ${p.editions.length} revues · dossier commun</summary>${p.editions.map(e=>`<p>${esc(e.revue)} · ${publicationLink(e,'Consulter cette édition ↗')}</p>`).join('')}</details>`:''}
    ${recommendations.length?`<h5>${p.type==='reco'?'Contenu de la recommandation':'Énoncé source'}</h5>${recommendations.map(r=>`<blockquote>${esc(r.texte)}</blockquote>`).join('')}`:''}
    <details ${p.type!=='reco'&&hasFacts?'open':''}><summary>${hasFacts?'Protocole et caractéristiques disponibles':'Caractéristiques structurées à compléter'}</summary><dl class="pico">${['population','intervention','comparateur','critere_principal'].map((key,i)=>`<dt>${['P','I','C','O'][i]}</dt><dd>${esc(facts[key]||(key==='intervention'?facts.exposition:'')||'Non documenté dans la fiche structurée')}</dd>`).join('')}</dl>${Object.entries(facts).filter(([k,v])=>k!=='pub_id'&&!['population','intervention','comparateur','critere_principal'].includes(k)&&v).map(([k,v])=>`<p><b>${esc(FACT_LABELS[k]||k)}</b> : ${esc(v)}</p>`).join('')}<small>Un champ vide ne permet pas de déduire une caractéristique de l’étude.</small></details>
    ${claims.length?`<h5>Constats de synthèse mentionnant cette publication</h5>${claims.map(c=>`<p><b>${esc({protocole:'Protocole',resultat:'Résultat',recommandation:'Recommandation',applicabilite:'Applicabilité'}[c.nature])}</b> · ${esc(c.texte)}</p><details><summary>Passages justificatifs</summary>${c.preuves.map(proof=>`<p>${esc(synth.parties[proof.partie].pub_id)}</p><blockquote>${esc(proof.extrait)}</blockquote>`).join('')}</details>`).join('')}`:'<p>Aucun constat de synthèse actuel n’est documenté pour cette publication.</p>'}
    <details><summary>Documentation et bibliométrie</summary><p>Tri : ${esc(p.statut_tri||'non renseigné')}. Identité : ${p.verifie==='oui'?'vérifiée':'à vérifier'}.</p>${access?`<p>${esc(access.etat)} · ${access.sections_retenues} section(s) retenue(s).</p>`:'<p>Accès au texte intégral non documenté pour ce dossier.</p>'}${metrics?`<p>Mesures du ${esc(metrics.date_maj)} · citations : ${esc(metrics.citations||'non renseignées')} · percentile : ${esc(metrics.percentile||'non renseigné')}. Ces indicateurs ne mesurent pas la qualité méthodologique.</p>`:'<p>Indicateurs bibliométriques non collectés.</p>'}</details></aside>`;
}

function questionRecommendations(q){
  const rows=q.recommandations_documentaires||[],ui=questionUI(q);
  const force={forte:'Forte',faible:'Faible',avis_experts:'Avis d’experts',pas_de_reco:'Pas de recommandation'};
  const grade={elevee:'Élevée',moderee:'Modérée',faible:'Faible',tres_faible:'Très faible'};
  const positions={pour:'Pour',contre:'Contre',pas_de_recommandation:'Absence de recommandation',non_precisee:'Position non extraite'};
  return `<section class="sec lit-recommendations"><h4>Recommandations et énoncés sources</h4>${rows.length?`<div class="lit-recommendation-grid">${rows.map(r=>{const pub=D.publications?.[r.pub_id]||{pub_id:r.pub_id};return `<article class="lit-recommendation${ui.pub===r.pub_id?' is-selected':''}" data-lit-ref="${esc(r.pub_id)}"><div class="lit-eyebrow">${esc(r.origine)}</div><h5>${publicationButton(pub)} <span>${esc(pub.annee||'')}</span></h5><div class="lit-badges">${pub.type==='reco'?`<span class="pill">${esc(positions[r.position]||'Position non extraite')}</span><span class="pill">Force : ${esc(/conditional recommendation/i.test(r.texte)?'Conditionnelle':force[r.force]||'Non extraite')}</span><span class="pill">Certitude : ${esc(grade[r.certitude]||'Non extraite')}</span>`:'<span class="pill">Énoncé source · publication hors catégorie recommandation</span>'}</div><blockquote>${esc(r.texte)}</blockquote><details><summary>Source et fondement documentaire</summary><p>${esc(r.localisation||'Propos rapportés dans la synthèse')} · ${publicationLink(pub,'Consulter la publication ↗')}</p>${r.provenance?`<p>${esc(r.provenance)}</p>`:''}${r.preuves?.length?r.preuves.map(p=>`<blockquote>${esc(p.texte)}</blockquote>`).join(''):''}${(q.bibliographie_source||[]).filter(b=>b.source_pub_id===r.pub_id).map(p=>`<p>${publicationButton(D.publications?.[p.pub_id]||p)} · ${esc(PUBLICATION_STATES[p.evaluation.etat]||p.evaluation.etat)}</p>`).join('')||'<p>Références de cet argumentaire non contextualisées ou non identifiées dans ce dossier.</p>'}</details></article>`;}).join('')}</div>`:'<p class="empty">Aucun contenu de recommandation extrait pour cette question. Cela ne démontre pas l’absence de recommandation publiée.</p>'}<p class="lit-note">Les énoncés exacts restent dans leur langue source. Les propos reformulés par la synthèse sont identifiés. Force et certitude sont deux informations distinctes.</p></section>`;
}

function questionLiterature(q){
  const ui=questionUI(q),pubs=filteredPublications(q),all=corpusPublications(q);
  const tabs=[['frise','Frise par année et type'],['citations','Graphe de citations'],['liste','Liste des publications']];
  return `<h4>Publications associées</h4><div class="lit-controls"><label>Corpus <select data-lit-scope><option value="evaluees" ${ui.scope==='evaluees'?'selected':''}>Publications évaluées et sources</option><option value="corpus" ${ui.scope==='corpus'?'selected':''}>Tout le corpus repéré</option></select></label><label>Type <select data-lit-type><option value="tous">Tous les types</option>${PUBLICATION_TYPES.map(t=>`<option value="${t.key}" ${ui.type===t.key?'selected':''}>${esc(t.label)}</option>`).join('')}</select></label><label>Depuis <input data-lit-from type="number" min="1500" max="2200" placeholder="Année" value="${esc(ui.from)}"></label><label>Jusqu’à <input data-lit-to type="number" min="1500" max="2200" placeholder="Année" value="${esc(ui.to)}"></label></div>
    <p class="lit-note">${pubs.length} publications dans la sélection. Les sources sont conservées comme origine documentaire. Les références documentaires et les candidates sont visibles dans « Tout le corpus repéré », affiché par défaut ; ${all.filter(p=>p.etat==='rejete').length} rejet(s) sont consultables plus bas.</p>
    <div class="lit-tabs" role="tablist" aria-label="Représentation des publications">${tabs.map(([key,label])=>`<button type="button" role="tab" id="lit-tab-${key}" data-lit-tab="${key}" aria-selected="${ui.tab===key}" aria-controls="lit-panel-${key}" tabindex="${ui.tab===key?'0':'-1'}">${label}</button>`).join('')}</div>
    <p class="lit-mobile-hint">Faire défiler le schéma horizontalement, ou consulter la liste des publications.</p><div class="lit-legend"><span><i style="background:#57d6aa"></i>Directe</span><span><i style="background:#f6be62"></i>Indirecte</span><span><i style="background:#78a8ff"></i>Évaluée · portée non établie</span><span><i style="background:#9299a5;width:6px;height:6px"></i>Documentaire / en attente · plus petit sur la frise</span><span>◇ Recommandation · □ Revue · ○ Étude · △ Registre</span></div>
    ${tabs.map(([key])=>`<div id="lit-panel-${key}" role="tabpanel" aria-labelledby="lit-tab-${key}" ${ui.tab!==key?'hidden':''}>${ui.tab!==key?'':key==='frise'?questionChronology(q,pubs):key==='citations'?questionCitations(q,pubs):questionPublicationList(q,pubs)}</div>`).join('')}
    <div aria-live="polite" class="lit-selection-status">${ui.pub?'Publication sélectionnée : '+esc(ui.pub)+(pubs.some(p=>p.pub_id===ui.pub)?'':' · hors de la sélection filtrée'):'Aucune publication sélectionnée'}</div>${questionPublicationCard(q)}`;
}

function questionPage(q){
  const domain=domOf(q.domaine),theme=probOf(q.problematique),parent=parentOf(q),kids=kidsOf(q.id),s=ST[q.statut],ui=questionUI(q);
  const sources=[...new Set((q.sources_question||[]).map(p=>p.pub_id))].map(id=>D.publications?.[id]).filter(Boolean);
  const scores=q.scores||{};
  return `<div class="path"><span class="idchip">${esc(q.id)}</span> · <a data-zd="${esc(q.domaine)}">${esc(domain.nom)}</a> › <a data-mt="${esc(q.problematique)}">${esc(theme.nom)}</a></div><button type="button" class="lit-view-toggle" data-lit-wide aria-pressed="${ui.wide}">${ui.wide?"Lecture confortable":"Élargir la lecture"}</button><h2>${esc(q.titre)}</h2>
    <div class="lit-badges"><span class="badge ghost">${q.etat_question==='proposee'?'Question proposée':'Question suivie'}</span><span class="badge ghost">${esc(s?.l||'Maturité non évaluée')}</span>${parent?`<span>Variante de <button type="button" class="lit-link" data-q="${esc(parent.id)}">${esc(parent.titre)}</button></span>`:''}</div>
    <section class="lit-question-origin"><b>Origine de la question</b><p>${esc(q.source||'Origine non renseignée')}</p>${sources.length?`<p>${sources.map(p=>publicationButton(p)).join(' · ')}</p>`:''}</section>
    <dl class="pico lit-question-pico">${[['P','Population','population'],['I','Intervention','intervention'],['C','Comparateur','comparateur'],['O','Critère principal','critere_principal']].map(([letter,label,key])=>`<dt><abbr title="${label}">${letter}</abbr></dt><dd>${esc(q.pico?.[key]||'Non précisé dans la question')}</dd>`).join('')}</dl>
    ${kids.length?`<details class="sec"><summary>Variantes de cette question (${kids.length})</summary>${kids.map(k=>`<p><button type="button" class="lit-link" data-q="${esc(k.id)}">${esc(k.titre)}</button> · ${esc(k.pico?.population)}</p>`).join('')}</details>`:''}
    <nav class="lit-section-nav" aria-label="Sections de la question"><button type="button" data-lit-jump="recommandations">Recommandations</button><button type="button" data-lit-jump="synthese">Synthèse</button><button type="button" data-lit-jump="publications">Publications et citations</button></nav>
    ${dossierCard(q,'etat')}${questionRecommendations(q)}${dossierCard(q,'synthese')}
    <section class="sec lit-explorer" id="question-literature">${questionLiterature(q)}</section>
    <details class="sec"><summary>Bibliographie documentaire et décisions détaillées</summary>${relationsCard(q)}</details>
    <details class="sec"><summary>Maturité, paysage et suivi</summary><p>${esc(q.verdict||'Verdict clinique non renseigné.')} · ${esc(q.sens?SENSL[q.sens]:'Sens clinique non évalué')}</p><p>Preuve : ${scores.preuve??'non évaluée'} · Consensus : ${scores.consensus??'non évalué'} · Activité : ${esc(scores.activite||'non évaluée')}.</p><p>Les scores sont distincts de la synthèse documentaire et de la force des recommandations.</p>${landscape(q)}<p>${ongoing(q).length} essai(s) en cours rattaché(s) ; couverture du registre à vérifier.</p>${(q.essais_en_cours||[]).map(e=>`<p><a href="https://clinicaltrials.gov/study/${encodeURIComponent(e.nct)}" target="_blank" rel="noopener noreferrer">${esc(e.acronyme||e.nct)}</a> · ${esc(e.statut_ct||'Statut non renseigné')}</p>`).join('')}<p>Dernière revue clinique : ${esc(q.derniere_revue||'non renseignée')} · prochaine : ${esc(q.prochaine_revue||'non planifiée')}.</p>${(q.historique||[]).map(h=>`<p>${esc(h.date)} · ${esc(h.raison)}</p>`).join('')}</details>`;
}

function wireQuestion(box,q){
  const ui=questionUI(q);
  const redraw=(key,value)=>{
    const explorer=box.querySelector('#question-literature');
    if(explorer)explorer.innerHTML=questionLiterature(q);
    wireQuestion(box,q);
    box.querySelectorAll('[data-lit-ref]').forEach(el=>el.classList.toggle('is-selected',el.dataset.litRef===ui.pub));
    if(key){const controls=[...box.querySelectorAll(`[data-${key}]`)];const target=controls.find(el=>el.closest('#question-literature')&&el.getAttribute(`data-${key}`)===String(value))||controls.find(el=>el.getAttribute(`data-${key}`)===String(value))||controls[0];target?.focus({preventScroll:true});}
  };
  box.querySelectorAll('[data-lit-jump]').forEach(el=>el.onclick=()=>{const selectors={recommandations:'.lit-recommendations',synthese:'.lit-synthesis',publications:'.lit-explorer'};box.querySelector(selectors[el.dataset.litJump])?.scrollIntoView({behavior:'smooth',block:'start'});});
  box.querySelectorAll('[data-lit-wide]').forEach(el=>el.onclick=()=>{ui.wide=!ui.wide;box.closest('.grid')?.classList.toggle('question-wide',ui.wide);el.textContent=ui.wide?'Lecture confortable':'Élargir la lecture';el.setAttribute('aria-pressed',String(ui.wide));});
  box.querySelectorAll('[data-lit-pub]').forEach(el=>{
    el.onclick=()=>{const outside=!el.closest('#question-literature');ui.pub=el.dataset.litPub;ui.edge=null;ui.graphPage=0;redraw('lit-pub',ui.pub);if(outside)box.querySelector('[data-publication-card]')?.scrollIntoView({behavior:'smooth',block:'start'});};
    if(el.tagName.toLowerCase()==='g')el.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();el.onclick();}};
  });
  box.querySelectorAll('[data-lit-tab]').forEach(el=>{
    el.onclick=()=>{ui.tab=el.dataset.litTab;redraw('lit-tab',ui.tab);};
    el.onkeydown=e=>{
      const tabs=['frise','citations','liste'],i=tabs.indexOf(ui.tab);
      if(['ArrowRight','ArrowLeft','Home','End'].includes(e.key)){e.preventDefault();ui.tab=e.key==='Home'?tabs[0]:e.key==='End'?tabs[2]:tabs[(i+(e.key==='ArrowRight'?1:2))%3];redraw('lit-tab',ui.tab);}
    };
  });
  for(const [attr,field] of [['scope','scope'],['type','type'],['from','from'],['to','to'],['direction','direction']]){
    box.querySelectorAll(`[data-lit-${attr}]`).forEach(el=>el.onchange=()=>{
      ui[field]=el.value;ui.graphPage=0;ui.listPage=0;ui.edge=null;redraw('lit-'+attr,el.value);
    });
  }
  box.querySelectorAll('[data-lit-neighbors]').forEach(el=>el.onchange=()=>{ui.neighbors=el.checked;ui.graphPage=0;redraw();});
  for(const [attr,field] of [['graph-page','graphPage'],['list-page','listPage']])box.querySelectorAll(`[data-lit-${attr}]`).forEach(el=>el.onclick=()=>{ui[field]=Math.max(0,Number(el.getAttribute('data-lit-'+attr)));ui.edge=null;redraw();});
  box.querySelectorAll('[data-lit-edge]').forEach(el=>{
    el.onclick=()=>{ui.edge=Number(el.dataset.litEdge);redraw('lit-edge',ui.edge);};
    el.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();el.onclick();}};
  });
}
