const D = window.ATLAS_DATA;
if (!D) { document.body.innerHTML = "<p style='padding:40px'>Données absentes : lancer scripts/build.py</p>"; throw new Error("ATLAS_DATA manquant"); }
const ST = {
  "5-etabli":   {l:"Paradigme établi", s:"Établi", hex:"#1fb36b", ring:0, w:1},
  "4-consensus":{l:"Consensus émergent", s:"Consensus", hex:"#9ad66b", ring:1, w:.75},
  "3-debat":    {l:"Débat actif", s:"Débat", hex:"#f5a524", ring:2, w:.4},
  "2-ouvert":   {l:"Ouvert, essais en cours", s:"Ouvert", hex:"#4c8dff", ring:3, w:.2},
  "1-signal":   {l:"Signal faible", s:"Signal", hex:"#8592a6", ring:4, w:.05},
  "renverse":   {l:"Paradigme renversé", s:"Renversé", hex:"#ef4d64", ring:5, w:1}
};
const ORDER = ["5-etabli","4-consensus","3-debat","2-ouvert","1-signal","renverse"];
const SENS = {faire:"✓", ne_pas_faire:"✕", equivalent:"≈", indetermine:"?"};
const SENSL = {faire:"faire", ne_pas_faire:"ne pas faire", equivalent:"options équivalentes", indetermine:"indéterminé"};
const RES = {positif:"#1fb36b", neutre:"#8592a6", "négatif":"#ef4d64"};
const TYPES = [
  {k:"physio", l:"Physiologie / expérimental", c:"#a78bfa"},
  {k:"obs", l:"Observationnel", c:"#38bdf8"},
  {k:"rct", l:"Essais randomisés", c:"#4c8dff"},
  {k:"ma", l:"Revues systématiques / MA", c:"#f5a524"},
  {k:"reco", l:"Recommandations / consensus", c:"#1fb36b"}];
const LANES = [{k:"physio",l:"Physiologie",c:"#a78bfa"},{k:"obs",l:"Observationnel",c:"#38bdf8"},{k:"rct",l:"RCT",c:"#4c8dff"},{k:"ma",l:"Méta-analyse",c:"#f5a524"},{k:"reco",l:"Recommandation",c:"#1fb36b"}];
const NS = "http://www.w3.org/2000/svg";
const TODAY = new Date(D.genere_le);
const Q = D.questions, DOMS = D.taxonomie.domaines, V = D.veille;
/* Dans chaque domaine, les thématiques sont rangées par type, dans l'ordre de `types` (taxonomie.yaml) :
   situations cliniques, diagnostic et examens, traitements et surveillance, organisation et éthique. */
const GROUPES = (D.taxonomie.types||[{code:"situation",nom:"Situations cliniques"},{code:"traitement",nom:"Traitements et surveillance"}]).map(t=>({k:t.code, l:t.nom}));
const grpOf = p => GROUPES.some(g=>g.k===p.type) ? p.type : GROUPES[GROUPES.length-1].k;
const grpLabel = p => GROUPES.find(g=>g.k===grpOf(p)).l;
DOMS.forEach(d=>{ d.problematiques = GROUPES.flatMap(g=>d.problematiques.filter(p=>grpOf(p)===g.k)); });
const P = []; DOMS.forEach(d=>d.problematiques.forEach(p=>P.push({...p, dom:d})));
const domOf = c => DOMS.find(d => d.code === c) || {code:c, nom:c, couleur:"#888", problematiques:[]};
const probOf = c => P.find(p => p.code === c) || {code:c, nom:c, court:c, dom:{}};
const BROWSE = {themes:new Set(), questions:new Set(), page:0, empty:false, filtered:false};
const state = {stats:new Set(ORDER), theme:"", q:"", reco:null, sel:null, focus:null, pfocus:null, only:new Set(), path:null, open:new Set()};   /* open = questions parent dépliées */   /* only = thématiques retenues par le filtre (vide = tout) */   /* path = question dont on ne montre que les chemins */

function el(tag, attrs={}, parent){ const e=document.createElementNS(NS,tag); for(const k in attrs) e.setAttribute(k,attrs[k]); if(parent) parent.appendChild(e); return e; }
function esc(s){ return String(s ?? "").replace(/[&<>"]/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }
const fmt = n => n==null ? "—" : n.toLocaleString("fr-FR");
const tip = document.getElementById("tip");
function showTip(ev, html){ tip.innerHTML=html; tip.style.display="block"; tip.style.left=Math.min(ev.clientX+14, innerWidth-350)+"px"; tip.style.top=Math.min(ev.clientY+14, innerHeight-140)+"px"; }
function hideTip(){ tip.style.display="none"; }
const ongoing = q => (q.essais_en_cours||[]).filter(t=>!["termine","arrete","suspendu","inconnu"].includes(t.statut_ct));
const citedCount = q => new Set((q.bibliographie_source||[]).map(p=>p.pub_id)).size;
const publicationSummary = q => citedCount(q)?`${citedCount(q)} publication${citedCount(q)>1?"s":""} citée${citedCount(q)>1?"s":""}`:q.sans_publication?"Aucune bibliographie documentée":"Rattachements évalués";
function matches(q){
  if (state.focus && q.domaine!==state.focus && !(q.domaines_secondaires||[]).includes(state.focus)) return false;
  if (state.pfocus && q.problematique!==state.pfocus) return false;
  if (q.statut && !state.stats.has(q.statut)) return false;
  if (state.theme && !(q.themes||[]).includes(state.theme)) return false;
  if (state.reco && !recommendationQuestions(state.reco).some(x=>x.id===q.id)) return false;
  if (state.q){
    if (!normalizeSearch(state.q).split(/\s+/).filter(Boolean).every(t=>questionSearchText(q).includes(t))) return false;
  }
  return true;
}
const visibleQ = () => Q.filter(matches);
function resolution(qs){ return qs.length ? Math.round(100*qs.reduce((a,q)=>a+(ST[q.statut]?.w||0),0)/qs.length) : null; }

/* ---------------- KPIs ---------------- */
function kpis(){
  const items=[
    [nUnits(MQ),"questions cliniques","#4c8dff"],
    [Q.length,"avec rattachements","#1fb36b"],
    [P.filter(p=>themeQs(p.code).length).length,"thématiques renseignées","#2bb3c0"]];
  document.getElementById("kpis").innerHTML=items.map(([v,l,c,sub])=>`<div class="kpi"><i style="background:${c}"></i><b style="color:${c}">${v}</b><span>${l}${sub?`<br><span style="color:var(--mut2)">${sub}</span>`:""}</span></div>`).join("");
}

/* ---------------- Fil d'Ariane ---------------- */
function chips(){
  const cr=document.getElementById("crumbs");
  let h=`<a data-z="">Toute la réanimation</a>`;
  if(state.focus){ const d=domOf(state.focus); h+=` › <a data-z="${d.code}" style="color:${d.couleur}">${esc(d.nom)}</a>`; }
  if(state.pfocus){ h+=` › <b>${esc(probOf(state.pfocus).nom)}</b>`; }
  if(state.path){ const q=MQ.find(x=>x.id===state.path); if(q) h+=` › <a data-exitpath="1" title="cliquer pour réafficher toutes les questions">${esc(cut(q.titre,40))} ✕</a>`; }
  h+= state.focus ? ` <span class="btn" data-z="" style="margin-left:auto">⤺ tous les domaines</span>`
                  : `<span style="margin-left:auto;color:var(--mut2);font-size:12px">${DOMS.length} domaines · cliquer pour ouvrir</span>`;
  h+=` <span class="btn${ED.mode?" on":""}" id="edToggle" title="Sélectionner des questions et des thématiques pour modifier leurs liens (raccourci : ⌘-clic ou Ctrl-clic)">✎ liens</span>`;
  cr.innerHTML=h;
  document.getElementById("edToggle").onclick=()=>{ ED.mode=!ED.mode; ED.msg=""; chips(); edBar(); };
  cr.querySelectorAll("[data-z]").forEach(a=>a.onclick=()=>zoom(a.dataset.z||null,null));
  cr.querySelectorAll("[data-exitpath]").forEach(a=>a.onclick=exitPath);
}

/* ---------------- Sélection ---------------- */
function zoom(dom, prob){
  if((dom||null)!==state.focus || (prob||null)!==state.pfocus) state.only.clear();   /* nouveau filtre à chaque sélection */
  state.path=null;                                                                    /* naviguer quitte le mode chemins */
  state.focus=dom||null; state.pfocus=prob||null;
  if(state.sel){ const q=MQ.find(x=>x.id===state.sel); if(q && (!state.focus || (state.pfocus ? !qThemes(q).includes(state.pfocus) : q.domaine!==state.focus))) state.sel=null; }
  carte(); chips(); detail(); matrix(); bars(); watch(); timeline();
  setHash();
}
function setHash(){
  const url=new URL(location.href);
  if(state.reco)url.searchParams.set('reco',state.reco);else url.searchParams.delete('reco');
  url.hash=[state.focus||"",state.pfocus||"",state.sel||""].join("/");
  history.replaceState(null,"",url);
}

/* ---------------- Carte mentale : thématiques, questions et liens entre domaines ----------------
   Une question est rangée dans UNE thématique et peut être liée à d'autres thématiques, de tout type
   (colonne `thematiques_liees`). Chaque lien relie deux thématiques, éventuellement
   de domaines différents ; épaisseur du lien = nombre de questions. Les questions « proposées »
   (sans publication rattachée) s'affichent en pointillés. */
const PR = (D.propositions||[]).map(p=>({...p, proposition:p.etat_question==="proposee", sans_publication:true}));
const AR = D.a_ranger||[];   // questions ajoutées, pas encore rangées par le panel d'agents
const MQ = [...Q.map(q=>({...q, proposition:q.etat_question==="proposee", liees:q.liees||[]})), ...PR];
/* Questions parent (D5) : une même décision déclinée en variantes (population, recommandation).
   La carte affiche la question parent ; ses variantes se déplient dessous. Les variantes ne comptent pas
   dans les totaux (on compte des décisions, pas des lignes de recommandation). */
const QBYID = new Map(MQ.map(q=>[q.id,q]));
const byId = (a,b)=>a.id.localeCompare(b.id,"fr",{numeric:true});
const kidsOf = id => MQ.filter(q=>q.parent===id).sort(byId);
const parentOf = q => q && q.parent ? QBYID.get(q.parent)||null : null;
const isParent = q => !!q && MQ.some(x=>x.parent===q.id);
const units = qs => { const seen=new Set(), out=[]; qs.forEach(q=>{ const u=parentOf(q)||q; if(!seen.has(u.id)){ seen.add(u.id); out.push(u); } }); return out; };
const nUnits = qs => units(qs).length;
const srcShort = q => String(q.source||"").split(" (")[0];
const NPROP = PR.filter(q=>q.origine!=="regroupement").length;
const LINKS = {};
MQ.forEach(q=>!q.parent && (q.liees||[]).forEach(s=>{ if(!s||s===q.problematique) return; const [a,b]=[q.problematique,s].sort(), k=a+"|"+b; (LINKS[k]=LINKS[k]||{a,b,qs:[]}).qs.push(q); }));
const homeQ = c => MQ.filter(q=>q.problematique===c).sort((a,b)=>(a.proposition?1:0)-(b.proposition?1:0)||a.id.localeCompare(b.id,"fr",{numeric:true}));
const linksOf = c => Object.values(LINKS).filter(l=>l.a===c||l.b===c).map(l=>({other:l.a===c?l.b:l.a, qs:l.qs}));
const allProp = qs => qs.length>0 && qs.every(q=>q.proposition);
/* Mémoire des décisions (data/decisions.csv, publié tel quel sans les décisions annulées) : qui a relié,
   dénoué, rangé, créé, renommé quoi et quand. par = utilisateur | agent | regroupement | developpeur. */
const DEC = D.decisions || [];
const isAuto = x => x.par !== "utilisateur";
const decOf = id => DEC.filter(x=>x.objet==="question" && x.objet_id===id);
const decTheme = c => DEC.filter(x=>x.objet==="thematique" && x.objet_id===c);
const autoTheme = c => decTheme(c).find(x=>x.action==="creer_thematique" && isAuto(x));
const qui = x => isAuto(x) ? "⚙ auto" : "✋ vous";
const thCourt = c => c ? esc(probOf(c).court || c) : "";
const decLine0 = x => {
  const a = x.action;
  let quoi;
  if (a==="creer_parent") quoi = "question parent créée (variantes : "+esc((x.apres||"").split("|").join(", "))+")";
  else if (a==="rattacher_parent") quoi = "rattachée à la question parent "+esc(x.apres);
  else if (a==="detacher_parent") quoi = "détachée de la question parent "+esc(x.avant)+(x.commentaire?" ("+esc(x.commentaire)+")":"");
  else if (a==="supprimer") quoi = "supprimée ("+esc(x.commentaire||"")+")";
  else if (a==="ranger") quoi = "rangée dans "+thCourt(x.apres)+(x.avant?` (avant : ${thCourt(x.avant)})`:"");
  else if (a==="relier") quoi = "reliée à "+thCourt(x.apres);
  else if (a==="denouer") quoi = "dénouée de "+thCourt(x.avant);
  else quoi = esc(a);
  return `${qui(x)} · ${quoi} · ${esc(x.date)}`;
};
/* Historique d'une thématique (création, nom, type, fusion, activation). */
const themeLine = x => {
  const a = x.action;
  const quoi = a==="creer_thematique" ? "création"+(isAuto(x)?" (sujet commun à plusieurs questions)":"")
    : a==="renommer" ? "renommée : "+esc(x.commentaire || `${x.avant} → ${x.apres}`)
    : a==="changer_type" ? `type : ${esc(x.avant)} → ${esc(x.apres)}`
    : a==="fusionner" ? "fusionnée dans "+thCourt(x.apres)
    : a==="activer" ? "activée ("+esc(x.commentaire||"")+")"
    : esc(a);
  return `${qui(x)} · ${esc(x.date)} · ${quoi}`;
};
const themeTags = p => [p.nouvelle&&["nouvelle","#8fb8ff"], autoTheme(p.code)&&["auto","#c9a2ff"]].filter(Boolean);
/* Conflit (R5, R6) : décision automatique qui défait une décision de l'utilisateur (les 3 agents contre ses 50 %)
   ou vote du panel sans majorité (vote_echoue). Signalé dans l'historique de la question ou de la thématique. */
const decLine = x => { const c=(x.conflit||"").split("|").filter(Boolean), u=c.filter(v=>v!=="vote_echoue");
  return decLine0(x) + (u.length?` · <b style="color:var(--s3)">⚠ conflit : défait votre décision n° ${esc(u.join(", "))} (3 agents d'accord contre vos 50 %)</b>`:"")
    + (c.includes("vote_echoue")?` · <span style="color:var(--s3)">⚠ vote sans majorité, à arbitrer</span>`:""); };

/* ---------------- Modification des liens (⌘-clic ou Ctrl-clic, ou mode « ✎ Modifier les liens ») ----------------
   L'utilisateur sélectionne des questions et des thématiques puis les relie, les dénoue, change le rangement
   ou crée une nouvelle thématique pour un groupe de questions. Chaque action est une opération rejouée sur les
   données d'origine (annulable), gardée dans ce navigateur (localStorage) puis exportée en JSON et appliquée
   aux CSV par scripts/appliquer_modifications.py. Le site publié n'est jamais modifié directement. */
const ED_KEY = "icu-atlas.modifications.v1";
const BASE = new Map(MQ.map(q=>[q.id, {home:q.problematique, liees:[...(q.liees||[])], domaine:q.domaine}]));
const ED = {ops:[], pick:new Set(), mode:false, msg:"", form:false};
try { ED.ops = JSON.parse(localStorage.getItem(ED_KEY)||"[]"); } catch(e) { ED.ops = []; }
const saveOps = () => { try { localStorage.setItem(ED_KEY, JSON.stringify(ED.ops)); } catch(e) {} };
const sameSet = (a,b) => a.length===b.length && a.every(x=>b.includes(x));
function applyOps(){
  for(let i=P.length-1;i>=0;i--) if(P[i].nouvelle) P.splice(i,1);
  DOMS.forEach(d=>{ d.problematiques=d.problematiques.filter(p=>!p.nouvelle); });
  MQ.forEach(q=>{ const b=BASE.get(q.id); q.problematique=b.home; q.liees=[...b.liees]; q.domaine=b.domaine; });
  const alias={};   /* thématique créée ici puis ajoutée aux données (export appliqué) : on réutilise la vraie */
  ED.ops.forEach(o0=>{
    const o=o0.t&&alias[o0.t]?{...o0, t:alias[o0.t]}:o0;
    if(o.op==="theme"){ const d=DOMS.find(x=>x.code===o.dom); if(!d) return;
      const ex=d.problematiques.find(p=>!p.nouvelle && p.court.toLowerCase()===o.court.toLowerCase()); if(ex){ alias[o.code]=ex.code; return; }
      const t={code:o.code, nom:o.nom, court:o.court, type:o.type, nouvelle:true};
      d.problematiques=GROUPES.flatMap(g=>[...d.problematiques,t].filter(p=>grpOf(p)===g.k)); P.push({...t, dom:d}); return; }
    const q=MQ.find(x=>x.id===o.q); if(!q || !P.some(p=>p.code===o.t)) return;
    if(o.op==="add" && o.t!==q.problematique && !q.liees.includes(o.t)) q.liees.push(o.t);
    if(o.op==="del") q.liees=q.liees.filter(x=>x!==o.t);
    if(o.op==="home" && o.t!==q.problematique){ q.liees=[...q.liees.filter(x=>x!==o.t), q.problematique]; q.problematique=o.t; q.domaine=probOf(o.t).dom.code; }
  });
  MQ.forEach(q=>{ const b=BASE.get(q.id); q.modifie = b.home!==q.problematique || !sameSet(b.liees,q.liees); });
  for(const k in LINKS) delete LINKS[k];
  MQ.forEach(q=>!q.parent && (q.liees||[]).forEach(s=>{ if(!s||s===q.problematique) return; const [a,b]=[q.problematique,s].sort(), k=a+"|"+b; (LINKS[k]=LINKS[k]||{a,b,qs:[]}).qs.push(q); }));
}
applyOps();
if(ED.ops.length && !MQ.some(q=>q.modifie) && !P.some(p=>p.nouvelle)){   /* tout est déjà dans les données */
  ED.ops=[]; saveOps(); ED.msg="Les modifications exportées figurent maintenant dans les données : liste locale vidée.";
}
const pickEv = ev => !!ev && (ev.metaKey || ev.ctrlKey || ED.mode);
function pick(key){ ED.pick.has(key)?ED.pick.delete(key):ED.pick.add(key); ED.msg=""; hideTip(); carte(); edBar(); }
const picked = () => ({qs:[...ED.pick].filter(k=>k[0]==="q").map(k=>MQ.find(q=>q.id===k.slice(2))).filter(Boolean),
                       ts:[...ED.pick].filter(k=>k[0]==="t").map(k=>k.slice(2)).filter(c=>P.some(p=>p.code===c))});
function commit(ops, msgs){
  const b=ED.ops.reduce((m,o)=>Math.max(m,o.b||0),0)+1;   /* numéro de lot : « Annuler la dernière » retire tout le lot */
  if(ops.length){ ED.ops.push(...ops.map(o=>({...o, b}))); saveOps(); applyOps(); ED.pick.clear(); }
  ED.msg=[ops.length?`${ops.filter(o=>o.op!=="theme").length} lien(s) modifié(s).`:"", ...msgs].filter(Boolean).join(" ") || "Rien à changer : ces liens existent déjà (ou n'existent pas).";
  carte(); detail(); edBar();
}
function edAct(kind){
  const {qs, ts}=picked(), ops=[], msgs=[];
  if(kind==="add") qs.forEach(q=>ts.forEach(t=>{ if(t!==q.problematique && !q.liees.includes(t)) ops.push({op:"add", q:q.id, t}); }));
  if(kind==="del") qs.forEach(q=>ts.forEach(t=>{
    if(t===q.problematique) msgs.push(`« ${cut(q.titre,45)} » est rangée dans ${probOf(t).court} : choisir d'abord une autre thématique de rangement (« Ranger ici »).`);
    else if(q.liees.includes(t)) ops.push({op:"del", q:q.id, t}); }));
  if(kind==="home") qs.forEach(q=>{ if(q.problematique!==ts[0]) ops.push({op:"home", q:q.id, t:ts[0]}); });
  commit(ops, msgs);
}
function edNewTheme(f){
  const court=f.court.value.trim(); if(!court){ f.court.focus(); return; }
  const {qs}=picked(), n=ED.ops.filter(o=>o.op==="theme").length; let code="NOUV-"+(n+1);
  while(P.some(p=>p.code===code)) code=code+"b";
  const ops=[{op:"theme", code, dom:f.dom.value, type:f.type.value, court, nom:f.nom.value.trim()||court}];
  qs.forEach(q=>ops.push({op:f.mode.value, q:q.id, t:code}));
  ED.form=false; commit(ops, [`Nouvelle thématique « ${court} » créée (proposition, à valider).`]);
  zoomTheme(code);
}
function edUndo(){ const b=ED.ops.length && ED.ops[ED.ops.length-1].b; ED.ops=ED.ops.filter(o=>o.b!==b); saveOps(); applyOps(); ED.msg="Dernière action annulée."; carte(); detail(); edBar(); }
function edReset(){ if(!confirm("Annuler toutes les modifications de liens faites dans ce navigateur ?")) return; ED.ops=[]; saveOps(); applyOps(); ED.msg="Toutes les modifications ont été annulées."; zoom(state.focus && DOMS.some(d=>d.code===state.focus)?state.focus:null, null); edBar(); }
function edExport(){
  const qs=MQ.filter(q=>q.modifie).map(q=>{ const b=BASE.get(q.id); return {id:q.id, proposition:!!q.proposition, question:q.titre,
    avant:{domaine:b.domaine, thematique:b.home, thematiques_liees:b.liees}, apres:{domaine:q.domaine, thematique:q.problematique, thematiques_liees:q.liees}}; });
  const out={format:"icu-atlas-modifications", version:1, exporte_le:new Date().toISOString(),
    nouvelles_thematiques:ED.ops.filter(o=>o.op==="theme").map(o=>({code_provisoire:o.code, domaine:o.dom, type:o.type, nom:o.nom, court:o.court})),
    questions:qs, operations:ED.ops};
  const a=document.createElement("a"); a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{type:"application/json"}));
  a.download="modifications_carte_"+new Date().toISOString().slice(0,10)+".json"; document.body.appendChild(a); a.click(); a.remove();
  ED.msg=`Fichier exporté : ${qs.length} question(s), ${out.nouvelles_thematiques.length} nouvelle(s) thématique(s). À appliquer avec scripts/appliquer_modifications.py.`; edBar();
}
function edBar(){
  let bar=document.getElementById("edbar"); if(!bar){ bar=document.createElement("div"); bar.id="edbar"; document.body.appendChild(bar); }
  const {qs, ts}=picked(), nMod=MQ.filter(q=>q.modifie).length, nNew=ED.ops.filter(o=>o.op==="theme").length;
  if(!ED.mode && !ED.pick.size && !ED.ops.length && !ED.msg){ bar.style.display="none"; return; }
  bar.style.display="block";
  const btn=(k,l,ok,why)=>`<button class="btn" data-ed="${k}" ${ok?"":`disabled title="${esc(why)}"`}>${l}</button>`;
  const chip=k=>{ const q=k[0]==="q"&&MQ.find(x=>x.id===k.slice(2)), p=k[0]==="t"&&probOf(k.slice(2));
    return `<span class="edchip ${q?"q":"t"}" data-unpick="${k}" title="retirer de la sélection">${esc(q?cut(q.titre,38):p.court)} ×</span>`; };
  const dflt=(qs[0]&&qs[0].domaine)||state.focus||DOMS[0].code;
  bar.innerHTML=`<div class="edrow"><b>✎ Liens</b>
      <span class="edsel">${ED.pick.size?[...ED.pick].map(chip).join(""):`<span class="mut">⌘-clic (Ctrl-clic) sur des questions et des thématiques pour les sélectionner${ED.mode?" · mode sélection : un clic suffit":""}</span>`}</span></div>
    <div class="edrow">${btn("add","Relier",qs.length&&ts.length,"sélectionner au moins une question et une thématique")}
      ${btn("del","Dénouer",qs.length&&ts.length,"sélectionner au moins une question et une thématique")}
      ${btn("home","Ranger ici",qs.length&&ts.length===1,"sélectionner des questions et une seule thématique")}
      ${btn("new","Nouvelle thématique…",qs.length,"sélectionner les questions à regrouper")}
      ${btn("clear","Vider la sélection",ED.pick.size,"")}
      <span class="sep"></span>
      ${btn("mode",ED.mode?"Quitter le mode sélection":"Mode sélection",1,"")}
      ${ED.ops.length?`<span class="mut">${nMod} question(s) modifiée(s)${nNew?` · ${nNew} nouvelle(s) thématique(s)`:""}</span>
      ${btn("undo","↶ Annuler la dernière",1,"")}${btn("export","Exporter",1,"")}${btn("reset","Tout annuler",1,"")}`:""}</div>
    ${ED.form?`<form class="edrow edform"><input name="court" placeholder="Nom court (carte)" required>
      <input name="nom" placeholder="Nom complet (facultatif)" style="flex:2">
      <select name="dom">${DOMS.map(d=>`<option value="${d.code}"${d.code===dflt?" selected":""}>${esc(d.nom)}</option>`).join("")}</select>
      <select name="type">${GROUPES.map(g=>`<option value="${g.k}"${g.k==="traitement"?" selected":""}>${esc(g.l)}</option>`).join("")}</select>
      <select name="mode"><option value="add">relier les ${qs.length} question(s)</option><option value="home">y ranger les ${qs.length} question(s)</option></select>
      <button class="btn">Créer</button><button class="btn" type="button" data-ed="noform">Annuler</button></form>`:""}
    ${ED.msg?`<div class="edmsg">${esc(ED.msg)}</div>`:""}`;
  bar.querySelectorAll("[data-unpick]").forEach(c=>c.onclick=()=>pick(c.dataset.unpick));
  bar.querySelectorAll("[data-ed]").forEach(b=>b.onclick=ev=>{ ev.preventDefault(); const k=b.dataset.ed;
    if(k==="add"||k==="del"||k==="home") edAct(k);
    else if(k==="new"){ ED.form=true; ED.msg=""; edBar(); bar.querySelector("[name=court]").focus(); }
    else if(k==="noform"){ ED.form=false; edBar(); }
    else if(k==="clear"){ ED.pick.clear(); ED.msg=""; carte(); edBar(); }
    else if(k==="mode"){ ED.mode=!ED.mode; ED.msg=""; edBar(); chips(); }
    else if(k==="undo") edUndo(); else if(k==="export") edExport(); else if(k==="reset") edReset(); });
  const f=bar.querySelector("form"); if(f) f.onsubmit=ev=>{ ev.preventDefault(); edNewTheme(f); };
}
const tw = (s,fs=12) => String(s).length*fs*0.56;
const cut = (s,n) => s.length>n ? s.slice(0,Math.max(4,n-1))+"…" : s;
function carte(){ mind(); }
/* Carte en 3 zones fixes : DOMAINES (gauche) | THÉMATIQUES (milieu, rangées par type) | QUESTIONS (droite).
   - Vue d'ensemble : tous les domaines, toutes les thématiques en pastilles.
   - Clic sur un domaine : les autres domaines disparaissent ; ses thématiques se déplient ; ses questions à droite.
   - Clic sur une thématique (quel que soit son type) : TOUTES les questions qui la concernent apparaissent,
     qu'elles y soient rangées ou qu'elles y soient seulement liées (colonne `thematiques_liees`).
     Les autres thématiques de ces questions (et leurs domaines) apparaissent, marquées ↔.
     Filtre : cliquer une de ces thématiques la met en retrait (ses questions disparaissent) ou la rétablit ;
     « ouvrir › » navigue vers elle. Par défaut, tout est affiché.
   Transitions : chaque nœud a une clé ; il glisse de son ancienne position, apparaît ou disparaît en fondu. */
const MM = {lh:15, padX:10, padY:7, gapRow:12, gapGroup:22, gapQ:20, chipH:24, chipGap:7};
function wrapLines(s, maxChars){
  const words=String(s).replace(/ ([?!:;»])/g,"\u00a0$1").split(/ +/).filter(Boolean), lines=[]; let cur="";   /* ponctuation française jamais seule en début de ligne */
  words.forEach(w=>{ if(!cur) cur=w; else if((cur+" "+w).length<=maxChars) cur+=" "+w; else { lines.push(cur); cur=w; } });
  if(cur) lines.push(cur); return lines.length?lines:[""];
}
const charsFor = (w, fs, extra=0) => Math.max(8, Math.floor((w-2*MM.padX-extra)/(fs*0.58)));
const boxH = (n, fs=12) => n*MM.lh+2*MM.padY+(fs>12?2:0);
/* Encadré à largeur fixe, texte sur plusieurs lignes. Coordonnées = coin haut gauche. */
function mmBox(g, key, x, y, w, lines, o={}){
  const fs=o.compact?10:(o.fs||12), h=o.compact?22:boxH(lines.length,fs);
  const padY=o.compact?3.5:MM.padY;
  const pk=ED.pick.has(key);
  const n=el("g",{class:"mm-node"+(o.compact?" compact":"")+(o.dim?" dim":"")+(o.sel?" sel":"")+(o.off?" off":"")+(pk?" picked":""),"data-key":key,"data-x":x,"data-y":y,style:`transform:translate(${x}px,${y}px)`},g);
  el("rect",{width:w,height:h,rx:Math.min(12,h/2),fill:o.fill||"#1b2636",stroke:pk?"#ffd38a":(o.off?"#3a4860":(o.color||"#334560")),"stroke-width":pk?3:(o.sel?2.6:(o.bold?2:1.3)),"stroke-dasharray":pk?"":(o.dash?"4 3":"")},n);
  let tx=MM.padX; if(o.dot){ el("circle",{cx:MM.padX+4,cy:padY+MM.lh/2+1,r:4,fill:o.dot},n); tx+=13; }
  lines.forEach((ln,i)=>{ const t=el("text",{x:tx,y:padY+i*MM.lh+MM.lh*0.78,style:`fill:${o.off?"#6f819b":(o.textColor||"#e7edf5")};font-size:${fs}px;font-weight:${o.bold?700:500}`},n); t.textContent=ln;
    if(i===lines.length-1 && o.count!=null && o.count!==""){ const c=el("tspan",{dx:6,style:"fill:#8a9bb3;font-weight:500;text-decoration:none"},t); c.textContent=o.count; }
    if(i===lines.length-1) (o.tags||[]).forEach(([l,c])=>{ const z=el("tspan",{dx:7,style:`fill:${c};font-size:10px;font-weight:600;text-decoration:none`},t); z.textContent=l; }); });
  if(o.open){ const t=el("text",{x:w-8,y:padY+MM.lh*0.78,"text-anchor":"end",class:"mm-open",style:"font-size:11px"},n); t.textContent=o.openLabel||"ouvrir ›";
    t.addEventListener("click",ev=>{ev.stopPropagation(); hideTip(); o.open();}); }
  if(o.compact){
    n.setAttribute("aria-label",key.startsWith("q:")?QBYID.get(key.slice(2))?.titre||lines.join(" "):probOf(key.slice(2)).nom);
  }
  onPick(n, key, o.onclick);
  if(o.tip){ n.onmousemove=ev=>showTip(ev,o.tip); n.onmouseleave=hideTip; }
  return {x0:x, x1:x+w, y0:y, y1:y+h, cy:y+h/2, h};
}
/* Clic : ⌘/Ctrl (ou mode sélection) = sélectionner pour modifier les liens ; sinon action normale. */
function onPick(n, key, f){
  if(!f && !/^[tq]:/.test(key)) return;
  n.setAttribute("tabindex","0"); n.setAttribute("role","button");
  n.addEventListener("keydown",ev=>{if(ev.key==="Enter"||ev.key===" "){ev.preventDefault();n.dispatchEvent(new MouseEvent("click",{bubbles:true,ctrlKey:ev.ctrlKey,metaKey:ev.metaKey}));}});
  n.addEventListener("click",ev=>{ ev.stopPropagation(); hideTip(); if(pickEv(ev) && /^[tq]:/.test(key)) pick(key); else if(f) f(); });
}
const tagsOf = q => [q.hors_rea&&["hors réa","#ffd38a"], q.modifie&&["modifié","#8fb8ff"], q.nouvelle&&["nouvelle","#8fb8ff"]].filter(Boolean);
/* Pastille compacte (vue d'ensemble). */
function mmChip(g, key, x, y, label, o={}){
  const fs=11, cnt=o.count?String(o.count):"", w=chipW(label,o.count), h=MM.chipH-4;
  const n=el("g",{class:"mm-node","data-key":key,"data-x":x,"data-y":y,style:`transform:translate(${x}px,${y}px)`},g);
  const pk=ED.pick.has(key);
  el("rect",{width:w,height:h,rx:h/2,fill:"#141c28",stroke:pk?"#ffd38a":o.color,"stroke-width":pk?2.6:1.2,"stroke-dasharray":pk?"":(o.dash?"3 3":"")},n);
  const t=el("text",{x:8,y:h/2+fs*0.36,style:`fill:${cnt?"#e7edf5":"#8a9bb3"};font-size:${fs}px`},n); t.textContent=label;
  if(cnt){ const c=el("tspan",{dx:5,style:"fill:#6f819b"},t); c.textContent=cnt; }
  onPick(n, key, o.onclick);
  if(o.tip){ n.onmousemove=ev=>showTip(ev,o.tip); n.onmouseleave=hideTip; }
  return {x0:x, x1:x+w, y0:y, y1:y+h, cy:y+h/2, w, h};
}
const chipW = (label,count) => tw(label,11)+(count?tw(String(count),11)+5:0)+16;
function mmCurve(g,x1,y1,x2,y2,o={}){
  const mx=(x1+x2)/2;
  const selected=state.path && QBYID.get(state.path);
  if(selected && o.a && o.b){
    const active=new Set(["q:"+selected.id,"q:"+(parentOf(selected)||selected).id,...qThemes(selected).map(c=>"t:"+c),...qThemes(selected).map(c=>"d:"+probOf(c).dom.code)]);
    if(!active.has(o.a)||!active.has(o.b)) o={...o,color:"#596579",op:.18,w:.8};
  }
  el("path",{class:"mm-link",...(o.a?{"data-a":o.a,"data-b":o.b}:{}),d:`M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}`,fill:"none",stroke:o.color||"#334560","stroke-width":o.w||1.5,opacity:o.op??.55,"stroke-dasharray":o.dash?"5 4":"","pointer-events":"none"},g);
}
/* Survol d'un domaine, d'une thématique ou d'une question : ses liens et les éléments qu'ils relient passent
   au premier plan, le reste s'estompe (classe hov sur le SVG). Pour une question : aussi le lien
   thématique → domaine, pour voir tout le chemin. */
function wireHover(svg){
  const links=[...svg.querySelectorAll(".mm-link[data-a]")], nodes=[...svg.querySelectorAll(".mm-nodes .mm-node[data-key]")];
  const on=k=>{
    const mine=links.filter(l=>l.dataset.a===k||l.dataset.b===k), hl=new Set([k]);
    mine.forEach(l=>{ hl.add(l.dataset.a); hl.add(l.dataset.b); });
    const extra=k[0]==="q" ? links.filter(l=>l.dataset.a[0]==="d" && hl.has(l.dataset.b)) : [];
    extra.forEach(l=>hl.add(l.dataset.a));
    svg.classList.add("hov");
    links.forEach(l=>l.classList.toggle("hl", mine.includes(l)||extra.includes(l)));
    nodes.forEach(n=>n.classList.toggle("hl", hl.has(n.dataset.key)));
  };
  const off=()=>{ svg.classList.remove("hov"); svg.querySelectorAll(".hl").forEach(x=>x.classList.remove("hl")); };
  nodes.forEach(n=>{ n.addEventListener("mouseenter",()=>on(n.dataset.key)); n.addEventListener("mouseleave",off); });
}
function mind(){
  const box=document.getElementById("mind");
  const Wd=Math.max(300, box.parentElement.clientWidth-32);
  const banner = "";
  browseBar();
  if (state.reco || ((BROWSE.themes.size || state.q) && !state.path)) return browseResults(box);
  if(Wd<640) mindPhone(box, banner);
  else mindMap(box, Wd, banner);
}
const zoomTheme = code => { const p=probOf(code); zoom(p.dom.code, code); };
const qColor = q => (ST[q.statut]||{}).hex || "#5f718b";
const qThemes = q => [q.problematique, ...(q.liees||[])];               /* rangement + thématiques liées */
const qTip = q => `<b>${esc(q.titre)}</b>${isParent(q)?`<span style="color:#8fb8ff">question parent · ${kidsOf(q.id).length} variantes (${kidsOf(q.id).map(srcShort).filter((x,i,a)=>a.indexOf(x)===i).join(", ")})</span><br>`:""}${parentOf(q)?`<span style="color:#8fb8ff">variante de « ${esc(parentOf(q).titre)} »</span><br>`:""}${q.hors_rea?`<span style="color:#ffd38a">hors réanimation${q.note?" : "+esc(q.note.replace(/^Rangement provisoire \(D4\), /,"").toLowerCase()):""}</span><br>`:""}${q.proposition?`<span style="color:#ffd38a">question proposée · maturité non évaluée</span><br>${esc(q.source||"")}`:`<span style="color:${qColor(q)}">${(ST[q.statut]||{}).l||"statut non attribué"}</span>`}<br>rangée dans ${esc(probOf(q.problematique).court)}${(q.liees||[]).length?` · ↔ ${q.liees.map(s=>esc(probOf(s).court)).join(", ")}`:""}${decOf(q.id).length?`<br><span style="color:var(--mut)">${decOf(q.id).slice(-3).map(decLine).join("<br>")}</span>`:""}`;
/* Thématique ouverte : toutes ses questions (rangées ici ou liées) et filtre par thématique. */
const themeQs = c => MQ.filter(q=>qThemes(q).includes(c)).sort((a,b)=>(a.proposition?1:0)-(b.proposition?1:0)||a.id.localeCompare(b.id,"fr",{numeric:true}));
const othersOf = (q,c) => qThemes(q).filter(x=>x!==c);
/* Filtre de la thématique ouverte : cliquer une thématique ne garde que les questions qui la concernent ;
   chaque clic suivant en ajoute une (union) ; recliquer la retire ; vide = toutes les questions.
   La thématique ouverte elle-même désigne ses questions sans autre thématique. */
function qVisible(q){
  if(!state.pfocus || !state.only.size) return true;
  const o=othersOf(q,state.pfocus);
  return o.length ? o.some(c=>state.only.has(c)) : state.only.has(state.pfocus);
}
const toggleOnly = c => { state.only.has(c)?state.only.delete(c):state.only.add(c); hideTip(); carte(); };
/* Ce qui est affiché : thématiques (ordre domaine puis type), questions par thématique de rangement. */
function mindScope(){
  const pq = state.path && MQ.find(q=>q.id===state.path);
  if(pq){
    const U=parentOf(pq)||pq;
    const all=units(themeQs(state.pfocus||U.problematique));
    if(!all.some(q=>q.id===U.id)) all.push(U);
    const themes=new Set(domOf(U.domaine).problematiques.filter(p=>BROWSE.empty||themeQs(p.code).length).map(p=>p.code));
    all.forEach(q=>qThemes(q).forEach(c=>themes.add(c)));
    qThemes(pq).forEach(c=>themes.add(c));
    const linked=new Set([...themes].filter(c=>probOf(c).dom.code!==U.domaine));
    return {all,visQ:all,themes,linked,doms:DOMS.filter(d=>d.problematiques.some(p=>themes.has(p.code))),path:pq};
  }
  if(!state.focus) return {all:[], visQ:[], themes:null, linked:new Set(), doms:DOMS.filter(d=>BROWSE.empty||d.problematiques.some(p=>themeQs(p.code).length))};
  let all;
  if(state.pfocus) all=units(themeQs(state.pfocus));
  else all=units(domOf(state.focus).problematiques.flatMap(p=>homeQ(p.code)));
  const visQ=all.filter(qVisible);
  const own=state.pfocus?[state.pfocus]:domOf(state.focus).problematiques.filter(p=>BROWSE.empty||themeQs(p.code).length).map(p=>p.code);
  const themes=new Set(own), linked=new Set();
  all.forEach(q=>qThemes(q).forEach(c=>{ if(!themes.has(c)) linked.add(c); themes.add(c); }));
  if(!state.pfocus) [...linked].forEach(c=>{ if(!visQ.some(q=>qThemes(q).includes(c))){ linked.delete(c); themes.delete(c); } });
  const doms=DOMS.filter(x=>x.code===state.focus || x.problematiques.some(p=>themes.has(p.code)));
  return {all, visQ, themes, linked, doms};
}
function mindMap(box, Wd, banner){
  const {all, visQ, themes, linked, doms, path}=mindScope(), T=state.pfocus;
  const c1w=Math.round(Math.min(180,Math.max(120,Wd*0.19))), gap=Math.round(Math.min(64,Math.max(30,Wd*0.055)));
  const c2x=c1w+gap, c2w=Math.round(Math.min(340,Math.max(200,Wd*0.33))), c3x=c2x+c2w+gap, c3w=Wd-c3x-4;
  const top=34;
  box.innerHTML=banner;
  const svg=el("svg",{width:Wd,height:100,viewBox:`0 0 ${Wd} 100`,class:"mm-svg"},box);
  const gE=el("g",{},svg), gN=el("g",{class:"mm-nodes"},svg);
  const head=(l,x)=>el("text",{x:x+2,y:12,style:"fill:#5f718b;font-size:10px;font-weight:700;letter-spacing:1.2px"},gN).textContent=l;
  head("DOMAINES",0); head("THÉMATIQUES",c2x);
  head(path?"QUESTIONS DE LA THÉMATIQUE":T?`QUESTIONS LIÉES · ${visQ.length} / ${all.length}`:state.focus?`QUESTIONS DU DOMAINE · ${visQ.length}`:"QUESTIONS",c3x);
  if(path){ const t=el("text",{x:c3x+2,y:27,class:"mm-open",style:"font-size:11px"},gN);
    t.textContent=`← toutes les questions ${T?"de "+cut(probOf(T).court,28):"du domaine"}`; t.addEventListener("click",ev=>{ev.stopPropagation(); exitPath();}); }
  else if(T){ /* filtre : rappel ou remise à zéro */
    const t=el("text",{x:c2x+c2w,y:12,"text-anchor":"end",class:state.only.size?"mm-open":"",style:`font-size:10.5px;${state.only.size?"":"fill:#5f718b"}`},gN);
    t.textContent=state.only.size?`✕ retirer le filtre (${state.only.size})`:"clic = filtrer";
    if(state.only.size) t.addEventListener("click",ev=>{ev.stopPropagation(); state.only.clear(); carte();});
  }
  /* Liens affichés : tous, sauf si des éléments sont sélectionnés (⌘-clic) ou si le filtre est actif ;
     alors seulement les liens qui touchent ces éléments. */
  const PK=ED.pick, F=state.only, pkQT=new Set();
  [...PK].filter(k=>k[0]==="q").forEach(k=>{ const q=MQ.find(x=>x.id===k.slice(2)); if(q) qThemes(q).forEach(c=>pkQT.add(c)); });
  const linkOn=(a,b)=>{
    if(PK.size) return PK.has(a)||PK.has(b)||(a[0]==="d" && pkQT.has(b.slice(2)));
    if(T && F.size && !path){ if(a[0]==="d") return b==="t:"+T || F.has(b.slice(2)); if(a==="t:"+T) return true; return F.has(a.slice(2)); }
    return true;
  };
  const TH={}, QB={};
  if(!state.focus){
    /* vue d'ensemble : pastilles, centrées sur l'encadré du domaine */
    let y=top;
    doms.forEach(d=>{
      const dl=wrapLines(d.nom, charsFor(c1w,12.5)), dh=boxH(dl.length,12.5);
      let cx=c2x, row=0; const pos=[];
      d.problematiques.filter(p=>BROWSE.empty||themeQs(p.code).length).forEach(p=>{ const n=nUnits(themeQs(p.code)), w=chipW(p.court,n);
        if(cx>c2x && cx+w>c2x+c2w){ cx=c2x; row++; } pos.push([p,n,cx,row]); cx+=w+MM.chipGap; });
      const ch=(row+1)*MM.chipH-4, gh=Math.max(ch,dh), off=(gh-ch)/2;
      const D0=mmBox(gN,"d:"+d.code,0,y+(gh-dh)/2,c1w,dl,{color:d.couleur,fill:"#101724",textColor:d.couleur,fs:12.5,count:nUnits(MQ.filter(q=>q.domaine===d.code))||"",onclick:()=>zoom(d.code,null),tip:`<b>${esc(d.nom)}</b>${esc(d.description||"")}<br><span style="color:var(--mut)">cliquer pour ouvrir</span>`});
      const nodes=pos.map(([p,n,px,r])=>mmChip(gN,"t:"+p.code,px,y+off+r*MM.chipH,p.court,{count:n||"",color:d.couleur,dash:allProp(themeQs(p.code)),onclick:()=>zoomTheme(p.code),
        tip:`<b>${esc(p.nom)}</b><span style="color:${d.couleur}">${esc(d.nom)} · ${grpLabel(p)}</span><br>${n} question(s) liée(s)<br><span style="color:var(--mut)">cliquer pour ouvrir</span>`}));
      if(nodes.length && (!PK.size || d.problematiques.some(p=>PK.has("t:"+p.code)))) mmCurve(gE,D0.x1,D0.cy,c2x-3,(nodes[0].y0+nodes[nodes.length-1].y1)/2,{color:d.couleur,w:.8,op:.22});
      y+=gh+MM.gapGroup;
    });
    el("text",{x:c3x+2,y:top+12,style:"fill:#5f718b;font-size:12px;font-style:italic"},gN).textContent="Choisir un domaine ou une thématique";
    svg.setAttribute("height",y); svg.setAttribute("viewBox",`0 0 ${Wd} ${y}`); return;
  }
  /* questions regroupées par thématique de rangement */
  const byHome=new Map(); visQ.forEach(q=>{ if(!byHome.has(q.problematique)) byHome.set(q.problematique,[]); byHome.get(q.problematique).push(q); });
  const qch=charsFor(c3w,11.5,13), IND=24, ccw=c3w-IND, cch=charsFor(ccw,11,13);
  const kidTags = k => [[srcShort(k),"#8a9bb3"], ...tagsOf(k)];
  const kidsShown = q => !isParent(q) ? [] : path ? (path.id===q.id ? kidsOf(q.id) : path.parent===q.id ? [path] : []) : (state.open.has(q.id) ? kidsOf(q.id) : []);
  const blockOf = q => { const compact=!!path && q.id!==(parentOf(path)||path).id, kp=isParent(q), lines=compact?[cut(q.titre,charsFor(c3w,10))]:wrapLines(q.titre, qch-9*tagsOf(q).length-(kp&&!path?13:0));
    const kids=kidsShown(q).map(k=>({k, lines:wrapLines(k.titre, cch-8*kidTags(k).length)}));
    return {q, kp, compact, lines, kids, h:(compact?22:boxH(lines.length,11.5))+kids.reduce((a,x)=>a+6+boxH(x.lines.length,11),0)}; };
  /* placement : chaque thématique en face de son groupe de questions ; domaines en face de leurs thématiques */
  let yT=top, yQ=top;
  doms.forEach(d=>{
    const isSel=d.code===state.focus, dl=wrapLines(d.nom, charsFor(c1w,12.5)), dh=boxH(dl.length,12.5);
    const ps=d.problematiques.filter(p=>themes.has(p.code)), g0=Math.max(yT,yQ-6); yT=g0; const nodes=[];
    ps.forEach((p,i)=>{
      const newType = !path && (i===0 || grpOf(p)!==grpOf(ps[i-1])); if(newType) yT+=14;
      const isT=p.code===T, isLinked=linked.has(p.code), fOn=!!T && !path && F.has(p.code), off=!!T && !path && F.size>0 && !fOn && !isT;
      const nAll = path ? nUnits(themeQs(p.code)) : T ? (isT ? all.filter(q=>!othersOf(q,T).length).length : all.filter(q=>othersOf(q,T).includes(p.code)).length) : nUnits(homeQ(p.code));
      const compact=!!path && !qThemes(path).includes(p.code);
      const label=(isLinked?"↔ ":"")+p.court, lines=compact?[cut(label,charsFor(c2w,10))]:wrapLines(label,charsFor(c2w,12,((T&&!isT)?52:0)+44*themeTags(p).length)), h=compact?22:boxH(lines.length);
      const grp=byHome.get(p.code)||[], bl=grp.map(blockOf), gh=bl.reduce((a,x)=>a+x.h,0)+Math.max(0,grp.length-1)*(path?5:MM.gapRow);
      let ty=yT;
      if(grp.length){ const qy=Math.max(yQ, ty+h/2-gh/2); ty=Math.max(ty, qy+gh/2-h/2); var qStart=Math.max(qy, ty+h/2-gh/2); }
      const tip = path
        ? `<b>${esc(p.nom)}</b><span style="color:${d.couleur}">${esc(d.nom)} · ${grpLabel(p)}</span><br>${p.code===path.problematique?"thématique de rangement de la question":"thématique liée à la question"} · ${nAll} question(s) au total<br><span style="color:var(--mut)">cliquer pour ouvrir</span>`
        : T
        ? (isT ? `<b>${esc(p.nom)}</b>${nAll} question(s) sans autre thématique<br><span style="color:var(--mut)">cliquer pour ${fOn?"les retirer du filtre":F.size?"les ajouter au filtre":"ne garder qu'elles"}</span>`
               : `<b>${esc(p.nom)}</b><span style="color:${d.couleur}">${esc(d.nom)} · ${grpLabel(p)}</span><br>${nAll} question(s) liée(s) à ${esc(probOf(T).court)}<br><span style="color:var(--mut)">cliquer pour ${fOn?"la retirer du filtre":F.size?"ajouter ses questions au filtre":"ne garder que ses questions"} · « ouvrir » pour naviguer</span>`)
        : `<b>${esc(p.nom)}</b><span style="color:${d.couleur}">${esc(d.nom)} · ${grpLabel(p)}</span><br>${nAll} question(s) rangée(s) ici${isLinked?"<br>affichée parce qu'une question visible la concerne":""}<br><span style="color:var(--mut)">cliquer pour ouvrir</span>`;
      const b=mmBox(gN,"t:"+p.code,c2x,ty,c2w,lines,{compact,count:nAll||"",color:fOn?"#8fb8ff":d.couleur,bold:isT||fOn,sel:isT||fOn,off,dash:(isLinked||p.nouvelle)&&!fOn,tags:fOn?[["filtre","#8fb8ff"],...themeTags(p)]:themeTags(p),
        dim:!T&&!isLinked&&!homeQ(p.code).length&&!themeQs(p.code).length, fill:isT||fOn?"#22304a":(isLinked?"#141c28":"#1b2636"),
        onclick: path ? ()=>zoom(d.code,p.code) : T ? ()=>toggleOnly(p.code) : ()=>zoom(d.code,p.code),
        open: (T&&!isT&&!path) ? ()=>zoomTheme(p.code) : null, tip});
      TH[p.code]=b; nodes.push(b); yT=b.y1+(path?5:MM.gapRow);
      if(newType) el("text",{x:c2x+4,y:ty-5,style:"fill:#8a9bb3;font-size:9.5px;font-weight:700;letter-spacing:1px"},gN).textContent=grpLabel(p).toUpperCase();
      if(grp.length){ let qy=qStart;
        grp.forEach((q,i)=>{ const sel=state.sel===q.id, B=bl[i], nk=B.kp?kidsOf(q.id).length:0;
          const qb=mmBox(gN,"q:"+q.id,c3x,qy,c3w,B.lines,{compact:B.compact,fs:11.5,dot:qColor(q),color:sel?"#ffffff":(q.proposition?"#5f718b":d.couleur),dash:q.proposition,sel,tags:tagsOf(q),onclick:()=>qClick(q.id),
            open:B.kp&&!path?()=>toggleKids(q.id):null, openLabel:B.kp?`${state.open.has(q.id)?"▾":"▸"} ${nk} variantes`:null,
            tip:qTip(q)+(B.kp&&!path?`<br><span style="color:var(--mut)">« ${nk} variantes » pour les déplier</span>`:"")+(path?`<br><span style="color:var(--mut)">cliquer pour réafficher toutes les questions</span>`:"")});
          QB[q.id]=qb; if((!T || p.code===T) && linkOn("t:"+p.code,"q:"+q.id)) mmCurve(gE,b.x1,b.cy,c3x,qb.cy,{color:d.couleur,w:1.1,op:.4,a:"t:"+p.code,b:"q:"+q.id});
          let ky=qb.y1+6;
          B.kids.forEach(x=>{ const k=x.k, ks=state.sel===k.id;
            const kb=mmBox(gN,"q:"+k.id,c3x+IND,ky,ccw,x.lines,{fs:11,dot:qColor(k),color:ks?"#ffffff":"#5f718b",fill:"#141c28",dash:k.proposition,sel:ks,tags:kidTags(k),onclick:()=>qClick(k.id),
              tip:qTip(k)+`<br><span style="color:var(--mut)">P : ${esc((k.pico||{}).population||"")}</span>`});
            QB[k.id]=kb; mmCurve(gE,c3x+12,qb.y1,kb.x0,kb.cy,{color:d.couleur,w:1,op:.5,a:"q:"+q.id,b:"q:"+k.id}); ky=kb.y1+6; });
          qy=(B.kids.length?ky-6:qb.y1)+(path?5:MM.gapRow); });
        yQ=qy-(path?5:MM.gapRow)+(path?8:MM.gapQ); }
    });
    yT-=path?5:MM.gapRow;
    const span0=nodes.length?nodes[0].y0:g0, span1=nodes.length?nodes[nodes.length-1].y1:g0+dh, dy=Math.max(g0,(span0+span1)/2-dh/2);
    const isLinkedDom=!isSel, np=nUnits(MQ.filter(q=>q.domaine===d.code));
    const D0=mmBox(gN,"d:"+d.code,0,dy,c1w,dl,{color:d.couleur,bold:isSel,sel:isSel&&!T,fill:isSel?"#22304a":"#101724",textColor:d.couleur,fs:12.5,count:np||"",dash:isLinkedDom,
      onclick:()=>zoom(isSel&&!T&&!path?null:d.code,null),
      tip:`<b>${esc(d.nom)}</b>${esc(d.description||"")}<br>${np} question(s)${isLinkedDom?"<br>affiché parce qu'une question visible le concerne":""}<br><span style="color:var(--mut)">${isSel&&!T?"cliquer pour revenir à tous les domaines":"cliquer pour ouvrir le domaine"}</span>`});
    nodes.forEach((b,i)=>{ if(linkOn("d:"+d.code,"t:"+ps[i].code)) mmCurve(gE,D0.x1,D0.cy,b.x0,b.cy,{color:d.couleur,w:1.3,op:.5,a:"d:"+d.code,b:"t:"+ps[i].code}); });
    yT=Math.max(yT,dy+dh)+MM.gapGroup;
  });
  if(!visQ.length) el("text",{x:c3x+2,y:(TH[T]||{cy:top+40}).cy+4,style:"fill:#5f718b;font-size:12px;font-style:italic"},gN).textContent= all.length?"Aucune question pour ce filtre":"Aucune question rangée ici pour l'instant";
  /* Liens des questions affichées :
     - thématique ouverte → chacune de ses questions : trait plein (rangées ici ou seulement liées) ;
     - autres thématiques de la question (rangement compris) : pointillés, estompés si la thématique est en retrait. */
  visQ.forEach(q=>{
    const B=QB[q.id], sel=state.sel===q.id; if(!B) return;
    if(T && q.problematique!==T && TH[T] && linkOn("t:"+T,"q:"+q.id)) mmCurve(gE,TH[T].x1,TH[T].cy,B.x0,B.cy,{color:probOf(T).dom.couleur,w:sel?2.4:1.3,op:sel?.95:(state.sel?.2:.55),a:"t:"+T,b:"q:"+q.id});
    othersOf(q, T||q.problematique).forEach(s=>{
      if(!TH[s] || !linkOn("t:"+s,"q:"+q.id)) return; const Tb=TH[s], c=probOf(s).dom.couleur;
      mmCurve(gE,B.x0,B.cy,Tb.x1,Tb.cy,{color:c,w:sel?2.4:1.2,op:sel?.9:(state.sel?.15:.5),dash:true,a:"t:"+s,b:"q:"+q.id});
    });
  });
  wireHover(svg);
  const H=Math.max(yT,yQ)+10;
  svg.setAttribute("height",H); svg.setAttribute("viewBox",`0 0 ${Wd} ${H}`);
}
/* Téléphone : trois listes (domaines, thématiques, questions), même logique d'affichage et de filtre. */
function mindPhone(box, banner){
  const {all, visQ, themes, linked, doms, path}=mindScope(), T=state.pfocus;
  const back=path?`<div class="item" data-exit="1" style="margin-bottom:6px"><div><b>← Toutes les questions ${T?"de "+esc(probOf(T).court):"du domaine"}</b><small>question sélectionnée · autres questions accessibles ci-dessous</small></div></div>`:state.focus?`<div class="item" data-md="" style="margin-bottom:6px"><div><b>← Tous les domaines</b></div></div>`:"";
  const dh=`<div class="grp">Domaines</div><div class="list">${doms.map(x=>`<div class="item${x.code===state.focus?" on":""}" data-md="${x.code}" style="border-left:3px ${state.focus&&x.code!==state.focus?"dashed":"solid"} ${x.couleur}"><div><b style="color:${x.couleur}">${esc(x.nom)}</b><small>${nUnits(MQ.filter(q=>q.domaine===x.code))} question(s)${state.focus&&x.code!==state.focus?" · relié à une question affichée":""}</small></div></div>`).join("")}</div>`;
  let th="";
  if(state.focus){
    const ps=doms.flatMap(x=>x.problematiques.filter(p=>themes.has(p.code)).map(p=>probOf(p.code)));
    th=`<div class="grp" style="margin-top:12px">Thématiques${path?" du domaine":T?" · toucher pour ne garder que ses questions":""}</div>${T&&!path&&state.only.size?`<div style="font-size:12px;margin-bottom:6px"><a class="mm-open" data-all="1">✕ retirer le filtre (${state.only.size})</a></div>`:""}<div class="list">${ps.map(p=>{ const l=linked.has(p.code), fOn=T&&!path&&state.only.has(p.code), off=T&&!path&&state.only.size>0&&!fOn;
      const n = path ? nUnits(themeQs(p.code)) : T ? (p.code===T ? all.filter(q=>!othersOf(q,T).length).length : all.filter(q=>othersOf(q,T).includes(p.code)).length) : nUnits(homeQ(p.code));
      return `<div class="item${p.code===T||fOn?" on":""}${off?" off":""}" data-mt="${p.code}" style="border-left:3px ${l?"dashed":"solid"} ${p.dom.couleur}"><div style="flex:1"><b>${l?"↔ ":""}${esc(p.court)}</b><small>${esc(p.dom.court||p.dom.nom)} · ${grpLabel(p)} · ${n} question(s)${fOn?" · filtre":""}</small></div>${T&&!path&&p.code!==T?`<a class="mm-open" data-open="${p.code}">ouvrir ›</a>`:""}</div>`; }).join("")}</div>`;
  }
  const qh=state.focus?`<div class="grp" style="margin-top:12px">${path?"Questions de la thématique":`Questions (${visQ.length}${T?" / "+all.length:""})`}</div><div class="list">${visQ.map(q=>{ const o=(q.liees||[]).filter(s=>s!==T), kp=isParent(q), nk=kp?kidsOf(q.id).length:0;
    const ks=!kp?[]:path?(path.id===q.id?kidsOf(q.id):path.parent===q.id?[path]:[]):(state.open.has(q.id)?kidsOf(q.id):[]);
    return `<div class="item" data-q="${q.id}" style="border-left:3px ${q.proposition?"dashed":"solid"} ${qColor(q)}"><div style="flex:1"><b>${esc(q.titre)}</b><small>${q.hors_rea?'<span style="color:#ffd38a">hors réa</span> · ':""}${q.modifie?'<span style="color:#8fb8ff">modifié</span> · ':""}${esc(probOf(q.problematique).court)}${o.length?" · ↔ "+o.map(s=>`<a data-go="${s}">${esc(probOf(s).court)}</a>`).join(", "):""}</small></div>${kp&&!path?`<a class="mm-open" data-tog="${q.id}">${state.open.has(q.id)?"▾":"▸"} ${nk} variantes</a>`:""}</div>`
      + ks.map(k=>`<div class="item kid" data-q="${k.id}" style="border-left:3px dashed ${qColor(k)}"><div><b>${esc(k.titre)}</b><small>${esc(srcShort(k))} · ${esc((k.pico||{}).population||"")}</small></div></div>`).join(""); }).join("")||`<div class="empty">${all.length?"Aucune question pour ce filtre.":"Aucune question rangée ici pour l'instant."}</div>`}</div>`:"";
  box.innerHTML=banner+back+dh+th+qh;
  if(path){
    box.querySelectorAll("[data-mt]").forEach(n=>n.classList.toggle("compact",!qThemes(path).includes(n.dataset.mt)));
    box.querySelectorAll("[data-q]").forEach(n=>n.classList.toggle("compact",n.dataset.q!==path.id && n.dataset.q!==(parentOf(path)||path).id));
  }
  box.querySelectorAll("[data-md]").forEach(i=>i.onclick=()=>{ const c=i.dataset.md||null; zoom(c&&c===state.focus&&!T&&!path?null:c,null); });
  box.querySelectorAll("[data-mt]").forEach(i=>i.onclick=ev=>{ const c=i.dataset.mt; if(pickEv(ev)) return pick("t:"+c); if(path) zoomTheme(c); else if(T) toggleOnly(c); else zoomTheme(c); });
  box.querySelectorAll("[data-open],[data-go]").forEach(i=>i.onclick=ev=>{ev.stopPropagation(); zoomTheme(i.dataset.open||i.dataset.go);});
  box.querySelectorAll("[data-all]").forEach(i=>i.onclick=()=>{ state.only.clear(); carte(); });
  box.querySelectorAll("[data-q]").forEach(i=>i.onclick=ev=>pickEv(ev)?pick("q:"+i.dataset.q):qClick(i.dataset.q));
  box.querySelectorAll("[data-exit]").forEach(i=>i.onclick=exitPath);
  box.querySelectorAll("[data-tog]").forEach(i=>i.onclick=ev=>{ ev.stopPropagation(); toggleKids(i.dataset.tog); });
  box.querySelectorAll("[data-mt],[data-q]").forEach(i=>{ if(ED.pick.has((i.dataset.mt?"t:":"q:")+(i.dataset.mt||i.dataset.q))) i.classList.add("picked"); });
}

function publicationLink(p, name){
  const url=p.pmid?`https://pubmed.ncbi.nlm.nih.gov/${encodeURIComponent(p.pmid)}/`:p.doi?`https://doi.org/${encodeURIComponent(p.doi)}`:"";
  const title=esc(name||p.titre||p.pub_id);
  return (url?`<a href="${url}" target="_blank" rel="noopener">${title}</a>`:title)+" "+recommendationLink(p);
}
function sourcePassages(value){
  const proofs=[];
  function collect(v){
    if(Array.isArray(v)){v.forEach(collect); return;}
    if(!v||typeof v!=="object") return;
    if(typeof v.passage==="string"){proofs.push(v); return;}
    if(v.requete){proofs.push(v); return;}
    Object.values(v).forEach(collect);
  }
  collect(value);
  const seen=new Set();
  return proofs.filter(p=>{const key=JSON.stringify([p.document,p.reference_id,p.sha256,p.debut,p.fin,p.passage,p.requete]); if(seen.has(key)) return false; seen.add(key); return true;}).map(p=>{
    const where=[p.section,p.enonce?`Énoncé ${p.enonce}`:"",p.reference_id?`Réf. ${p.reference_id}`:"",p.ligne?`Ligne ${p.ligne}`:"",p.champ].filter(Boolean).map(esc).join(" · ");
    return p.passage?`<p><small>${where}</small></p><blockquote>${esc(p.passage)}</blockquote>`:`<p><small>Requête PubMed</small><br>${esc(p.requete)}</p>`;
  }).join("");
}
function documentaryBibliography(q){
  const groups=new Map();
  (q.bibliographie_source||[]).forEach(p=>{if(!groups.has(p.source_pub_id)) groups.set(p.source_pub_id,[]); groups.get(p.source_pub_id).push(p);});
  const states={non_evalue:"Évaluation à venir",propose:"Évaluation à venir",a_reexaminer:"À réévaluer",accepte:"Rattachement accepté",a_evaluer:"Rattachement accepté · résultats à évaluer",interprete:"Résultats interprétés",rejete:"Non retenue pour cette question",en_conflit:"Pertinence indéterminée"};
  return [...groups.values()].map(pubs=>{
    const source=pubs[0].source;
    return `<section class="sec"><h4>Publications citées dans ${esc(source.nom)} pour cette question (${pubs.length})</h4>
      <p><small>Bibliographie identifiée dans l’argumentaire de ${publicationLink(source,source.nom)}. L’évaluation clinique enrichit ces références lors du traitement automatique de la source.</small></p>
      <div class="list">${pubs.map(p=>`<div class="item"><div><b>${publicationLink(p)}</b> <button type="button" class="lit-link" data-lit-pub="${esc(p.pub_id)}">Voir la fiche</button>
        <small>${[p.revue,p.annee].filter(Boolean).map(esc).join(" · ")}</small>
        <span class="pill">${esc(states[p.evaluation.etat]||"Évaluation à venir")}</span>
        ${(p.preuves||[]).some(e=>e.portee==="section_partagee")?'<small>Référence citée dans un argumentaire commun à plusieurs énoncés.</small>':""}
        ${p.evaluation.pertinence?`<small>Portée ${esc(p.evaluation.pertinence)}</small>`:""}
        ${p.evaluation.justification?`<p><small>${esc(p.evaluation.justification)}</small></p>`:""}
        ${p.statut_tri==="exclu"?`<small>Exclue du corpus${p.motif_exclusion?` · ${esc(p.motif_exclusion)}`:""}</small>`:""}
        <details><summary>Pourquoi cette référence figure ici</summary>${sourcePassages(p.preuves)}</details>
      </div></div>`).join("")}</div></section>`;
  }).join("");
}
function dossierCard(q, section="tout"){
  const d=q.dossier;
  if(!d) return "";
  const n=d.etats||{}, accepted=(n.a_evaluer||0)+(n.interprete||0)+(n.accepte||0);
  const synth=d.synthese, current=synth&&synth.actualisee;
  const state=d.a_traiter?"Évaluation documentaire en cours":d.total?"Couples examinés · synthèse à consulter":"Évaluation documentaire à venir";
  const searches=(d.recherches||[]).map(r=>`<p>${esc(r.resultats)} résultats PubMed · du ${esc(r.depuis)} au ${esc(r.jusqua)}${r.validee===false?' · stratégie à évaluer':''}<details><summary>Stratégie et couverture</summary><code>${esc(r.requete)}</code><p>${esc(r.rappel_citations_source?.limite||'Exhaustivité clinique non établie.')}</p></details></p>`).join("");
  const sources=(q.sources_question||[]).filter(s=>s.enonce).filter((s,i,a)=>a.findIndex(x=>x.enonce_id===s.enonce_id)===i);
  const sourceHtml=sources.map(s=>`<div class="item"><div><b>${esc(s.pub_id)} · ${esc(s.localisation)}</b><blockquote>${esc(s.enonce.texte)}</blockquote><small>Force : ${esc(({forte:"forte",faible:"faible / conditionnelle",avis_experts:"avis d’experts",pas_de_reco:"pas de recommandation"})[s.enonce.force]||"non extraite")} · Certitude : ${esc(({elevee:"élevée",moderee:"modérée",faible:"faible",tres_faible:"très faible"})[s.enonce.certitude_grade]||"non extraite")}</small><details><summary>Provenance de l’énoncé</summary>${esc(s.enonce.provenance)}</details></div></div>`).join("");
  const synthesisHtml=current?`${synth.constats.map(c=>`<p><b>${esc({recommandation:'Recommandation source',protocole:'Protocole',resultat:'Résultats',applicabilite:'Applicabilité'}[c.nature]||c.nature)}</b> · ${esc(c.texte)}</p><details><summary>Passages justificatifs</summary>${c.preuves.map(p=>{const part=synth.parties[p.partie];return `<p>${esc(part.pub_id)} · ${esc(part.champ)}</p><blockquote>${esc(p.extrait)}</blockquote>`;}).join('')}</details>`).join('')}<p><b>Limites</b></p><ul>${synth.limites.map(l=>`<li>${esc(l)}</li>`).join('')}</ul><p><b>Prochaines actions</b></p><ul>${synth.prochaines_actions.map(l=>`<li>${esc(l)}</li>`).join('')}</ul><small>${esc(synth.nature)} · ${esc(synth.date)} · état : ${esc(synth.etat)}</small>`:
    `<p>${synth?'Synthèse à actualiser : les documents ou décisions ont changé.':'Synthèse clinique non réalisée.'}</p><p>Prochaine étape : ${d.a_traiter?'évaluer les couples en attente puis produire la synthèse sourcée.':'produire ou reprendre la synthèse sourcée des résultats et de leurs limites.'}</p>`;
  const etat=`<section class="sec lit-dossier-status"><h4>État du dossier</h4><p><b>${state}</b></p><p>${d.total} couples documentés · ${accepted} rattachement(s) accepté(s) · ${n.rejete||0} rejeté(s) · ${n.en_conflit||0} pertinence(s) indéterminée(s) · ${d.a_traiter} à traiter.</p><details><summary>Dates et périmètre de recherche</summary><p><small>Dernière décision : ${esc(d.date_decision||'non datée')}. ${esc(d.limite)}</small></p>${searches||'<p>Période et couverture de recherche non documentées dans les rapports disponibles.</p>'}</details></section>`;
  const source=sourceHtml?`<section class="sec"><h4>Recommandation ou énoncé source</h4>${sourceHtml}<small>Texte de la source ; sa présence ne vaut pas synthèse actualisée des preuves.</small></section>`:'';
  const synthese=`<section class="sec lit-synthesis"><h4>Synthèse des résultats et limites</h4>${synthesisHtml}</section>${(d.acces||[]).length?`<details class="sec"><summary>Accès aux documents et argumentaires antérieurs</summary>${d.acces.map(a=>`<p><b>${esc(a.pub_id)}</b> · ${esc(a.etat)} · ${a.sections_retenues} section(s) retenue(s)</p>`).join('')}<small>Les textes ouverts des recommandations antérieures sont recherchés ; les accès manquants restent explicites.</small></details>`:''}`;
  return section==='etat'?etat:section==='synthese'?synthese:etat+source+synthese;
}
function studyRecord(p,q){
  const record=q.dossier?.publications?.find(r=>r.pub_id===p.pub_id);
  if(!record)return '';
  const facts=Object.entries(record.faits||{}).filter(([k,v])=>k!=='pub_id'&&v);
  return `<small>Tri de la publication : ${esc(record.statut_tri)} · Portée : ${esc(record.pertinence||'non précisée')}</small><details><summary>Faits disponibles et documentation</summary>${facts.length?`<dl>${facts.map(([k,v])=>`<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>`:'<p>Fiche scientifique structurée non complétée ; consulter les résultats sourcés dans la synthèse.</p>'}<p>${record.documents.length} passage(s) disponible(s). Un résumé ne remplace pas une évaluation méthodologique du texte intégral.</p></details>`;
}
function rejectedDecisions(q){
  const rejected=(q.dossier?.decisions||[]).filter(d=>d.etat==='rejete');
  return rejected.length?`<details class="sec"><summary>Publications non retenues pour cette question (${rejected.length})</summary><p>Un rejet concerne ce couple ; il ne supprime pas une citation faite par la source.</p>${rejected.map(p=>`<div class="item"><div><b>${publicationLink(p)}</b> <button type="button" class="lit-link" data-lit-pub="${esc(p.pub_id)}">Voir la fiche</button><p>${esc(p.justification||'Motif non documenté')}</p><small>${esc(p.date)}</small><details><summary>Justification documentaire du rejet</summary>${p.preuves_rejet?.length?sourcePassages(p.preuves_rejet):'Passage exact du rejet non exposé dans les données historiques ; motif conservé ci-dessus.'}</details></div></div>`).join('')}</details>`:'';
}
function relationsCard(q){
  const label=publicationLink;
  const documented=new Set((q.bibliographie_source||[]).map(p=>p.pub_id));
  const conflicts=(q.publications_en_conflit||[]).filter(p=>!documented.has(p.pub_id));
  const pending=(q.publications_a_evaluer||[]).filter(p=>!documented.has(p.pub_id)), candidates=(q.candidats_publications||[]).filter(p=>!documented.has(p.pub_id));
  const readings=q.lectures_pico||[];
  const readingHtml=readings.length?`<details class="sec"><summary>Comparaisons PICO · dernier pilote (${readings.length})</summary><p><small>Lectures automatiques datées ; consulter les sources avant une décision scientifique.</small></p>${readings.map(p=>`<details><summary>${esc(p.pub_id)} · ${esc(p.decision)} · ${esc(p.date)}</summary><p>${label(p)}</p>${Object.entries(p.lecture.axes).map(([axis,a])=>`<p><b>${esc(axis)} : ${esc(a.etat)}</b><br>${esc(p.lecture.pico_publication[axis]||"")}<br><small>${esc(a.raison)}</small>${(a.citations||[]).map(c=>`<blockquote>${esc(c.extrait)}</blockquote>`).join("")}</p>`).join("")}${p.lecture.restrictions.map(r=>`<p>Portée : ${esc(r)}</p>`).join("")}${p.lecture.motifs_ambiguite.map(r=>`<p>À préciser : ${esc(r)}</p>`).join("")}${p.texte_integral?`<p>${esc(p.texte_integral)}</p>`:""}${p.contre_lecture?`<p><small>Contre-lecture : ${esc(p.contre_lecture.decision)}</small></p>`:""}</details>`).join("")}</details>`:"";
  const statements=q.dossier?[]:(q.sources_question||[]).filter(s=>s.enonce).filter((s,i,a)=>a.findIndex(x=>x.enonce_id===s.enonce_id)===i);
  return `${documentaryBibliography(q)}${conflicts.length?`<div class="sec"><h4>Publications à pertinence indéterminée (${conflicts.length})</h4><p>Placement provisoire ; compléter les documents ou préciser le PICO avant réévaluation. Ces publications ne contribuent pas aux résultats comparatifs.</p>${conflicts.map(p=>`<p>${label(p)}<br><small>${esc(p.justification)}</small></p>`).join("")}</div>`:""}${statements.length?`<details class="sec"><summary>Énoncés conservés (${statements.length})</summary>${statements.map(s=>`<p><b>${esc(s.pub_id)} · ${esc(s.localisation)}</b><br>${esc(s.enonce.texte)}<br><small>${esc(s.enonce.provenance)}</small></p>`).join("")}</details>`:""}${pending.length?`<div class="sec"><h4>Rattachements acceptés · résultats à évaluer (${pending.length})</h4>${pending.map(p=>`<p>${label(p)}<br><small>${esc(p.justification)}</small></p>${studyRecord(p,q)}`).join("")}</div>`:""}
    ${rejectedDecisions(q)}${readingHtml}${candidates.length?`<details class="sec"><summary>Autres publications candidates (${candidates.length})</summary>${candidates.map(p=>`<div class="item"><div><b>${label(p)}</b><small>${Object.entries(p.evaluation_pico).map(([k,v])=>esc(k)+" : "+esc(v)).join(" · ")}</small><details><summary>Passages sources</summary>${sourcePassages(p.preuves)}</details></div></div>`).join("")}</details>`:""}`;
}

/* ---------------- Detail ---------------- */
function pips(v,max,color){ let h='<div class="pips">'; for(let i=0;i<max;i++) h+=`<span class="pip" style="${v!=null&&i<v?`background:${color}`:""}"></span>`; return h+"</div>"; }
function laneOf(t){ return t.type==="rct_pilote"?"rct":(t.type||"rct"); }
function histSvg(q){
  const st=(q.essais_cles||[]).map(t=>({...t,lane:laneOf(t)})), rc=(q.recommandations||[]).map(r=>({acronyme:r.societe, annee:r.annee, lane:"reco", reco:r}));
  const all=[...st,...rc].filter(t=>t.annee); if(!all.length) return '<div class="empty">Aucun résultat interprété dans cette frise ; consulter les rattachements et la synthèse du dossier.</div>';
  const Wd=Math.max(320,document.getElementById("detail").clientWidth-36), pl=96, pr=14, lh=36, H=LANES.length*lh+22;
  const ys=all.map(t=>t.annee), y0=Math.min(...ys)-1, y1=Math.max(...ys, TODAY.getFullYear())+1;
  const X=y=>pl+(Wd-pl-pr)*(y-y0)/(y1-y0), maxN=Math.max(300,...st.map(t=>t.n||0));
  let s=`<svg width="${Wd}" height="${H}" style="display:block">`;
  LANES.forEach((L,i)=>{ const y=i*lh+lh/2+6; s+=`<line x1="${pl}" x2="${Wd-pr}" y1="${y}" y2="${y}" stroke="#22304a"/><text x="${pl-8}" y="${y+4}" text-anchor="end" style="fill:${L.c};font-size:10.5px">${L.l}</text>`; });
  const step=(y1-y0)>30?10:5; for(let y=Math.ceil(y0/step)*step;y<=y1;y+=step) s+=`<text x="${X(y)}" y="${H-3}" text-anchor="middle" style="fill:#5f718b;font-size:10px">${y}</text><line x1="${X(y)}" x2="${X(y)}" y1="0" y2="${H-14}" stroke="#1c2738"/>`;
  const xt=X(TODAY.getFullYear()+TODAY.getMonth()/12); s+=`<line x1="${xt}" x2="${xt}" y1="0" y2="${H-14}" stroke="#4c8dff" stroke-dasharray="3 3"/>`;
  const used={};
  all.sort((a,b)=>a.annee-b.annee).forEach(t=>{
    const li=LANES.findIndex(L=>L.k===t.lane), L=LANES[li]||LANES[2]; const y=li*lh+lh/2+6, x=X(t.annee);
    const key=li+"-"+Math.round(x/46); const off=(used[key]=(used[key]||0)+1)-1;
    if(t.lane==="reco"){ s+=`<rect x="${x-6}" y="${y-6}" width="12" height="12" transform="rotate(45 ${x} ${y})" fill="${L.c}"><title>${esc(t.reco.societe)} ${t.annee} : ${esc(t.reco.texte_court)} (${esc(t.reco.force)})</title></rect>`; }
    else{
      const r=t.n?4+9*Math.sqrt(t.n/maxN):5, url=t.pmid?`https://pubmed.ncbi.nlm.nih.gov/${t.pmid}/`:"#";
      s+=`<a href="${url}" target="_blank"><circle cx="${x}" cy="${y}" r="${r}" fill="${RES[t.resultat]||"#8592a6"}" stroke="${L.c}" stroke-width="2"><title>${esc(t.acronyme)} ${t.annee}${t.n?" · n="+fmt(t.n):""} · ${esc(t.resultat)}${t.note?" · "+esc(t.note):""}</title></circle></a>`;
    }
    s+=`<text x="${x}" y="${y-(t.lane==="reco"?9:13)-off*10}" text-anchor="middle" style="fill:#e7edf5;font-size:10px;font-weight:600">${esc(t.acronyme).slice(0,16)}</text>`;
  });
  return s+"</svg>";
}
function spark(obj, color, w=150, h=34){
  if(!obj) return ""; const ks=Object.keys(obj).sort(), vs=ks.map(k=>obj[k]||0), mx=Math.max(1,...vs);
  const bw=w/ks.length; let s=`<svg width="${w}" height="${h}" style="display:block">`;
  vs.forEach((v,i)=>{ const bh=Math.max(1,(h-12)*v/mx); s+=`<rect x="${i*bw+1}" y="${h-10-bh}" width="${Math.max(1,bw-2)}" height="${bh}" fill="${color}" opacity="${i===vs.length-1?.45:.9}"><title>${ks[i]} : ${v} publications</title></rect>`; });
  return s+`<text x="0" y="${h-1}" style="fill:#5f718b;font-size:9px">${ks[0]}</text><text x="${w}" y="${h-1}" text-anchor="end" style="fill:#5f718b;font-size:9px">${ks[ks.length-1]}</text></svg>`;
}
function landscape(q){
  const pm=q.pubmed||{}, c=pm.comptes; if(!c || !Object.keys(c).length) return '<div class="empty">Comptages du paysage bibliographique non calculés ; consulter séparément la période et les résultats de recherche du dossier.</div>';
  const mx=Math.max(1,...TYPES.map(t=>c[t.k]||0));
  const rows=TYPES.map(t=>`<span style="color:var(--mut)">${t.l}</span><span class="bar" style="width:${Math.max(2,100*Math.sqrt((c[t.k]||0)/mx))}%;background:${t.c}"></span><span style="text-align:right;font-variant-numeric:tabular-nums">${fmt(c[t.k])}</span>`).join("");
  const r=pm.rappel||{}; const rOk=r.total && r.trouves===r.total;
  return `<div style="display:grid;grid-template-columns:1fr auto;gap:14px;align-items:end"><div class="pyr">${rows}</div><div><div style="font-size:11px;color:var(--mut);margin-bottom:2px">publications / an</div>${spark(pm.par_annee,"#4c8dff")}</div></div>
    <div style="font-size:12px;margin-top:8px;color:var(--mut)">Total PubMed : <b style="color:var(--fg)">${fmt(c.total)}</b> · recherche du ${esc(pm.date||"?")} ·
    exhaustivité : ${r.total?`<b class="${rOk?"ok":"ko"}">rappel ${r.trouves}/${r.total}</b>${rOk?" ✓":" : requête à élargir (manque "+(r.manquants||[]).join(", ")+")"}`:"pas d'étude clé pour tester le rappel"}
    <details style="margin-top:4px"><summary style="cursor:pointer">requête PubMed</summary><code style="font-size:11px;word-break:break-all;color:#c6d2e3">${esc(pm.requete)}</code> · <a target="_blank" href="https://pubmed.ncbi.nlm.nih.gov/?term=${encodeURIComponent(pm.requete||"")}">ouvrir dans PubMed ↗</a></details></div>`;
}
function themeCard(code){
  const T=probOf(code), d=T.dom, home=units(homeQ(code)), lin=units(themeQs(code)).filter(q=>q.problematique!==code);
  const rel=new Map(); themeQs(code).forEach(q=>othersOf(q,code).forEach(c=>rel.set(c,(rel.get(c)||0)+1)));
  const item=q=>`<div class="item" data-q="${q.id}" style="${q.proposition?"border-style:dashed":""}"><span class="ic">${q.proposition?"◌":(SENS[q.sens]||"?")}</span><div><b>${esc(q.titre)}</b><small>${isParent(q)?`<span style="color:#8fb8ff">${kidsOf(q.id).length} variantes</span> · `:""}${q.hors_rea?'<span style="color:#ffd38a">hors réa</span> · ':""}${isParent(q)?esc(kidsOf(q.id).map(srcShort).filter((x,i,a)=>a.indexOf(x)===i).join(", ")):q.proposition?esc(q.source||""):esc((ST[q.statut]||{}).l||"")}${othersOf(q,code).length?" · ↔ "+othersOf(q,code).map(s=>esc(probOf(s).court)).join(", "):""}</small></div></div>`;
  return `<div class="path"><a style="color:${d.couleur};cursor:pointer" data-zd="${d.code}">${esc(d.nom)}</a> › ${grpLabel(T)}</div><h2>${esc(T.nom)}</h2>
   <div style="display:flex;gap:16px;font-size:13px;color:var(--mut);margin-bottom:8px;flex-wrap:wrap"><span><b style="color:var(--fg);font-size:20px">${home.length}</b> rangées ici</span><span><b style="color:var(--fg);font-size:20px">${lin.length}</b> liées depuis d'autres thématiques</span><span><b style="color:var(--fg);font-size:20px">${rel.size}</b> thématiques reliées</span></div>
   ${decTheme(code).length?`<div class="sec"><h4>Historique</h4><div style="font-size:12.5px;line-height:1.7">${decTheme(code).map(x=>themeLine(x)+(((x.conflit||"").split("|").filter(v=>v&&v!=="vote_echoue")).length?` · <b style="color:var(--s3)">⚠ conflit avec votre décision</b>`:"")).join("<br>")}</div></div>`:""}
   <div class="sec"><h4>Questions rangées ici (${home.length})</h4><div class="list">${home.map(item).join("")||'<div class="empty">Aucune.</div>'}</div></div>
   ${lin.length?`<div class="sec"><h4>Questions d'autres thématiques liées à ${esc(T.court)} (${lin.length})</h4><div class="list">${lin.map(item).join("")}</div></div>`:""}
   ${rel.size?`<div class="sec"><h4>Thématiques reliées</h4><div class="chips">${[...rel].sort((a,b)=>b[1]-a[1]).map(([c,n])=>{ const p=probOf(c); return `<span class="chip" data-mt="${c}" style="border-color:${p.dom.couleur}"><span class="dot" style="background:${p.dom.couleur}"></span>${esc(p.court)} <span style="color:var(--mut)">${n}</span></span>`; }).join("")}</div></div>`:""}`;
}
function propCard(q){
  const d=domOf(q.domaine), p=probOf(q.problematique), kids=kidsOf(q.id), par=parentOf(q);
  const sit=(q.liees||[]).map(s=>{ const t=probOf(s); return `<span class="chip" data-mt="${s}" style="border-color:${t.dom.couleur}"><span class="dot" style="background:${t.dom.couleur}"></span>${esc(t.court)}</span>`; }).join("");
  return `<div class="path"><span class="idchip">${esc(q.id)}</span> &nbsp;<a style="color:${d.couleur};cursor:pointer" data-zd="${d.code}">${esc(d.nom)}</a> › <a style="cursor:pointer" data-mt="${p.code}">${esc(p.nom)}</a></div>
    ${par?`<div style="font-size:12.5px;margin:2px 0 4px">Variante de <a class="mm-open" data-q="${par.id}">« ${esc(par.titre)} »</a></div>`:""}
    <h2>${esc(q.titre)}</h2>${dossierCard(q)}
    <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">${kids.length?`<span class="badge ghost" style="color:#8fb8ff;border-color:#2c4a7a">Question parent · ${kids.length} variantes</span>`:""}<span class="badge ghost">${q.etat_question==="proposee"?"Question proposée":"Question suivie"}</span><span class="badge ghost">${esc(publicationSummary(q))}</span><span class="badge ghost">Maturité non évaluée</span>${q.hors_rea?'<span class="badge ghost" style="color:#ffd38a;border-color:#6b5426">Hors réanimation</span>':""}${q.modifie?'<span class="badge ghost" style="color:#8fb8ff;border-color:#2c4a7a">Liens modifiés (non exportés dans les données)</span>':""}</div>
    ${kids.length?`<div class="sec"><h4>Variantes (même décision, population ou recommandation différente)</h4><div class="list">${kids.map(k=>`<div class="item" data-q="${k.id}"><span class="ic">◌</span><div><b>${esc(k.titre)}</b><small>${esc(srcShort(k))} · P : ${esc(k.pico.population)}</small></div></div>`).join("")}</div><div style="font-size:11.5px;color:var(--mut)">Chaque variante aura son propre niveau de preuve ; la question parent en fera la synthèse.</div></div>`:""}
    <dl class="pico"><dt>P</dt><dd>${esc(q.pico.population)}</dd><dt>I</dt><dd>${esc(q.pico.intervention)}</dd><dt>C</dt><dd>${esc(q.pico.comparateur)}</dd></dl>
    ${q.note?`<div class="warn">${esc(q.note)}</div>`:""}
    ${sit?`<div class="sec"><h4>Thématiques liées</h4><div class="chips">${sit}</div></div>`:""}
    ${decOf(q.id).length?`<div class="sec"><h4>Historique des liens</h4><div style="font-size:12.5px;line-height:1.7">${decOf(q.id).map(decLine).join("<br>")}</div></div>`:""}
    <div class="sec"><h4>Origine</h4><div style="font-size:13px">${esc(q.source)}</div></div>`;

}
function domainCard(code){
  const d=domOf(code), qs=units(MQ.filter(q=>q.domaine===code));
  const ps=d.problematiques.filter(p=>BROWSE.empty||themeQs(p.code).length);
  return `<div class="path" style="color:${d.couleur}">DOMAINE</div><h2>${esc(d.nom)}</h2>
    <p>${qs.length} questions cliniques · ${ps.length} thématiques affichées</p>
    ${GROUPES.map(g=>{const gp=ps.filter(p=>grpOf(p)===g.k); return gp.length?`<div class="grp">${esc(g.l)}</div><div class="chips">${gp.map(p=>`<button class="chip" type="button" data-mt="${esc(p.code)}">${esc(p.court)} <small>${nUnits(themeQs(p.code))}</small></button>`).join("")}</div>`:"";}).join("")}`;
}

function detail(){
  const box=document.getElementById("detail");
  box.hidden=false;
  const q=MQ.find(x=>x.id===state.sel);
  if(q)box.innerHTML=questionPage(q);
  else if(state.pfocus)box.innerHTML=themeCard(state.pfocus);
  else if(state.focus)box.innerHTML=domainCard(state.focus);
  else {box.hidden=true;return;}
  box.querySelectorAll("[data-q]").forEach(el=>el.onclick=()=>select(el.dataset.q));
  box.querySelectorAll("[data-mt]").forEach(el=>el.onclick=()=>zoomTheme(el.dataset.mt));
  box.querySelectorAll("[data-zd]").forEach(el=>el.onclick=()=>zoom(el.dataset.zd,null));
  box.closest?.('.grid')?.classList.toggle('question-wide',!!q&&questionUI(q).wide);
  if(q)wireQuestion(box,q);
}

/* ---------------- Matrix (paysage) ---------------- */
function matrix(){
  const qs=visibleQ().filter(q=>q.pubmed&&q.pubmed.comptes).sort((a,b)=>a.id.localeCompare(b.id));
  document.getElementById("mxTitle").textContent="Paysage de la recherche : de la physiologie à la recommandation"+(state.focus?" · "+domOf(state.focus).nom:"");
  document.getElementById("mxLegend").innerHTML=TYPES.map(t=>`<span><span class="dot" style="background:${t.c}"></span>${t.l}</span>`).join("")+`<span style="margin-left:auto">publications PubMed (ordre de grandeur) · intensité ∝ log</span>`;
  if(!qs.length){ document.getElementById("matrix").innerHTML='<div class="empty">Aucune question visible avec un paysage calculé.</div>'; return; }
  const mx={}; TYPES.forEach(t=>mx[t.k]=Math.max(1,...qs.map(q=>q.pubmed.comptes[t.k]||0)));
  const cell=(v,t)=>{ const a=v?0.15+0.85*Math.log10(1+v)/Math.log10(1+mx[t.k]):0; return `<span class="cell" style="background:${t.c}${Math.round(a*255).toString(16).padStart(2,"0")};color:${a>.55?"#0d1117":"#e7edf5"}">${fmt(v)}</span>`; };
  let h=`<table class="mx"><thead><tr><th>Question</th><th>Statut</th>${TYPES.map(t=>`<th style="color:${t.c}">${t.l.split(" ")[0]}</th>`).join("")}<th>Total</th><th>Dynamique (15 ans)</th><th>Rappel</th></tr></thead><tbody>`;
  qs.forEach(q=>{ const c=q.pubmed.comptes, r=q.pubmed.rappel||{}, s=ST[q.statut]||{hex:"#888",l:""};
    h+=`<tr data-q="${q.id}"><td class="q" title="${esc(q.titre)}"><span class="dot" style="background:${domOf(q.domaine).couleur};width:7px;height:7px"></span> ${esc(q.titre)}</td><td><span class="dot" style="background:${s.hex}" title="${s.l}"></span></td>${TYPES.map(t=>`<td>${cell(c[t.k],t)}</td>`).join("")}<td style="color:var(--mut)">${fmt(c.total)}</td><td>${spark(q.pubmed.par_annee,domOf(q.domaine).couleur,120,26)}</td><td>${r.total?`<span class="${r.trouves===r.total?"ok":"ko"}">${r.trouves}/${r.total}</span>`:"—"}</td></tr>`; });
  document.getElementById("matrix").innerHTML=h+"</tbody></table>";
  document.querySelectorAll("#matrix tr[data-q]").forEach(r=>r.onclick=()=>select(r.dataset.q));
}

/* ---------------- Bars ---------------- */
function bars(){
  const box=document.getElementById("bars"); let h="";
  const ds=state.focus?[domOf(state.focus)]:DOMS;
  const max=Math.max(3,...P.map(p=>Q.filter(q=>q.problematique===p.code).length));
  ds.forEach(d=>{
    const qs=Q.filter(q=>q.domaine===d.code), idx=resolution(qs), cov=d.problematiques.filter(p=>qs.some(q=>q.problematique===p.code)).length;
    h+=`<div class="dom"><div class="domhead" data-zd="${d.code}"><span class="dot" style="background:${d.couleur}"></span><b>${esc(d.nom)}</b><span style="color:var(--mut);font-size:12px">${qs.length} q. · ${cov}/${d.problematiques.length} thématiques</span><span class="idx" title="Part pondérée des questions dont la réponse est connue (établi/renversé 100 %, consensus 75 %, débat 40 %, ouvert 20 %)">résolution <b style="color:var(--fg)">${idx??"—"}${idx!=null?" %":""}</b></span></div>
      <div class="idxbar"><i style="width:${idx||0}%;background:linear-gradient(90deg,${d.couleur},#1fb36b)"></i></div>`;
    d.problematiques.forEach((p,i)=>{
      if(i===0 || grpOf(p)!==grpOf(d.problematiques[i-1])) h+=`<div class="grp">${grpLabel(p)}</div>`;
      const pq=Q.filter(q=>q.problematique===p.code);
      h+=`<div class="prow"><span class="lab" title="${esc(p.nom)}" data-zp="${p.code}" data-zd="${d.code}">${esc(p.court)}</span>`;
      h+= pq.length ? `<div class="stack" style="width:${Math.max(14,100*pq.length/max)}%">`+ORDER.map(s=>{const k=pq.filter(q=>q.statut===s); return k.length?`<i style="flex:${k.length};background:${ST[s].hex}" title="${ST[s].l} : ${k.map(q=>esc(q.titre)).join(" | ")}" data-q="${k[0].id}"></i>`:""}).join("")+`</div><span style="color:var(--mut);text-align:right">${pq.length}</span></div>`
                    : `<div class="hatch"><span class="empty">non cartographiée</span></div><span></span></div>`;
    });
    h+="</div>";
  });
  box.innerHTML=h;
  box.querySelectorAll(".stack i").forEach(i=>i.onclick=()=>select(i.dataset.q));
  box.querySelectorAll(".domhead").forEach(i=>i.onclick=()=>zoom(i.dataset.zd,null));
  box.querySelectorAll("[data-zp]").forEach(i=>i.onclick=()=>zoom(i.dataset.zd,i.dataset.zp));
}

/* ---------------- Veille & watch ---------------- */
function veille(){
  const box=document.getElementById("veille");
  if(!V){ box.innerHTML='<div class="empty">Aucune veille encore lancée.</div>'; return; }
  const pt=V.par_type||{};
  box.innerHTML=`<div style="display:flex;gap:16px;font-size:13px;color:var(--mut);margin-bottom:8px;flex-wrap:wrap">
     <span><b style="color:var(--fg);font-size:20px">${V.n}</b> publications (${V.jours} j)</span>
     <span><b style="color:var(--s5);font-size:20px">${V.n_appariees}</b> rattachées</span>
     <span title="Requêtes absentes ou ne retrouvant pas ces publications ; pertinence à examiner"><b style="color:#ffd38a;font-size:20px">${V.n_orphelines}</b> non appariées</span>
     <span style="margin-left:auto;font-size:12px">${pt.rct||0} RCT · ${pt.ma||0} MA · ${pt.reco||0} recos</span></div>
   ${V.appariement&&!V.appariement.complet?`<p style="color:var(--mut)">${V.appariement.questions_avec_requete}/${V.appariement.questions_total} questions avec une stratégie de recherche.</p>`:""}
   <div class="list">${(V.appariees||[]).slice(0,5).map(a=>`<div class="item" data-q="${a.questions[0]}"><span class="ic">🔗</span><div><b>${esc(a.titre)}</b><small>${esc(a.revue)} · ${esc(a.type)} → ${a.questions.map(esc).join(", ")}</small></div></div>`).join("")}</div>
   <details style="margin-top:8px"><summary style="cursor:pointer;color:var(--mut);font-size:12.5px">Publications non appariées à examiner (${V.n_orphelines})</summary><div class="list" style="margin-top:6px">${(V.orphelines||[]).slice(0,25).map(o=>`<a class="item" href="https://pubmed.ncbi.nlm.nih.gov/${o.pmid}/" target="_blank" style="color:inherit;text-decoration:none"><span class="ic">◌</span><div><b>${esc(o.titre)}</b><small>${esc(o.revue)} · ${esc(o.type)}</small></div></a>`).join("")}</div></details>
   <div style="font-size:11.5px;color:var(--mut2);margin-top:6px">Rapport : ${esc(V.rapport)} · ${esc(V.date)}</div>`;
  box.querySelectorAll(".item[data-q]").forEach(i=>i.onclick=()=>select(i.dataset.q));
}
function watch(){
  const items=[], lim=new Date(TODAY); lim.setFullYear(lim.getFullYear()+1);
  visibleQ().forEach(q=>{
    const fl=q.drapeaux||{}, r=q.pubmed&&q.pubmed.rappel;
    if(fl.divergence_FR_INT) items.push([q,"🚩","Recommandations FR et internationales divergentes",0]);
    if(fl.reco_obsolete) items.push([q,"⏳","Recommandation dépassée par un essai plus récent",1]);
    if(q.statut_calcule&&q.statut_calcule!==q.statut) items.push([q,"⚖︎",`Statut proposé ≠ grille (${(ST[q.statut_calcule]||{}).s})`,2]);
    if(r&&r.total&&r.trouves<r.total) items.push([q,"🔍",`Requête PubMed incomplète : rappel ${r.trouves}/${r.total}`,2]);
    if((q.scores||{}).activite==="brûlante") items.push([q,"🔥","Activité de recherche brûlante",3]);
    const sn=ongoing(q).filter(e=>e.fin_prevue&&new Date(e.fin_prevue)<=lim); if(sn.length) items.push([q,"📅",`Résultats attendus : ${sn.map(e=>e.acronyme||e.nct).join(", ")}`,4]);
  });
  items.sort((a,b)=>a[3]-b[3]);
  const box=document.getElementById("watch");
  box.innerHTML=items.slice(0,9).map(([q,ic,t])=>`<div class="item" data-q="${q.id}"><span class="ic">${ic}</span><div><b>${esc(q.titre)}</b><small>${esc(t)}</small></div></div>`).join("")||'<div class="empty">Rien à signaler.</div>';
  box.querySelectorAll(".item").forEach(i=>i.onclick=()=>select(i.dataset.q));
}

/* ---------------- Timeline ---------------- */
function timeline(){
  const svg=document.getElementById("timeline"); svg.innerHTML="";
  const Wd=svg.parentElement.clientWidth-32;
  const map=new Map(); Q.filter(q=>!state.focus||q.domaine===state.focus).forEach(q=>ongoing(q).forEach(e=>{ if(!e.fin_prevue) return; const m=map.get(e.nct)||{...e,qs:[]}; m.qs.push(q); map.set(e.nct,m); }));
  const T=[...map.values()].map(e=>({...e,date:new Date(e.fin_prevue.length===7?e.fin_prevue+"-15":e.fin_prevue),dom:e.qs[0].domaine}));
  if(!T.length){ svg.setAttribute("width",Wd); svg.setAttribute("height",30); el("text",{x:10,y:20,style:"fill:#5f718b;font-size:12px"},svg).textContent="Aucun grand essai en cours suivi pour cette sélection."; return; }
  const t0=new Date(TODAY.getFullYear(),TODAY.getMonth()-6,1), t1=new Date(Math.min(Math.max(...T.map(e=>+e.date),+TODAY+3*365*864e5),+new Date(2034,0,1)));
  const pl=150, pr=20, X=d=>pl+(Wd-pl-pr)*(Math.min(+d,+t1)-+t0)/(+t1-+t0);
  const lanes=DOMS.filter(d=>T.some(e=>e.dom===d.code)), laneH=64, H=lanes.length*laneH+30;
  svg.setAttribute("width",Wd); svg.setAttribute("height",H);
  const lim=new Date(TODAY); lim.setFullYear(lim.getFullYear()+1);
  el("rect",{x:X(TODAY),y:0,width:X(lim)-X(TODAY),height:H-24,fill:"#4c8dff",opacity:.07},svg);
  for(let y=t0.getFullYear();y<=t1.getFullYear()+1;y++){ const d=new Date(y,0,1); if(d<t0||d>t1) continue; el("line",{x1:X(d),x2:X(d),y1:0,y2:H-24,stroke:"#26344a"},svg); el("text",{x:X(d),y:H-8,"text-anchor":"middle",style:"fill:#8a9bb3;font-size:11px"},svg).textContent=y; }
  el("line",{x1:X(TODAY),x2:X(TODAY),y1:0,y2:H-24,stroke:"#4c8dff","stroke-dasharray":"4 3"},svg);
  el("text",{x:X(TODAY)+4,y:11,style:"fill:#4c8dff;font-size:10px"},svg).textContent="aujourd'hui";
  const maxN=Math.max(...T.map(e=>e.n_prevu||300));
  lanes.forEach((d,li)=>{
    const y0=li*laneH;
    el("line",{x1:pl,x2:Wd-pr,y1:y0+laneH,y2:y0+laneH,stroke:"#1e2a3c"},svg);
    const lt=el("text",{x:8,y:y0+laneH/2+4,style:`fill:${d.couleur};font-weight:700;font-size:12px;cursor:pointer`},svg); lt.textContent=d.nom.length>22?(d.court||d.code):d.nom; lt.onclick=()=>zoom(d.code,null);
    const items=T.filter(e=>e.dom===d.code).sort((a,b)=>a.date-b.date); const rows=[];
    items.forEach(e=>{
      const r=5+16*Math.sqrt((e.n_prevu||300)/maxN), x=X(e.date); let row=0; while(rows[row]!=null && x-rows[row]<30) row++; rows[row]=x;
      const y=y0+16+(row%3)*17;
      const c=el("circle",{cx:x,cy:y,r,fill:d.couleur,"fill-opacity":e.date<=lim?.95:.6,stroke:"#0d1117",class:"tl-dot"},svg);
      if((e.n_prevu||0)>=1200 && e.acronyme) el("text",{x:x+r+3,y:y+4,style:"fill:#c6d2e3;font-size:10.5px;font-weight:600;pointer-events:none"},svg).textContent=e.acronyme;
      c.onmousemove=ev=>showTip(ev,`<b>${esc(e.acronyme||e.nct)}</b>${esc(e.titre)}<br><span style="color:var(--mut)">n = ${fmt(e.n_prevu)} · fin prévue ${esc(e.fin_prevue)} · ${esc(e.statut_ct)}</span><br>↳ ${e.qs.map(q=>esc(q.id)).join(", ")}`);
      c.onmouseleave=hideTip; c.onclick=()=>select(e.qs[0].id);
    });
  });
}

/* Consultation : sélection indépendante du mode de modification des liens. */
function browseBar(){
  const box=document.getElementById("browse");
  box.innerHTML=`<details><summary>Choisir des thématiques${BROWSE.themes.size?` (${BROWSE.themes.size})`:""}</summary><div class="theme-options">${DOMS.map(d=>{
    const ps=d.problematiques.filter(p=>BROWSE.empty||themeQs(p.code).length);
    return ps.length?`<fieldset><legend style="color:${d.couleur}">${esc(d.nom)}</legend>${ps.map(p=>`<label><input type="checkbox" data-btheme="${esc(p.code)}" ${BROWSE.themes.has(p.code)?"checked":""}> ${esc(p.court)} <small>${nUnits(themeQs(p.code))}</small></label>`).join("")}</fieldset>`:"";
  }).join("")}</div></details>
  <label><input id="showEmpty" type="checkbox" ${BROWSE.empty?"checked":""}> Thématiques vides</label>
  ${BROWSE.themes.size||state.q||state.reco?'<button id="clearBrowse" type="button">Tout réafficher</button>':""}
  ${BROWSE.themes.size?`<div class="browse-chips">${[...BROWSE.themes].map(c=>`<button data-remove-theme="${esc(c)}" type="button">${esc(probOf(c).court)} ×</button>`).join("")}</div>`:""}`;
  const change=()=>{BROWSE.page=0; BROWSE.questions.clear(); BROWSE.filtered=false; state.path=null; state.sel=null; state.focus=null; state.pfocus=null; refresh(); setHash();};
  box.querySelectorAll("[data-btheme]").forEach(i=>i.onchange=()=>{
    i.checked?BROWSE.themes.add(i.dataset.btheme):BROWSE.themes.delete(i.dataset.btheme);
    // Keep the checklist open while choosing several themes.
    const open=box.querySelector("details").open; change(); box.querySelector("details").open=open;
  });
  box.querySelectorAll("[data-remove-theme]").forEach(i=>i.onclick=()=>{BROWSE.themes.delete(i.dataset.removeTheme); change();});
  box.querySelector("#showEmpty").onchange=e=>{BROWSE.empty=e.target.checked; change();};
  const clear=box.querySelector("#clearBrowse"); if(clear) clear.onclick=()=>{
    BROWSE.themes.clear(); state.q=""; state.reco=null; document.getElementById("q").value=""; state.focus=null; state.pfocus=null; change(); setHash();
  };
}
function normalizeSearch(value){
  return String(value||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLocaleLowerCase("fr");
}
const SEARCH_INDEX = new Map();
function questionSearchText(q){
  if(!SEARCH_INDEX.has(q.id)){
    const pubs=(q.corpus||[]).map(r=>D.publications?.[r.pub_id]).filter(Boolean);
    SEARCH_INDEX.set(q.id,normalizeSearch([q.id,q.titre,q.verdict,q.source,
      ...Object.values(q.pico||{}),domOf(q.domaine).nom,...(q.themes||[]),...qThemes(q).map(c=>probOf(c).nom),
      ...(q.essais_cles||[]).map(t=>t.acronyme),
      ...(q.recommandations_documentaires||[]).map(r=>r.texte),
      ...pubs.flatMap(p=>[p.pub_id,p.titre,p.acronyme,p.premier_auteur,p.revue,p.pmid,p.doi]),
      ...ongoing(q).flatMap(t=>[t.acronyme,t.nct])].join(" ")));
  }
  return SEARCH_INDEX.get(q.id);
}
function recommendationQuestions(pid){
  // A source, an interpreted recommendation or an accepted clinical link establishes association.
  // Candidate links and simple citations do not establish this relationship.
  return MQ.filter(q=>(q.sources_question||[]).some(r=>r.pub_id===pid) ||
    (q.recommandations_documentaires||[]).some(r=>r.pub_id===pid) ||
    (q.corpus||[]).some(r=>r.pub_id===pid&&['accepte','a_evaluer','interprete'].includes(r.etat)));
}
function recommendationLink(p){
  const pub=D.publications?.[p.pub_id]||p;
  return pub.type==='reco'?`<a class="lit-link" href="?reco=${encodeURIComponent(pub.pub_id)}" data-reco="${esc(pub.pub_id)}">résumé de la reco</a>`:'';
}
function showRecommendation(pid){
  state.reco=pid;state.q="";state.sel=null;state.path=null;state.focus=null;state.pfocus=null;
  BROWSE.themes.clear();BROWSE.questions.clear();BROWSE.filtered=false;BROWSE.page=0;
  document.getElementById("q").value="";refresh();setHash();
  document.getElementById("mind").scrollIntoView({block:"start",behavior:"smooth"});
}
function searchContext(){
  const box=document.getElementById("search-context");
  if(!box)return;
  const p=D.publications?.[state.reco];
  box.innerHTML=state.reco?`<b>Résumé de la reco : ${esc(p?.titre||state.reco)}</b><p>Questions dont cette recommandation est une source ou un rattachement clinique accepté. Les citations seules et les candidatures sont exclues.</p><button type="button" id="clearReco">Retirer ce filtre</button>`:state.q?`${units(browseCandidates()).length} question(s) trouvée(s)`:'';
  const clear=box.querySelector("#clearReco");if(clear)clear.onclick=()=>{state.reco=null;state.path=null;refresh();setHash();};
}
function browseCandidates(){
  const tokens=normalizeSearch(state.q).split(/\s+/).filter(Boolean);
  const related=state.reco?new Set(recommendationQuestions(state.reco).map(q=>q.id)):null;
  return MQ.filter(q=>{
    const family=state.reco?[q]:[q,...kidsOf(q.id)];
    return (!BROWSE.themes.size||family.some(x=>qThemes(x).some(c=>BROWSE.themes.has(c)))) &&
      family.some(x=>(!related||related.has(x.id))&&tokens.every(t=>questionSearchText(x).includes(t)));
  });
}

function browseResults(box){
  const all=(state.reco?browseCandidates():units(browseCandidates())).sort(byId), chosen=all.filter(q=>BROWSE.questions.has(q.id));
  const rows=BROWSE.filtered?chosen:all, size=25, pages=Math.max(1,Math.ceil(rows.length/size));
  BROWSE.page=Math.min(BROWSE.page,pages-1);
  box.innerHTML=`<div class="browse-summary"><b>${rows.length} question${rows.length===1?"":"s"}</b>
    ${BROWSE.filtered?'<button id="clearQuestions" type="button">Revenir aux résultats</button>':'<span>Cocher des questions pour ne garder que celles-ci.</span>'}</div>
    <div class="list">${rows.slice(BROWSE.page*size,(BROWSE.page+1)*size).map(q=>`<div class="item browse-question">
      <input type="checkbox" data-bquestion="${esc(q.id)}" aria-label="Garder : ${esc(q.titre)}" ${BROWSE.questions.has(q.id)?"checked":""}>
      <button type="button" data-read="${esc(q.id)}"><b>${esc(q.titre)}</b>${state.reco?(q.recommandations_documentaires||[]).filter(r=>r.pub_id===state.reco).map(r=>`<span class="reco-result-text">${esc(r.texte)}</span>`).join(""):""}<small>${qThemes(q).map(c=>esc(probOf(c).court)).join(" · ")}${isParent(q)?` · ${kidsOf(q.id).length} variantes`:""}${q.sans_publication||citedCount(q)?" · "+esc(publicationSummary(q)):""}</small></button></div>`).join("")||'<div class="empty">Aucune question pour cette recherche.</div>'}</div>
    ${pages>1?`<nav class="browse-pages" aria-label="Pages des questions"><button id="prevPage" ${BROWSE.page===0?"disabled":""}>Précédent</button><span>${BROWSE.page+1} / ${pages}</span><button id="nextPage" ${BROWSE.page===pages-1?"disabled":""}>Suivant</button></nav>`:""}
    ${all.length>1&&!BROWSE.filtered?'<button id="keepQuestions" type="button">Afficher les questions cochées</button>':""}`;
  // Checkboxes do not immediately filter: users can first choose two or three questions.
  box.querySelectorAll("[data-bquestion]").forEach(i=>i.onchange=()=>{i.checked?BROWSE.questions.add(i.dataset.bquestion):BROWSE.questions.delete(i.dataset.bquestion);});
  box.querySelectorAll("[data-read]").forEach(i=>i.onclick=()=>select(i.dataset.read));
  const keep=box.querySelector("#keepQuestions"); if(keep) keep.onclick=()=>{BROWSE.page=0; BROWSE.filtered=true; carte();};
  const clear=box.querySelector("#clearQuestions"); if(clear) clear.onclick=()=>{BROWSE.questions.clear(); BROWSE.filtered=false; carte();};
  for(const [id,delta] of [["prevPage",-1],["nextPage",1]]){const b=box.querySelector("#"+id); if(b) b.onclick=()=>{BROWSE.page+=delta; carte();};}
}
function availablePanels(){
  const hide=(id,yes)=>document.getElementById(id).closest(".card").hidden=yes;
  hide("matrix",!Q.some(q=>q.pubmed&&Object.keys(q.pubmed.comptes||{}).length));
  hide("bars",!Q.some(q=>q.statut));
  hide("veille",!V);
  hide("watch",!document.querySelector("#watch .item"));
  hide("timeline",!Q.some(q=>ongoing(q).some(t=>t.fin_prevue)));
}

/* ---------------- Wiring ---------------- */
/* Clic sur une question dans la carte : mode chemins ; second clic sur la même question : retour. */
function toggleKids(id){ state.open.has(id)?state.open.delete(id):state.open.add(id); hideTip(); carte(); }
function qClick(id){ if(state.path===id) exitPath(); else select(id); }
function exitPath(){ state.path=null; hideTip(); carte(); chips(); }
function select(id){
  state.sel=id; const q=MQ.find(x=>x.id===id); state.path=q?id:null;
  /* la question doit être visible : ouvrir son domaine (et sa thématique si une thématique était ouverte) */
  const shown = q && (state.pfocus ? qThemes(q).includes(state.pfocus) : state.focus===q.domaine);
  if(q && !shown){
    state.focus=q.domaine; if(state.pfocus) state.pfocus=q.problematique; state.only.clear();
    chips(); matrix(); bars(); watch(); timeline();
  } else if(q && !qVisible(q)) state.only.clear();
  setHash(); chips();
  carte(); detail(); const d=document.getElementById("detail"); d.scrollTop=0;
}
function refresh(){ searchContext(); chips(); carte(); watch(); matrix(); bars(); timeline(); detail(); availablePanels(); }
function init(){
  document.getElementById("q").oninput=e=>{state.q=e.target.value.trim(); state.reco=null; state.path=null; state.sel=null; state.focus=null; state.pfocus=null; BROWSE.page=0; BROWSE.questions.clear(); BROWSE.filtered=false; refresh(); setHash();};
  const [f,pf,s]=decodeURIComponent(location.hash.slice(1)).split("/");
  state.focus=f||null; state.pfocus=pf||null; state.sel=(D.alias_questions||{})[s]||s||null; state.path=state.sel&&MQ.some(q=>q.id===state.sel)?state.sel:null;
  state.reco=new URLSearchParams(location.search).get("reco");
  kpis(); searchContext(); chips(); carte(); detail(); matrix(); bars(); veille(); watch(); timeline();
  document.getElementById("foot").textContent=`Données du ${D.genere_le} · ${nUnits(MQ)} questions cliniques${AR.length?` · ${AR.length} à ranger`:""}`;
  availablePanels();
  let to; addEventListener("resize",()=>{clearTimeout(to); to=setTimeout(()=>{carte();timeline();detail();},150);});
  addEventListener("keydown",e=>{ if(e.key==="Escape" && (ED.pick.size||ED.form)){ ED.pick.clear(); ED.form=false; ED.msg=""; carte(); edBar(); } });
  document.addEventListener("click",e=>{
    const link=e.target.closest('[data-reco]');
    if(link&&!e.ctrlKey&&!e.metaKey&&!e.shiftKey&&!e.altKey&&e.button===0){e.preventDefault();showRecommendation(link.dataset.reco);}
  });
  edBar();
}
init();
