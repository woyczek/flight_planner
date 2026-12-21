// Invented source tracks; exercised through the real page API without a browser.
import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const ctx={window:{}};vm.runInNewContext(fs.readFileSync(new URL('../frame/aerodb/chart_candidates.js',import.meta.url),'utf8'),ctx);
const C=ctx.window.AeroDBChartCandidates,sha='a'.repeat(64),types=['all','glider','helicopter','jet','powered-aircraft','towing','turboprop','ultralight'];
const meta=type=>({runways:['13'],hands:['MG'],phase:'unknown',aircraftTypes:[type],aircraftScope:'explicit',aircraftBasis:'trace',closed:false,altitudeFt:1400,heightFt:1300});
const api={chartPages:async()=>({state:'ok',pages:[{state:'current',genres:['VAC'],sha256:sha,page:1,georef:{box:[0,0,100,100],corners:[[0,0],[1,0],[1,1],[0,1]]}}]})};
let assertions=0;
for(const type of types){
 const job=async()=>({ok:true,state:'ok',trackWidthPt:1,traces:[{id:'one',segments:[[[20,30],[40,30]]],meta:meta(type)}]});
 const read=await C.read(job,sha,1,true);assert.equal(read.state,'ok');assert.equal(read.traces[0].meta.aircraftTypes[0],type);
 const found=await C.found(job,api,'ZZAA');assert.equal(found.state,'ok');assert.equal(found.traces[0].aircraftTypes[0],type);assertions+=4;
}
for(const pair of [['powered-aircraft','ultralight'],['powered-aircraft','helicopter'],['glider','towing']]){
 const job=async()=>({ok:true,state:'ok',trackWidthPt:1,traces:[{id:'one',segments:[[[20,30],[40,30]]],meta:meta(pair[0])},{id:'two',segments:[[[42,30],[62,30]]],meta:meta(pair[1])}]});
 const found=await C.found(job,api,'ZZAA');assert.equal(found.traces.length,2);assert.equal(found.traces[0].aircraftTypes[0],pair[0]);assert.equal(found.traces[1].aircraftTypes[0],pair[1]);assertions+=3;
}
// A genuine second category on a coincident VACH is not a VAC recall.
for(const type of ['ultralight','helicopter','powered-aircraft']){
 const sha2='b'.repeat(64),pages=await api.chartPages();
 const api2={chartPages:async()=>({state:'ok',pages:[pages.pages[0],{...pages.pages[0],genres:['VACH'],sha256:sha2}]})};
 const job=async q=>({ok:true,state:'ok',trackWidthPt:1,traces:[{id:q.args.sha256,segments:[[[20,30],[40,30]]],meta:meta(q.args.sha256===sha?'powered-aircraft':type)}]});
 const found=await C.found(job,api2,'ZZAA');assert.equal(found.traces.length,type==='powered-aircraft'?1:2);assertions++;
}
console.log(`${assertions} category transport assertions passed`);
