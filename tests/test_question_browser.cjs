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
    await call('Page.navigate',{url:'file://'+path.join(root,'docs/index.html')+'?verification='+Date.now()+'#REIN/REIN-ACID/SSC26-96'});
    await waitFor(`document.querySelector('#detail h2')?.textContent.includes('Bicarbonate')`);
    assert.ok(await evaluate(`document.querySelector('.lit-question-pico').compareDocumentPosition(document.querySelector('.lit-recommendations')) & Node.DOCUMENT_POSITION_FOLLOWING`));
    assert.ok(await evaluate(`!!document.querySelector('.lit-chart [data-lit-pub="JUNG-2025"]')`));
    assert.ok(await evaluate(`document.querySelector('.lit-recommendations').textContent.includes('Très faible')`));
    await evaluate(`document.querySelector('[data-lit-tab="citations"]').click()`);
    assert.equal(await evaluate(`document.querySelector('[data-lit-tab="citations"]').getAttribute('aria-selected')`),'true');
    assert.ok(await evaluate(`document.querySelectorAll('.lit-edge').length>0`));
    await evaluate(`document.querySelector('.lit-graph [data-lit-pub="EVANS-2021"]').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))`);
    assert.equal(await evaluate(`questionUI(MQ.find(q=>q.id==='SSC26-96')).pub`),'EVANS-2021');
    await evaluate(`document.querySelector('[data-lit-tab="frise"]').click()`);
    assert.equal(await evaluate(`document.querySelector('.lit-chart [data-lit-pub="EVANS-2021"]').getAttribute('aria-pressed')`),'true');
    await evaluate(`document.querySelector('[data-lit-tab="citations"]').click();const checkbox=document.querySelector('[data-lit-neighbors]');checkbox.checked=true;checkbox.dispatchEvent(new Event('change',{bubbles:true}));`);
    assert.ok(await evaluate(`document.querySelectorAll('.lit-graph .lit-node').length<=25`));
    assert.ok(await evaluate(`document.querySelector('[data-lit-graph-page]')!==null`));
    await evaluate(`document.querySelector('.lit-edge').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))`);
    assert.ok(await evaluate(`document.querySelector('.lit-edge-proof')?.textContent.includes('cite')`));
    await evaluate(`document.querySelector('[data-lit-tab="liste"]').click()`);
    assert.ok(await evaluate(`document.querySelector('#lit-panel-liste table')!==null`));
    await evaluate(`select('SSC26-42');const control=document.querySelector('[data-lit-scope]');control.value='corpus';control.dispatchEvent(new Event('change',{bubbles:true}));`);
    assert.ok(await evaluate(`filteredPublications(MQ.find(q=>q.id==='SSC26-42')).length>=16`));
    await evaluate(`const type=document.querySelector('[data-lit-type]');type.value='reco';type.dispatchEvent(new Event('change',{bubbles:true}));`);
    assert.ok(await evaluate(`filteredPublications(MQ.find(q=>q.id==='SSC26-42')).every(p=>p.type==='reco')`));
    await evaluate(`select('SSC26-96');const u=questionUI(MQ.find(q=>q.id==='SSC26-96'));u.pub='JUNG-2025';u.tab='frise';u.neighbors=false;detail();document.querySelector('#detail').scrollTop=0;window.scrollTo(0,0);`);
    await pause(200);
    const desktop=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
    fs.writeFileSync('/private/tmp/icu-atlas-question-desktop.png',Buffer.from(desktop.data,'base64'));
    await evaluate(`document.querySelector('[data-lit-wide]').click();document.querySelector('.lit-explorer').scrollIntoView({block:'start'});`);
    assert.ok(await evaluate(`document.querySelector('.grid').classList.contains('question-wide')`));
    await pause(150);
    const frise=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
    fs.writeFileSync('/private/tmp/icu-atlas-question-frise.png',Buffer.from(frise.data,'base64'));
    await evaluate(`document.querySelector('[data-lit-tab="citations"]').click();document.querySelector('.lit-explorer').scrollIntoView({block:'start'});`);
    await pause(150);
    const graph=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
    fs.writeFileSync('/private/tmp/icu-atlas-question-citations.png',Buffer.from(graph.data,'base64'));
    await evaluate(`questionUI(MQ.find(q=>q.id==='SSC26-96')).wide=false;detail();`);
    await call('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:false});
    await evaluate(`detail();document.querySelector('#detail').scrollIntoView({block:'start'});`);
    await pause(250);
    assert.ok(await evaluate(`document.documentElement.scrollWidth<=window.innerWidth+1`),'mobile page must not overflow horizontally');
    const mobile=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
    fs.writeFileSync('/private/tmp/icu-atlas-question-mobile.png',Buffer.from(mobile.data,'base64'));
    assert.deepEqual(errors,[]);
    console.log('OK navigateur : PICO, recommandations, sélection synchronisée, citations, filtres, clavier et mobile.');
    console.log('Captures : /private/tmp/icu-atlas-question-{desktop,mobile}.png');
  }finally{ws.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
