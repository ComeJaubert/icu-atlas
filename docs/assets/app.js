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
const RINGS = [[0,.19],[.19,.36],[.36,.53],[.53,.68],[.68,.8],[.84,.96]];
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
/* Dans chaque domaine : les situations (ce que le patient a) puis les traitements (ce que l'on fait). */
const GROUPES = [{k:"situation", l:"Situations"}, {k:"traitement", l:"Traitements et surveillance"}];
const grpOf = p => p.type==="traitement" ? "traitement" : "situation";
const grpLabel = p => GROUPES.find(g=>g.k===grpOf(p)).l;
DOMS.forEach(d=>{ d.problematiques = GROUPES.flatMap(g=>d.problematiques.filter(p=>grpOf(p)===g.k)); });
const P = []; DOMS.forEach(d=>d.problematiques.forEach(p=>P.push({...p, dom:d})));
const domOf = c => DOMS.find(d => d.code === c) || {code:c, nom:c, couleur:"#888", problematiques:[]};
const probOf = c => P.find(p => p.code === c) || {code:c, nom:c, court:c, dom:{}};
const state = {stats:new Set(ORDER), theme:"", q:"", sel:null, focus:null, pfocus:null};
let W = Object.fromEntries(P.map(p=>[p.code,1])), anim = null;

function el(tag, attrs={}, parent){ const e=document.createElementNS(NS,tag); for(const k in attrs) e.setAttribute(k,attrs[k]); if(parent) parent.appendChild(e); return e; }
function esc(s){ return String(s ?? "").replace(/[&<>"]/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }
const fmt = n => n==null ? "—" : n.toLocaleString("fr-FR");
const tip = document.getElementById("tip");
function showTip(ev, html){ tip.innerHTML=html; tip.style.display="block"; tip.style.left=Math.min(ev.clientX+14, innerWidth-350)+"px"; tip.style.top=Math.min(ev.clientY+14, innerHeight-140)+"px"; }
function hideTip(){ tip.style.display="none"; }
const ongoing = q => (q.essais_en_cours||[]);
function matches(q){
  if (state.focus && q.domaine!==state.focus && !(q.domaines_secondaires||[]).includes(state.focus)) return false;
  if (state.pfocus && q.problematique!==state.pfocus) return false;
  if (!state.stats.has(q.statut)) return false;
  if (state.theme && !(q.themes||[]).includes(state.theme)) return false;
  if (state.q){
    const hay=[q.id,q.titre,q.verdict,...(q.essais_cles||[]).map(t=>t.acronyme),...ongoing(q).map(t=>t.acronyme+" "+t.nct),...(q.themes||[])].join(" ").toLowerCase();
    if (!hay.includes(state.q.toLowerCase())) return false;
  }
  return true;
}
const visibleQ = () => Q.filter(matches);
function resolution(qs){ return qs.length ? Math.round(100*qs.reduce((a,q)=>a+(ST[q.statut]?.w||0),0)/qs.length) : null; }

/* ---------------- KPIs ---------------- */
function kpis(){
  const n=Q.length, by=s=>Q.filter(q=>q.statut===s).length;
  const trials=new Map(); Q.forEach(q=>ongoing(q).forEach(e=>trials.set(e.nct,e)));
  const lim=new Date(TODAY); lim.setFullYear(lim.getFullYear()+1);
  const soon=[...trials.values()].filter(e=>e.fin_prevue && new Date(e.fin_prevue)<=lim).length;
  const nPc=new Set(Q.map(q=>q.problematique)).size;
  const rap=Q.map(q=>q.pubmed&&q.pubmed.rappel).filter(r=>r&&r.total); const rOk=rap.filter(r=>r.trouves===r.total).length;
  const items=[
    [n,"questions cartographiées","#4c8dff",`${nPc} / ${P.length} thématiques · ${DOMS.length} domaines`],
    [n?Math.round(100*(by("5-etabli")+by("4-consensus"))/n)+" %":"—","tranchées (établi + consensus)","#1fb36b"],
    [by("3-debat"),"débats actifs","#f5a524"],
    [by("renverse"),"paradigmes renversés","#ef4d64"],
    [trials.size,"grands essais en cours","#2bb3c0",`${soon} résultats attendus ≤ 12 mois`],
    [rap.length?Math.round(100*rOk/rap.length)+" %":"—","requêtes à rappel 100 %","#a78bfa",`${rOk}/${rap.length} questions testées`],
    [V?V.n_orphelines:"—","orphelines cette semaine","#ffd38a",V?`${V.n} publications · ${V.n_appariees} rattachées`:"veille non lancée"]];
  document.getElementById("kpis").innerHTML=items.map(([v,l,c,sub])=>`<div class="kpi"><i style="background:${c}"></i><b style="color:${c}">${v}</b><span>${l}${sub?`<br><span style="color:var(--mut2)">${sub}</span>`:""}</span></div>`).join("");
}

/* ---------------- Chips & crumbs ---------------- */
function chips(){
  const sc=document.getElementById("statChips");
  const base=Q.filter(q=>!state.focus||q.domaine===state.focus);
  sc.innerHTML=ORDER.map(s=>`<span class="chip ${state.stats.has(s)?"":"off"}" data-s="${s}"><span class="dot" style="background:${ST[s].hex}"></span>${ST[s].l} <span style="color:var(--mut)">${base.filter(q=>q.statut===s).length}</span></span>`).join("");
  sc.querySelectorAll(".chip").forEach(c=>c.onclick=()=>{const k=c.dataset.s; state.stats.has(k)?state.stats.delete(k):state.stats.add(k); if(!state.stats.size) ORDER.forEach(s=>state.stats.add(s)); refresh();});
  const cr=document.getElementById("crumbs");
  let h=`<a data-z="">Toute la réanimation</a>`;
  if(state.focus){ const d=domOf(state.focus); h+=` › <a data-z="${d.code}" style="color:${d.couleur}">${esc(d.nom)}</a>`; }
  if(state.pfocus){ h+=` › <b>${esc(probOf(state.pfocus).nom)}</b>`; }
  if(state.focus) h+=` <span class="btn" data-z="" style="margin-left:auto">⤺ vue d'ensemble</span>`;
  else h+=`<span style="margin-left:auto;color:var(--mut2);font-size:12px">${DOMS.length} domaines · cliquer pour déployer</span>`;
  cr.innerHTML=h;
  cr.querySelectorAll("[data-z]").forEach(a=>a.onclick=()=>zoom(a.dataset.z||null,null));
}

/* ---------------- Zoom ---------------- */
function targetWeights(){
  const t={};
  if(!state.focus){ P.forEach(p=>t[p.code]=1); return t; }
  const inD=P.filter(p=>p.dom.code===state.focus), nD=inD.length, nO=P.length-nD;
  const k=0.64*nO/(0.36*nD);
  P.forEach(p=>t[p.code]= p.dom.code===state.focus ? k : 1);
  if(state.pfocus && nD>1){ t[state.pfocus]=k*0.45*(nD-1)/0.55; }
  return t;
}
function zoom(dom, prob){
  state.focus=dom||null; state.pfocus=prob||null;
  if(state.sel){ const q=Q.find(x=>x.id===state.sel); if(q && state.focus && q.domaine!==state.focus) state.sel=null; }
  const from={...W}, to=targetWeights(), t0=performance.now(), dur=520;
  cancelAnimationFrame(anim);
  const ease=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
  const step=now=>{ const x=Math.min(1,(now-t0)/dur), e=ease(x); for(const k in to) W[k]=from[k]+(to[k]-from[k])*e; radar(); if(x<1) anim=requestAnimationFrame(step); };
  anim=requestAnimationFrame(step);
  chips(); detail(); matrix(); bars(); watch(); timeline();
  history.replaceState(null,"","#"+[state.focus||"",state.pfocus||"",state.sel||""].join("/"));
}

/* ---------------- Radar ---------------- */
function radar(){
  const svg=document.getElementById("radar"); svg.innerHTML="";
  const Wd=Math.max(380, Math.min(svg.parentElement.clientWidth-32, 860));
  const pad=state.focus?150:112, R=(Wd-2*pad)/2, H=Wd;
  svg.setAttribute("viewBox",`${-Wd/2} ${-H/2} ${Wd} ${H}`); svg.style.height=H+"px";
  const defs=el("defs",{},svg);
  const pat=el("pattern",{id:"hatch",width:7,height:7,patternUnits:"userSpaceOnUse",patternTransform:"rotate(45)"},defs);
  el("rect",{width:7,height:7,fill:"#141c28"},pat); el("line",{x1:0,y1:0,x2:0,y2:7,stroke:"#22304a","stroke-width":3},pat);
  const glow=el("radialGradient",{id:"core"},defs); el("stop",{offset:"0%","stop-color":"#1fb36b","stop-opacity":.3},glow); el("stop",{offset:"100%","stop-color":"#1fb36b","stop-opacity":0},glow);
  const GAP=0.16, tot=P.reduce((a,p)=>a+W[p.code],0), unit=(2*Math.PI-GAP)/tot;
  let a=-Math.PI/2+GAP/2; const ang={};
  P.forEach(p=>{ ang[p.code]=[a,a+W[p.code]*unit]; a+=W[p.code]*unit; });
  const arc=(r0,r1,a0,a1)=>{ const L=(a1-a0)>Math.PI?1:0, pt=(r,t)=>[r*Math.cos(t),r*Math.sin(t)];
    const [x0,y0]=pt(r1,a0),[x1,y1]=pt(r1,a1),[x2,y2]=pt(r0,a1),[x3,y3]=pt(r0,a0);
    return `M${x0},${y0}A${r1},${r1} 0 ${L} 1 ${x1},${y1}L${x2},${y2}`+(r0>0?`A${r0},${r0} 0 ${L} 0 ${x3},${y3}Z`:"Z"); };
  const A0=-Math.PI/2+GAP/2, A1=A0+2*Math.PI-GAP;
  RINGS.forEach(([r0,r1],i)=>el("path",{d:arc(r0*R,r1*R,A0,A1),fill:i===5?"#ef4d640d":(i%2?"#131b27":"#172131")},svg));
  el("circle",{r:R*.19,fill:"url(#core)"},svg);
  const covered=new Set(Q.map(q=>q.problematique));
  DOMS.forEach(d=>{
    const ps=d.problematiques; if(!ps.length) return;
    const a0=ang[ps[0].code][0], a1=ang[ps[ps.length-1].code][1], span=a1-a0;
    const dim=state.focus && state.focus!==d.code;
    const hit=el("path",{d:arc(0,R*1.0,a0,a1),class:"dom-hit"},svg);
    hit.onclick=()=>zoom(state.focus===d.code&&!state.pfocus?null:d.code,null);
    hit.onmousemove=ev=>{ const qs=Q.filter(q=>q.domaine===d.code); showTip(ev,`<b style="color:${d.couleur}">${esc(d.nom)}</b>${d.description?`<span style="color:var(--mut)">${esc(d.description)}</span><br>`:""}${qs.length} questions · ${ps.filter(p=>covered.has(p.code)).length}/${ps.length} thématiques couvertes<br>indice de résolution ${resolution(qs)??"—"} %<br><span style="color:var(--mut)">${state.focus===d.code?"cliquer pour revenir":"cliquer pour déployer"}</span>`); };
    hit.onmouseleave=hideTip;
    /* Bandeau extérieur en deux tons : plein = situations, clair = traitements et surveillance */
    GROUPES.forEach(g=>{ const gp=ps.filter(p=>grpOf(p)===g.k); if(!gp.length) return;
      const g0=ang[gp[0].code][0], g1=ang[gp[gp.length-1].code][1];
      el("path",{d:arc(R*.975,R*1.0,g0+.003,g1-.003),fill:d.couleur,opacity:(dim?.45:1)*(g.k==="situation"?1:.38),"pointer-events":"none"},svg);
      if(g.k==="traitement" && gp.length<ps.length && state.focus===d.code) el("line",{x1:R*.05*Math.cos(g0),y1:R*.05*Math.sin(g0),x2:R*Math.cos(g0),y2:R*Math.sin(g0),stroke:d.couleur,"stroke-opacity":.7,"stroke-width":1.5,"stroke-dasharray":"5 4","pointer-events":"none"},svg); });
    el("line",{x1:0,y1:0,x2:R*Math.cos(a0),y2:R*Math.sin(a0),stroke:d.couleur,"stroke-opacity":.5,"stroke-width":1.5,"pointer-events":"none"},svg);
    if(span*(R+80)>40 && state.focus!==d.code){  /* domaine déployé : son nom est dans le fil d'Ariane et le panneau */
      const id="darc-"+d.code, rr=R+(state.focus===d.code?92:86), mid=(a0+a1)/2, bottom=Math.sin(mid)>0.15;
      const s0=bottom?a1:a0, s1=bottom?a0:a1;
      el("path",{id,d:`M${rr*Math.cos(s0)},${rr*Math.sin(s0)}A${rr},${rr} 0 ${span>Math.PI?1:0} ${bottom?0:1} ${rr*Math.cos(s1)},${rr*Math.sin(s1)}`,fill:"none"},defs);
      const short=d.court||d.code, fit=w=>span*rr > w.length*7.6+18;
      const label = fit(d.nom) ? d.nom.toUpperCase() : fit(short) ? short.toUpperCase() : (state.focus ? "" : short);
      const tx=el("text",{style:`fill:${d.couleur};font-size:${state.focus===d.code?14:11.5}px;font-weight:700;letter-spacing:${state.focus===d.code?2:1}px;opacity:${dim?.55:1};cursor:pointer`},svg);
      const tp=el("textPath",{href:"#"+id,startOffset:"50%","text-anchor":"middle"},tx); tp.textContent=label;
      tx.onclick=()=>zoom(state.focus===d.code?null:d.code,null);
    }
  });
  P.forEach(p=>{
    const [a0,a1]=ang[p.code], span=a1-a0, am=(a0+a1)/2;
    if(!covered.has(p.code) && span*R>3) el("path",{d:arc(0.05*R,RINGS[4][1]*R,a0,a1),fill:"url(#hatch)",opacity:.85,"pointer-events":"none"},svg);
    if(state.pfocus===p.code) el("path",{d:arc(0,R*.98,a0,a1),fill:"#ffffff08",stroke:"#ffffff30","pointer-events":"none"},svg);
    if(span*R>2.5) el("line",{x1:0,y1:0,x2:R*Math.cos(a0),y2:R*Math.sin(a0),stroke:"#24324a","stroke-width":.8,"pointer-events":"none"},svg);
    if(state.focus && span*R>=10.5){  /* vue d'ensemble : domaines seuls ; thématiques visibles après un clic */
      const rx=R*1.025, deg=am*180/Math.PI, flip=Math.cos(am)<0, big=span*R>40;
      const t=el("text",{class:"prob-lab",transform:`rotate(${flip?deg+180:deg}) translate(${flip?-rx:rx},0)`,"text-anchor":flip?"end":"start","dominant-baseline":"middle",
        style:`fill:${covered.has(p.code)?"#c6d2e3":"#5f718b"};font-size:${big?12:10}px;font-weight:${state.pfocus===p.code?700:400}`},svg);
      t.textContent=p.court;
      t.onclick=ev=>{ev.stopPropagation(); zoom(p.dom.code, state.pfocus===p.code?null:p.code);};
      t.onmousemove=ev=>showTip(ev,`<b>${esc(p.nom)}</b><span style="color:var(--mut)">${grpLabel(p)}</span><br>${Q.filter(q=>q.problematique===p.code).length} question(s)${covered.has(p.code)?"":" · <i>pas encore cartographiée</i>"}`);
      t.onmouseleave=hideTip;
    }
  });
  RINGS.forEach(([r0,r1],i)=>{ if(!i) return; const s=ORDER[i];
    const t=el("text",{x:0,y:-(r0+r1)/2*R,"text-anchor":"middle","dominant-baseline":"middle",style:`fill:${ST[s].hex};font-size:9px;font-weight:700;opacity:.9;pointer-events:none`},svg); t.textContent=ST[s].s.toUpperCase(); });
  const core=el("circle",{r:R*.07,fill:"#0d1117",stroke:"#1fb36b55",style:"cursor:pointer"},svg);
  core.onclick=()=>zoom(null,null);
  const tc=el("text",{x:0,y:1,"text-anchor":"middle","dominant-baseline":"middle",style:"fill:#1fb36b;font-size:9px;font-weight:800;pointer-events:none"},svg); tc.textContent=state.focus?"⤺":"ÉTABLI";
  const cells={}; Q.forEach(q=>{ const k=q.problematique+"|"+q.statut; (cells[k]=cells[k]||[]).push(q); });
  for(const key in cells){
    const [pc,s]=key.split("|"); if(!ang[pc]||!ST[s]) continue;
    const [a0,a1]=ang[pc], span=a1-a0, list=cells[key].sort((x,y)=>x.id.localeCompare(y.id)), n=list.length, [ra,rb]=RINGS[ST[s].ring];
    const rmid=(ST[s].ring===0?0.13:(ra+rb)/2)*R;
    const rDot=Math.max(3.2, Math.min(11, span*rmid/(2.4*Math.max(1,Math.ceil(n/2))), (rb-ra)*R*0.42));
    const cols=Math.max(1,Math.floor(span*rmid/(2.4*rDot))), rows=Math.ceil(n/cols);
    list.forEach((q,j)=>{
      const col=j%cols, row=Math.floor(j/cols);
      const r=rmid + (rows>1?(row-(rows-1)/2)*rDot*2.2:0);
      const cn=Math.min(cols,n-row*cols), at=a0+span*(col+1)/(cn+1);
      const x=r*Math.cos(at), y=r*Math.sin(at), dom=domOf(q.domaine);
      const g=el("g",{class:"q-dot"+(matches(q)?"":" dim")+(state.sel===q.id?" sel":""),transform:`translate(${x},${y})`},svg);
      const act=(q.scores||{}).activite;
      if(act==="brûlante") el("circle",{r:rDot,fill:"none",stroke:ST[s].hex,"stroke-width":2,class:"pulse"},g);
      else if(act==="active") el("circle",{r:rDot*1.35,fill:ST[s].hex,opacity:.13},g);
      el("circle",{class:"main",r:rDot,fill:ST[s].hex,stroke:dom.couleur,"stroke-width":rDot>6?1.6:1.2},g);
      if(rDot>=6.5){ const t=el("text",{"text-anchor":"middle","dominant-baseline":"central",style:`fill:#0d1117;font-size:${Math.round(rDot*1.05)}px;font-weight:800;pointer-events:none`},g); t.textContent=SENS[q.sens]||"?"; }
      g.onmousemove=ev=>showTip(ev,`<b>${esc(q.titre)}</b><span style="color:${ST[s].hex}">${ST[s].l}</span> · ${SENSL[q.sens]||""}<br><span style="color:var(--mut)">${esc(q.id)} · ${esc(probOf(q.problematique).court)}</span>`);
      g.onmouseleave=hideTip; g.onclick=ev=>{ev.stopPropagation(); select(q.id);};
    });
  }
}

/* ---------------- Detail ---------------- */
function pips(v,max,color){ let h='<div class="pips">'; for(let i=0;i<max;i++) h+=`<span class="pip" style="${v!=null&&i<v?`background:${color}`:""}"></span>`; return h+"</div>"; }
function laneOf(t){ return t.type==="rct_pilote"?"rct":(t.type||"rct"); }
function histSvg(q){
  const st=(q.essais_cles||[]).map(t=>({...t,lane:laneOf(t)})), rc=(q.recommandations||[]).map(r=>({acronyme:r.societe, annee:r.annee, lane:"reco", reco:r}));
  const all=[...st,...rc].filter(t=>t.annee); if(!all.length) return '<div class="empty">Aucune étude clé renseignée.</div>';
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
  const pm=q.pubmed||{}, c=pm.comptes; if(!c) return '<div class="empty">Paysage non calculé (lancer paysage_pubmed.py).</div>';
  const mx=Math.max(1,...TYPES.map(t=>c[t.k]||0));
  const rows=TYPES.map(t=>`<span style="color:var(--mut)">${t.l}</span><span class="bar" style="width:${Math.max(2,100*Math.sqrt((c[t.k]||0)/mx))}%;background:${t.c}"></span><span style="text-align:right;font-variant-numeric:tabular-nums">${fmt(c[t.k])}</span>`).join("");
  const r=pm.rappel||{}; const rOk=r.total && r.trouves===r.total;
  return `<div style="display:grid;grid-template-columns:1fr auto;gap:14px;align-items:end"><div class="pyr">${rows}</div><div><div style="font-size:11px;color:var(--mut);margin-bottom:2px">publications / an</div>${spark(pm.par_annee,"#4c8dff")}</div></div>
    <div style="font-size:12px;margin-top:8px;color:var(--mut)">Total PubMed : <b style="color:var(--fg)">${fmt(c.total)}</b> · recherche du ${esc(pm.date||"?")} ·
    exhaustivité : ${r.total?`<b class="${rOk?"ok":"ko"}">rappel ${r.trouves}/${r.total}</b>${rOk?" ✓":" : requête à élargir (manque "+(r.manquants||[]).join(", ")+")"}`:"pas d'étude clé pour tester le rappel"}
    <details style="margin-top:4px"><summary style="cursor:pointer">requête PubMed</summary><code style="font-size:11px;word-break:break-all;color:#c6d2e3">${esc(pm.requete)}</code> · <a target="_blank" href="https://pubmed.ncbi.nlm.nih.gov/?term=${encodeURIComponent(pm.requete||"")}">ouvrir dans PubMed ↗</a></details></div>`;
}
function domainCard(code){
  const d=domOf(code), qs=Q.filter(q=>q.domaine===code), cov=d.problematiques.filter(p=>qs.some(q=>q.problematique===p.code)).length;
  const idx=resolution(qs);
  const by=ORDER.map(s=>[s,qs.filter(q=>q.statut===s)]).filter(([,l])=>l.length);
  const trials=new Map(); qs.forEach(q=>ongoing(q).forEach(e=>trials.set(e.nct,e)));
  return `<div class="path" style="color:${d.couleur};font-weight:700;letter-spacing:1px">DOMAINE</div><h2>${esc(d.nom)}</h2>
   <div style="display:flex;gap:16px;font-size:13px;color:var(--mut);margin-bottom:8px;flex-wrap:wrap"><span><b style="color:var(--fg);font-size:20px">${qs.length}</b> questions</span><span><b style="color:var(--fg);font-size:20px">${cov}/${d.problematiques.length}</b> thématiques</span><span><b style="color:var(--fg);font-size:20px">${idx??"—"}${idx!=null?" %":""}</b> résolution</span><span><b style="color:var(--fg);font-size:20px">${trials.size}</b> essais en cours</span></div>
   <div class="stack" style="height:16px;margin-bottom:12px">${by.map(([s,l])=>`<i style="flex:${l.length};background:${ST[s].hex}" title="${ST[s].l} : ${l.length}"></i>`).join("")}</div>
   ${by.map(([s,l])=>`<div class="sec" style="margin-top:10px"><h4><span class="dot" style="background:${ST[s].hex}"></span>${ST[s].l} (${l.length})</h4><div class="list">${l.map(q=>`<div class="item" data-q="${q.id}"><span class="ic">${SENS[q.sens]||"?"}</span><div><b>${esc(q.titre)}</b><small>${esc(probOf(q.problematique).court)} · ${esc(q.verdict).slice(0,120)}…</small></div></div>`).join("")}</div></div>`).join("")||'<div class="empty">Aucune question encore cartographiée dans ce domaine : le cartographe est au travail.</div>'}
   <div class="sec"><h4>Thématiques du domaine</h4>${GROUPES.map(g=>{ const gp=d.problematiques.filter(p=>grpOf(p)===g.k); return gp.length?`<div class="grp">${g.l}</div><div class="chips">${gp.map(p=>{ const n=qs.filter(q=>q.problematique===p.code).length; return `<span class="chip${n?"":" off"}" title="${esc(p.nom)}${n?"":" : pas encore cartographiée"}">${esc(p.court)}${n?` <span style="color:var(--mut)">${n}</span>`:""}</span>`; }).join("")}</div>`:""; }).join("")}</div>`;
}
function detail(){
  const box=document.getElementById("detail");
  const q=Q.find(x=>x.id===state.sel);
  if(!q && state.focus){ box.innerHTML=domainCard(state.focus); box.querySelectorAll("[data-q]").forEach(i=>i.onclick=()=>select(i.dataset.q)); return; }
  if(!q){
    box.innerHTML=`<h3>Mode d'emploi</h3><div class="howto"><p style="margin-top:0">Chaque point est une <b>question clinique</b> (format PICO). Plus il est proche du centre, plus la réponse est solidement établie.</p>
      <ul><li><b style="color:var(--s5)">Centre vert</b> : paradigme établi (preuve forte + recommandation forte)</li><li><b style="color:var(--s4)">Vert clair</b> : consensus émergent</li><li><b style="color:var(--s3)">Orange</b> : débat actif</li><li><b style="color:var(--s2)">Bleu</b> : question ouverte, essais en cours</li><li><b style="color:var(--s1)">Gris</b> : signal faible</li><li><b style="color:var(--sr)">Anneau rouge</b> : paradigmes renversés</li></ul>
      <p><b>Cliquez un domaine</b> pour le déployer : la carte s'ouvre sur ses thématiques et ce panneau affiche son bilan.</p>
      <p>Chaque fiche montre l'<b>histoire de la question</b> de la physiologie à la recommandation, le <b>paysage PubMed</b> par type d'étude et un <b>test d'exhaustivité</b> (rappel de la requête sur les études clés).</p>
      <p style="color:var(--mut2)">${Q.length} fiches de démonstration · ${Q.reduce((a,q)=>a+(q.essais_cles||[]).filter(t=>t.verifie).length,0)} études clés vérifiées sur PubMed · statuts attribués selon la grille de maturité.</p></div>`;
    return;
  }
  const s=ST[q.statut]||{l:q.statut,hex:"#888"}, d=domOf(q.domaine), p=probOf(q.problematique), sc=q.scores||{}, fl=q.drapeaux||{};
  const calc=q.statut_calcule&&q.statut_calcule!==q.statut?`<div class="warn">⚖︎ La grille de maturité donne « ${(ST[q.statut_calcule]||{}).l||q.statut_calcule} » : écart à arbitrer.</div>`:"";
  const flags=[fl.divergence_FR_INT?'<span class="pill" style="border-color:#f5a524;color:#f5a524">🚩 divergence FR / INT</span>':"", fl.reco_obsolete?'<span class="pill" style="border-color:#ef4d64;color:#ef4d64">🚩 recommandation dépassée</span>':""].join(" ");
  const actColor={calme:"var(--s1)",active:"var(--s2)","brûlante":"var(--sr)"}[sc.activite]||"var(--mut)";
  const trials=q.essais_cles||[], TL={physio:"physiologie",obs:"observationnel",rct_pilote:"RCT exploratoire",rct:"RCT",ma:"méta-analyse"};
  const src = D.site && D.site.repo_url ? `${D.site.repo_url.replace(/\/$/,"")}/blob/main/${q.fichier}` : null;
  box.innerHTML=`
    <div class="path"><span class="idchip">${esc(q.id)}</span> &nbsp;<a style="color:${d.couleur};cursor:pointer" data-zd="${d.code}">${esc(d.nom)}</a> › ${esc(p.nom)}</div>
    <h2>${esc(q.titre)}</h2>
    <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center">
      <span class="badge" style="background:${s.hex}">${s.l}</span>
      <span class="badge" style="background:var(--card2);color:var(--fg);border:1px solid var(--line2)">${SENS[q.sens]||"?"} ${SENSL[q.sens]||""}</span>
    </div>${calc}
    <blockquote style="border-left-color:${s.hex}">${esc(q.verdict)}</blockquote>
    <dl class="pico"><dt>P</dt><dd>${esc(q.pico&&q.pico.population)}</dd><dt>I</dt><dd>${esc(q.pico&&q.pico.intervention)}</dd><dt>C</dt><dd>${esc(q.pico&&q.pico.comparateur)}</dd><dt>O</dt><dd>${esc(q.pico&&q.pico.critere_principal)}</dd></dl>
    <div class="scores">
      <div class="score"><small>A · Preuve</small>${pips(sc.preuve,3,"var(--s5)")}<span style="font-size:12px">${sc.preuve??"—"}/3 · ${esc(sc.coherence||"")}</span></div>
      <div class="score"><small>B · Consensus</small>${pips(sc.consensus,3,"var(--s4)")}<span style="font-size:12px">${sc.consensus??"à documenter"}${sc.consensus!=null?"/3":""}</span></div>
      <div class="score"><small>C · Activité</small><div style="margin:6px 0 2px;font-weight:700;color:${actColor}">${esc(sc.activite||"—")}</div><span style="font-size:12px">${ongoing(q).length} essai(s) en cours</span></div>
    </div>${flags?`<div>${flags}</div>`:""}
    <div class="sec"><h4>Histoire de la question : de la physiologie à la recommandation</h4>${histSvg(q)}
      <table class="t">${trials.map(t=>`<tr><td><b>${esc(t.acronyme)}</b><br><span style="color:var(--mut)">${t.annee} · ${esc(t.journal)}</span></td><td><span class="pill">${TL[t.type]||t.type}</span><br>${t.n?"n = "+fmt(t.n):""}${t.note?`<br><span style="color:var(--mut)">${esc(t.note)}</span>`:""}</td><td><span class="pill" style="color:${RES[t.resultat]};border-color:${RES[t.resultat]}">${esc(t.resultat)}</span></td><td>${t.pmid?`<a href="https://pubmed.ncbi.nlm.nih.gov/${t.pmid}/" target="_blank">PMID ${t.pmid}</a> <span class="ok" title="Vérifié sur PubMed">✓</span>`:'<span class="ko">non vérifié</span>'}</td></tr>`).join("")}</table></div>
    <div class="sec"><h4>Paysage de la littérature et exhaustivité</h4>${landscape(q)}</div>
    <div class="sec"><h4>Recommandations</h4>${(q.recommandations||[]).length?`<table class="t">${q.recommandations.map(r=>`<tr><td><span class="pill ${r.origine==="FR"?"fr":"int"}">${r.origine==="FR"?"FR":"INT"}</span></td><td><b>${esc(r.societe)}</b> ${r.annee}<br>${esc(r.texte_court)}</td><td><span class="pill">${esc(r.force)}</span></td></tr>`).join("")}</table>`:'<div class="empty">Aucune recommandation renseignée : à documenter par l\'agent « guidelines ».</div>'}</div>
    <div class="sec"><h4>Essais en cours</h4>${ongoing(q).length?`<table class="t">${ongoing(q).map(e=>`<tr><td><a href="https://clinicaltrials.gov/study/${e.nct}" target="_blank"><b>${esc(e.acronyme||e.nct)}</b></a><br><span style="color:var(--mut)">${esc(e.titre).slice(0,90)}</span></td><td>n = ${fmt(e.n_prevu)}<br><span style="color:var(--mut)">fin ${esc(e.fin_prevue||"?")}</span></td><td>${e.auto?'<span class="pill auto" title="Appariement automatique, à valider">auto</span>':""}</td></tr>`).join("")}</table>`:'<div class="empty">Aucun grand essai actif trouvé sur ClinicalTrials.gov (registres ISRCTN, ANZCTR, EU CTIS à ajouter).</div>'}</div>
    <div class="sec"><h4>Historique</h4>${(q.historique||[]).map(h=>`<div style="font-size:12.5px"><span style="color:var(--mut)">${esc(h.date)}</span> : ${h.ancien?esc((ST[h.ancien]||{}).s||h.ancien)+" → ":""}<b>${esc((ST[h.nouveau]||{}).s||h.nouveau)}</b> · ${esc(h.raison)}</div>`).join("")}</div>
    <div class="sec" style="font-size:12px;color:var(--mut)">Revue : ${esc(q.derniere_revue)} → prochaine ${esc(q.prochaine_revue)} · ${src?`<a href="${src}" target="_blank">voir la fiche source</a>`:`<span class="idchip">${esc(q.fichier)}</span>`}<br>${esc(q.source_donnees||"")}</div>`;
  box.querySelectorAll("[data-zd]").forEach(a=>a.onclick=()=>zoom(a.dataset.zd,null));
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
     <span title="Publications de réanimation qui ne correspondent à aucune question : trou de la carte ou requête trop étroite"><b style="color:#ffd38a;font-size:20px">${V.n_orphelines}</b> orphelines</span>
     <span style="margin-left:auto;font-size:12px">${pt.rct||0} RCT · ${pt.ma||0} MA · ${pt.reco||0} recos</span></div>
   <div class="list">${(V.appariees||[]).slice(0,5).map(a=>`<div class="item" data-q="${a.questions[0]}"><span class="ic">🔗</span><div><b>${esc(a.titre)}</b><small>${esc(a.revue)} · ${esc(a.type)} → ${a.questions.map(esc).join(", ")}</small></div></div>`).join("")}</div>
   <details style="margin-top:8px"><summary style="cursor:pointer;color:var(--mut);font-size:12.5px">Orphelines à trier par le cartographe (${V.n_orphelines})</summary><div class="list" style="margin-top:6px">${(V.orphelines||[]).slice(0,25).map(o=>`<a class="item" href="https://pubmed.ncbi.nlm.nih.gov/${o.pmid}/" target="_blank" style="color:inherit;text-decoration:none"><span class="ic">◌</span><div><b>${esc(o.titre)}</b><small>${esc(o.revue)} · ${esc(o.type)}</small></div></a>`).join("")}</div></details>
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

/* ---------------- Wiring ---------------- */
function select(id){
  state.sel=id; const q=Q.find(x=>x.id===id);
  if(q && state.focus && state.focus!==q.domaine){ zoom(q.domaine,null); return; }
  history.replaceState(null,"","#"+[state.focus||"",state.pfocus||"",state.sel||""].join("/"));
  radar(); detail(); const d=document.getElementById("detail"); d.scrollTop=0; if(innerWidth<1200) d.scrollIntoView({behavior:"smooth"});
}
function refresh(){ chips(); radar(); watch(); matrix(); detail(); }
function init(){
  const themes=[...new Set(Q.flatMap(q=>q.themes||[]))].sort();
  const sel=document.getElementById("theme"); themes.forEach(t=>sel.insertAdjacentHTML("beforeend",`<option value="${esc(t)}">#${esc(t)}</option>`));
  sel.onchange=()=>{state.theme=sel.value; refresh();};
  document.getElementById("q").oninput=e=>{state.q=e.target.value.trim(); refresh();};
  const [f,pf,s]=decodeURIComponent(location.hash.slice(1)).split("/");
  state.focus=f||null; state.pfocus=pf||null; state.sel=s||null; W=targetWeights();
  kpis(); chips(); radar(); detail(); matrix(); bars(); veille(); watch(); timeline();
  document.getElementById("foot").textContent=`Généré le ${D.genere_le} · ${Q.length} questions · ${DOMS.length} domaines · ${P.length} thématiques · grille de maturité v0.1 · méthode d'exhaustivité : 03_Exhaustivite.md`;
  let to; addEventListener("resize",()=>{clearTimeout(to); to=setTimeout(()=>{radar();timeline();detail();},150);});
}
init();
