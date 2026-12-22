// Invented approach/pattern pages, source categories and independent cotes.
import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const ctx={window:{}};vm.runInNewContext(fs.readFileSync(new URL('../frame/aerodb/chart_candidates.js',import.meta.url),'utf8'),ctx);
const C=ctx.window.AeroDBChartCandidates,sha='a'.repeat(64),meta={runways:[],hands:[],phase:'arrival',aircraftTypes:['helicopter'],aircraftScope:'explicit',aircraftBasis:'trace',closed:false,altitudeFt:1400,heightFt:1100};
const pages=[1,2].map(page=>({state:'current',genres:['VACH'],sha256:sha,page,georef:{box:[0,0,page*100,page*100],corners:[[2,48],[2.01,48],[2.01,48.01],[2,48.01]]}}));
async function read(change=()=>{}){const values=[structuredClone(meta),structuredClone(meta)];change(values[1]);return C.found(async q=>({ok:true,state:'ok',trackWidthPt:1,traces:[{id:'p'+q.args.page,segments:[[[20*q.args.page,30*q.args.page],[40*q.args.page,30*q.args.page]]],meta:values[q.args.page-1]}]}),{chartPages:async()=>({state:'ok',pages})},'ZZAA');}
let n=0,r=await read();assert.equal(r.traces.length,1);assert.equal(r.traces[0].page,2);assert.equal(r.traces[0].duplicateSources[0].page,1);n+=3;
for(const change of [m=>m.aircraftTypes=['ultralight'],m=>m.altitudeFt=1600,m=>m.hands=['MG'],m=>m.phase='departure']){assert.equal((await read(change)).traces.length,2);n++;}
const old=pages[1].sha256;pages[1].sha256='b'.repeat(64);assert.equal((await read()).traces.length,2);n++;pages[1].sha256=old;
console.log(n+' VACH level-copy assertions passed');

pages[0].genres=['VAC'];const mixed=await read();assert.equal(mixed.traces.length,1);assert.equal(mixed.traces[0].page,2);console.log('2 kept-copy recall assertions passed');
