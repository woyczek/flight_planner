// Invented native anchors and separately published off-sheet endpoints.
import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const ctx={window:{}};vm.runInNewContext(fs.readFileSync(new URL('../frame/aerodb/chart_candidates.js',import.meta.url),'utf8'),ctx);
const C=ctx.window.AeroDBChartCandidates,sha='a'.repeat(64),reference={target:'E2',position:[2.5,49.5],sources:[{sha256:sha,page:7}],datum:null,requiresReview:true};
const meta={runways:[],hands:[],phase:'unknown',aircraftTypes:['all'],aircraftScope:'default-all',aircraftBasis:'none',closed:null,altitudeFt:null,heightFt:null};
const trace={id:'ZZZZ:VAC:invented',segments:[[[20,30],[40,30]]],meta,reference},payload=t=>({ok:true,state:'ok',trackWidthPt:1,traces:[t]});let assertions=0;
globalThis.window={};
const {foundSanitize}=await import('../modules/maps/circuits.js');
const {paint}=await import('../modules/maps/lib/trace_paint.js');
for(const kind of ['VAC','VACH']){
 const api={chartPages:async()=>({state:'ok',pages:[{state:'current',genres:[kind],sha256:sha,page:3,georef:{box:[0,0,100,100],corners:[[1,48],[2,48],[2,49],[1,49]]}}]})};
 const result=await C.found(async()=>payload(trace),api,'ZZAA');assert.equal(result.state,'ok');assert.equal(result.traces.length,1);assert.deepEqual([...result.traces[0].segments[0][1]],[2.5,49.5]);assert.deepEqual([...result.traces[0].segments[0][0]],[1.2,48.3]);assert.equal(result.traces[0].reference.requiresReview,true);assert.equal(result.traces[0].reference.datum,null);assertions+=6;
 const item=foundSanitize(result).items[0],lines=[];
 const canvas=new Proxy({globalAlpha:1,lineTo:(x,y)=>lines.push([x,y])},{get:(o,k)=>k in o?o[k]:(()=>{})});
 assert.equal(paint(canvas,(lat,lon)=>({x:lon,y:lat}),{...item,aircraft:item.family,kind:item.nature,label:null,arrows:[]},{state:'unreviewed'}),true);
 assert.ok(lines.some(p=>p[0]===2.5 && p[1]===49.5));assertions+=2;

 // A bad page verdict never gains permission from the endpoint coordinates.
 const badApi={chartPages:async()=>{const r=await api.chartPages();r.pages[0].tracks='bad';return r;}};
 assert.equal((await C.found(async()=>payload(trace),badApi,'ZZAA')).traces?.length??0,0);assertions++;
}
for(const edit of [r=>r.position=[181,0],r=>r.position=[NaN,0],r=>r.sources[0].sha256='b'.repeat(64),r=>r.sources[0].page=2001,r=>r.datum='WGS84',r=>r.requiresReview=false,r=>r.target='../E2',r=>r.sources=[]]){
 const t=structuredClone(trace);edit(t.reference);assert.equal((await C.read(async()=>payload(t),sha,3,true)).state,'refused');assertions++;
}
for(const segments of [null,[],[null],[[[0,0]]]]){
 assert.equal((await C.read(async()=>payload({...trace,segments}),sha,3,true)).state,'refused');assertions++;
}
for(const page of [1,2000]){const t=structuredClone(trace);t.reference.sources[0].page=page;assert.equal((await C.read(async()=>payload(t),sha,3,true)).state,'ok');assertions++;}
console.log(`${assertions} reference-to-Map assertions passed`);
