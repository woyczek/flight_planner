// Entirely invented child payloads and page coordinates; no browser or network.
import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const ctx={window:{}};vm.runInNewContext(fs.readFileSync(new URL('../frame/aerodb/chart_candidates.js',import.meta.url),'utf8'),ctx);
const C=ctx.window.AeroDBChartCandidates,sha='a'.repeat(64);
const metadata={runways:['13'],hands:['MG'],phase:'unknown',aircraftTypes:['helicopter'],aircraftScope:'explicit',closed:false,altitudeFt:null,heightFt:null};
const payload=m=>({ok:true,state:'ok',traces:[{id:'invented',segments:[[[20,20],[40,40]]],meta:m}]});
let assertions=0;
for(const aircraftBasis of ['trace','heading','none']){
 const m={...metadata,aircraftBasis},job=async()=>payload(m);
 const read=await C.read(job,sha,1,true);assert.equal(read.state,'ok');assert.equal(read.traces[0].meta.aircraftBasis,aircraftBasis);assertions+=2;
 const api={chartPages:async()=>({state:'ok',pages:[{state:'current',genres:['VACH'],sha256:sha,page:1,georef:{box:[0,0,100,100],corners:[[0,0],[1,0],[1,1],[0,1]]}}]})};
 const found=await C.found(job,api,'ZZAA');assert.equal(found.state,'ok');assert.equal(found.traces[0].aircraftBasis,aircraftBasis);assert.equal(found.traces[0].aircraftTypes[0],'helicopter');assertions+=3;
}
assert.equal((await C.read(async()=>payload(metadata),sha,1,true)).state,'ok');assertions++;
for(const aircraftBasis of [null,true,{},'HELIPORT','available']){assert.equal((await C.read(async()=>payload({...metadata,aircraftBasis}),sha,1,true)).state,'refused');assertions++;}
console.log(`${assertions} aircraft-basis assertions passed`);
