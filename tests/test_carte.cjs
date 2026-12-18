// Exercise consultation against real generated data without a browser dependency.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const data = JSON.parse(fs.readFileSync('docs/data/atlas.json', 'utf8'));
const context = vm.createContext({window:{ATLAS_DATA:data}, document:{getElementById:()=>({})}, localStorage:{getItem:()=>null}, assert});
vm.runInContext(fs.readFileSync('src/app.js','utf8').replace(/init\(\);\s*$/, ''), context);
vm.runInContext(`
assert.equal(ongoing({essais_en_cours:[{statut_ct:'termine'},{statut_ct:'recrutement'},{statut_ct:'suspendu'}]}).length,1);
const populated=P.filter(p=>themeQs(p.code).length);
assert.ok(populated.length>3);
const selected=populated.slice(0,3).map(p=>p.code);
selected.forEach(c=>BROWSE.themes.add(c));
const expected=MQ.filter(q=>[q,...kidsOf(q.id)].some(x=>qThemes(x).some(c=>selected.includes(c))));
assert.deepEqual(browseCandidates().map(q=>q.id),expected.map(q=>q.id));
assert.equal(ED.pick.size,0,'consultation must not select elements for editing');
BROWSE.themes.clear();
const unscored=Q.find(q=>!q.statut); assert.ok(unscored); assert.ok(matches(unscored));
const variant=MQ.find(q=>q.parent); assert.ok(variant);
state.q=variant.id;
assert.ok(units(browseCandidates()).some(q=>q.id===variant.parent),'search finds a collapsed variant');
state.q='un texte certainement absent 873823'; assert.equal(browseCandidates().length,0);
state.q='';
assert.ok(mindScope().doms.every(d=>d.problematiques.some(p=>themeQs(p.code).length)));
// Selecting checkboxes across pages must not activate the filter prematurely.
BROWSE.themes.add(populated[0].code); BROWSE.questions.add(MQ[0].id);
const box={innerHTML:'',querySelectorAll:()=>[],querySelector:()=>null};
browseResults(box); assert.ok(box.innerHTML.includes('Afficher les questions cochées'));
BROWSE.filtered=true; browseResults(box); assert.ok(box.innerHTML.includes('Revenir aux résultats'));
`,context);
console.log('OK : union de thématiques, recherche des variantes, questions sans statut, sélection indépendante.');
