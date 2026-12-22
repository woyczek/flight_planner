// Invented per-observation references and aircraft types through launcher -> Map.
import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const ctx={window:{}};vm.runInNewContext(fs.readFileSync(new URL('../frame/aerodb/chart_candidates.js',import.meta.url),'utf8'),ctx);
const C=ctx.window.AeroDBChartCandidates,sha='a'.repeat(64),obs={altitudeFt:2200,heightFt:null,altitudeReference:'AMSL',heightReference:null,aircraftTypes:['ultralight'],aircraftBasis:'caption',source:{sha256:sha,page:1,box:[10,20,30,40]}},meta={runways:[],hands:[],phase:'unknown',aircraftTypes:['ultralight'],aircraftScope:'explicit',aircraftBasis:'trace',closed:false,altitudeFt:2200,heightFt:null,verticalObservations:[obs]};
const response=m=>({ok:true,state:'ok',trackWidthPt:1,traces:[{id:'one',segments:[[[20,30],[40,30]]],meta:m}]});let n=0;
for(const ref of [null,'AMSL','MSL','STD']){const m=structuredClone(meta);m.verticalObservations[0].altitudeReference=ref;assert.equal((await C.read(async()=>response(m),sha,1,true)).state,'ok');n++;}
for(const change of [r=>r.altitudeReference='AGL',r=>r.heightReference='AMSL',r=>r.source.page=2001,r=>r.source.box=[NaN,20,30,40],r=>r.aircraftBasis='guessed']){const m=structuredClone(meta);change(m.verticalObservations[0]);assert.equal((await C.read(async()=>response(m),sha,1,true)).state,'refused');n++;}
const api={chartPages:async()=>({state:'ok',pages:[{state:'current',genres:['VAC'],sha256:sha,page:1,georef:{box:[0,0,100,100],corners:[[2,48],[2.01,48],[2.01,48.01],[2,48.01]]}}]})};
const found=await C.found(async()=>response(meta),api,'ZZAA');assert.equal(found.traces[0].verticalObservations[0].aircraftTypes[0],'ultralight');n++;
globalThis.window={};const {foundSanitize}=await import('../modules/maps/circuits.js');assert.equal(foundSanitize(found).items[0].verticalObservations[0].altitudeReference,'AMSL');n++;
const m=structuredClone(meta);m.verticalObservations=Array.from({length:128},()=>structuredClone(obs));assert.equal((await C.read(async()=>response(m),sha,1,true)).state,'ok');m.verticalObservations.push(obs);assert.equal((await C.read(async()=>response(m),sha,1,true)).state,'refused');n+=2;
console.log(n+' vertical-observation assertions passed');

const separate=structuredClone(found);separate.traces[0].altitudeFt=2200;separate.traces[0].heightFt=1400;assert.equal(foundSanitize(separate,0).items[0].coteBad,false);assert.equal(foundSanitize(separate,0).items[0].heightFt,1400);console.log('2 no-global-elevation-inference assertions passed');
