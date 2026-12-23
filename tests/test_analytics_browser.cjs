// Optional integration test. Requires a temporary headless Chrome on ATLAS_CHROME_PORT (default 9338).
// No dependencies; Node's built-in WebSocket speaks the Chrome DevTools protocol.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const port=process.env.ATLAS_CHROME_PORT||9338;
const root=path.resolve(__dirname,'..');
const pause=ms=>new Promise(r=>setTimeout(r,ms));

(async()=>{
  const pages=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const target=pages.find(p=>p.type==='page');assert.ok(target,'Chrome page required');
  const ws=new WebSocket(target.webSocketDebuggerUrl),pending=new Map(),errors=[];let id=0;
  await new Promise((resolve,reject)=>{ws.addEventListener('open',resolve,{once:true});ws.addEventListener('error',reject,{once:true});});
  ws.addEventListener('message',event=>{
    const message=JSON.parse(event.data);
    if(message.method==='Runtime.exceptionThrown')errors.push(message.params.exceptionDetails.text+' '+(message.params.exceptionDetails.exception?.description||''));
    if(message.id){const p=pending.get(message.id);if(p){pending.delete(message.id);message.error?p.reject(new Error(message.error.message)):p.resolve(message.result);}}
  });
  const call=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}));});
  const evaluate=async(expression)=>{
    const r=await call('Runtime.evaluate',{expression:'{'+expression+'}',awaitPromise:true,returnByValue:true});
    if(r.exceptionDetails)throw new Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text);
    return r.result.value;
  };
  const waitFor=async(expression)=>{for(let i=0;i<100;i++){if(await evaluate(expression))return;await pause(100);}throw new Error('Timeout: '+expression);};
  try{
    await call('Runtime.enable');await call('Page.enable');
    await call('Emulation.setDeviceMetricsOverride',{width:1500,height:1100,deviceScaleFactor:1,mobile:false});
    await call('Page.navigate',{url:'file://'+path.join(root,'docs/index.html')});
    await waitFor(`!!document.querySelector('#q')&&typeof MQ!=='undefined'`);
    assert.ok(await evaluate(`document.querySelector('.search-central').compareDocumentPosition(document.querySelector('.grid')) & Node.DOCUMENT_POSITION_FOLLOWING`));
    await evaluate(`const input=document.querySelector('#q');input.value='acidemie bicarbonate';input.dispatchEvent(new Event('input',{bubbles:true}));`);
    assert.ok(await evaluate(`!!document.querySelector('[data-read="SSC26-96"]')`));
    await evaluate(`document.querySelector('[data-read="SSC26-96"]').click();const u=questionUI(MQ.find(q=>q.id==='SSC26-96'));u.pub='SSC-2026';detail();`);
    assert.ok(await evaluate(`!!document.querySelector('.lit-links [data-reco="SSC-2026"]')`));
    await evaluate(`document.querySelector('.lit-links [data-reco="SSC-2026"]').click()`);
    assert.ok(await evaluate(`document.querySelectorAll('#mind [data-read]').length>1`));
    assert.ok(await evaluate(`location.search.includes('reco=SSC-2026')`));
    assert.ok(await evaluate(`!!document.querySelector('#mind .reco-result-text')`));
    await evaluate(`document.querySelector('#mind [data-read]').click()`);
    assert.ok(await evaluate(`document.querySelectorAll('#mind [data-read]').length>1`),'recommendation list stays visible while reading');
    await call('Page.reload');
    await waitFor(`document.querySelector('#search-context')?.textContent.includes('Résumé de la reco')`);
    await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:false});
    await evaluate(`detail();`);
    await pause(250);
    assert.ok(await evaluate(`document.documentElement.scrollWidth<=innerWidth+1`),'mobile search must not overflow');
    await call('Page.navigate',{url:'file://'+path.join(root,'docs/developpeur.html')});
    await waitFor(`!!document.querySelector('#dev-results [data-dev-pub]')`);
    assert.equal(await evaluate(`document.querySelectorAll('#dev-results tbody tr').length`),25);
    await evaluate(`const input=document.querySelector('#dev-search');input.value='JUNG-2025';input.dispatchEvent(new Event('input',{bubbles:true}));`);
    assert.equal(await evaluate(`document.querySelectorAll('#dev-results tbody tr').length`),1);
    await evaluate(`document.querySelector('#dev-results [data-dev-pub]').click()`);
    assert.ok(await evaluate(`document.querySelector('#dev-publication').textContent.includes('rattachement')`));
    assert.ok(await evaluate(`document.querySelector('#dev-publication a[href*="SSC26-96"]')!==null`));
    await evaluate(`document.querySelector('#dev-task').value='questions_a_ranger';document.querySelector('#dev-task').dispatchEvent(new Event('change',{bubbles:true}));`);
    assert.ok(await evaluate(`document.querySelector('#dev-task-results').textContent.includes('à ranger')`));
    assert.ok(await evaluate(`document.documentElement.scrollWidth<=innerWidth+1`),'mobile dashboard must not overflow');
    assert.ok(await evaluate(`!window.Plotly&&!window.ATLAS_PROFILES`),'analytics must load on demand');
    await evaluate(`document.querySelector('#csv-analytics').open=true`);
    await waitFor(`!!document.querySelector('#csv-completeness .main-svg')&&document.querySelector('#analytics-status').textContent.includes('Analyse de')`);
    assert.equal(await evaluate(`document.querySelector('#csv-table').value`),'couverture_publications');
    assert.equal(await evaluate(`AtlasAnalytics.filteredRows().length`),2181);
    await evaluate(`document.querySelector('#csv-table').value='publications';document.querySelector('#csv-table').dispatchEvent(new Event('change',{bubbles:true}));`);
    await waitFor(`document.querySelector('#analytics-status').textContent.includes('Analyse de publications')`);
    await evaluate(`document.querySelector('#csv-column').value='doi';document.querySelector('#csv-column').dispatchEvent(new Event('change',{bubbles:true}));document.querySelector('#csv-presence').value='missing';document.querySelector('#csv-presence').dispatchEvent(new Event('change',{bubbles:true}));`);
    await waitFor(`document.querySelector('#csv-completeness').data[1].x.length>0`);
    assert.ok(await evaluate(`AtlasAnalytics.filteredRows().length>0&&AtlasAnalytics.filteredRows().every(r=>!r.doi)`));
    await evaluate(`document.querySelector('#csv-reset').click();document.querySelector('#csv-column').value='annee';document.querySelector('#csv-column').dispatchEvent(new Event('change',{bubbles:true}));document.querySelector('#csv-chart-type').value='histogram';document.querySelector('#csv-chart-type').dispatchEvent(new Event('change',{bubbles:true}));`);
    await waitFor(`document.querySelector('#csv-distribution').data[0].type==='histogram'`);
    assert.ok(await evaluate(`document.querySelector('#csv-distribution').data[0].x.every(Number.isFinite)`));
    await evaluate(`document.querySelector('#csv-chart-type').value='bar';document.querySelector('#csv-chart-type').dispatchEvent(new Event('change',{bubbles:true}));`);
    await waitFor(`document.querySelector('#csv-distribution').data[0].type==='bar'`);
    await pause(200);
    await evaluate(`const chart=document.querySelector('#csv-completeness');chart.emit('plotly_click',{points:[{customdata:'doi',curveNumber:1}]});`);
    assert.equal(await evaluate(`document.querySelector('#csv-presence').value`),'missing');
    assert.ok(await evaluate(`AtlasAnalytics.filteredRows().every(r=>!r.doi)`));
    await evaluate(`document.querySelector('#csv-table').value='physio';document.querySelector('#csv-table').dispatchEvent(new Event('change',{bubbles:true}));`);
    await waitFor(`document.querySelector('#analytics-status').textContent.includes('Analyse de physio')`);
    assert.equal(await evaluate(`AtlasAnalytics.filteredRows().length`),0);
    await evaluate(`document.querySelector('#csv-table').value='publications';document.querySelector('#csv-table').dispatchEvent(new Event('change',{bubbles:true}));`);
    await waitFor(`document.querySelector('#analytics-status').textContent.includes('Analyse de publications')`);
    await evaluate(`const input=document.querySelector('#csv-search');input.value='JUNG-2025';input.dispatchEvent(new Event('input',{bubbles:true}));`);
    assert.equal(await evaluate(`AtlasAnalytics.filteredRows().length`),1);
    assert.ok(await evaluate(`document.documentElement.scrollWidth<=innerWidth+1`),'analytics must not overflow on mobile');
    await call('Emulation.setDeviceMetricsOverride',{width:1400,height:1000,deviceScaleFactor:1,mobile:false});
    await evaluate(`document.querySelector('#csv-reset').click();document.querySelector('#csv-analytics').scrollIntoView({block:'start'});`);
    await pause(200);
    const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
    fs.writeFileSync('/private/tmp/icu-atlas-analytics.png',Buffer.from(shot.data,'base64'));
    assert.deepEqual(errors,[]);
    console.log('OK navigateur : recherche, tableau de bord, analyses Plotly, complétude, clics, histogramme, table vide et mobile.');
  }finally{ws.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
