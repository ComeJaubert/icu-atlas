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
    assert.equal(await evaluate(`document.querySelectorAll('[data-attach-edge]').length`),12);
    assert.ok(await evaluate(`attachmentRows().every(r=>['propose','a_reexaminer'].includes(r.etat))`));
    await evaluate(`document.querySelector('[data-attach-edge]').dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))`);
    assert.ok(await evaluate(`document.querySelector('#attach-detail').textContent.includes('Justification de la proposition')`));
    assert.ok(await evaluate(`document.querySelector('#attach-detail').textContent.includes(attachmentCandidates[attachmentSelection].publication)`));
    await evaluate(`document.querySelector('#attach-next').click()`);
    assert.equal(await evaluate(`attachmentPage`),1);
    await evaluate(`const input=document.querySelector('#attach-search');input.value=attachmentRows()[0].question;window.testAttachmentQuestion=input.value;input.dispatchEvent(new Event('input',{bubbles:true}));`);
    assert.ok(await evaluate(`attachmentRows().length>0&&attachmentRows().every(r=>r.question===window.testAttachmentQuestion)`));
    await evaluate(`document.querySelector('#attach-search').value='SSC26-96';const control=document.querySelector('#attach-state');control.value='rejete';control.dispatchEvent(new Event('change',{bubbles:true}));`);
    assert.ok(await evaluate(`attachmentRows().length>0&&attachmentRows().every(r=>r.etat==='rejete')`));
    await evaluate(`document.querySelector('[data-attach-kind="question"]').dispatchEvent(new MouseEvent("click",{bubbles:true}))`);
    assert.ok(await evaluate(`document.querySelector('#attach-detail').textContent.includes('Motif de la décision')`));
    assert.ok(await evaluate(`document.documentElement.scrollWidth<=innerWidth+1`),'mobile attachment graph scrolls inside its container');
    await call('Emulation.setDeviceMetricsOverride',{width:1400,height:1000,deviceScaleFactor:1,mobile:false});
    await evaluate(`document.querySelector('#dev-attachments').scrollIntoView({block:'start'});`);
    await pause(150);
    const shot=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
    fs.writeFileSync('/private/tmp/icu-atlas-attachments.png',Buffer.from(shot.data,'base64'));
    assert.deepEqual(errors,[]);
    console.log('OK navigateur : recherche centrale, lien reco, liste persistante, rechargement, tableau de bord et mobile.');
  }finally{ws.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
