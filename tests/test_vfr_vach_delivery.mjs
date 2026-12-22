import fs from 'node:fs';import vm from 'node:vm';import assert from 'node:assert/strict';
const box={window:{},document:{currentScript:{src:"https://invented.invalid/frame/aerodb/aerodb.js"}},console,setTimeout,clearTimeout,URL,AbortController};vm.createContext(box);
vm.runInContext(fs.readFileSync('frame/aerodb/aerodb.js','utf8'),box);
const sha='a'.repeat(64),ref={sha256:sha,page:7,chartKind:'VACH'};
const invented={schema:2,ad:'LFZZ',points:[{code:'HA',role:'reporting_point',lat:52,lon:12,sources:[ref],chartKinds:['VACH'],sha256:sha,page:7}],routes:[],notes:[]};
const db=box.window.AeroDB.create({reader:{read:async path=>path==='sia/vfr/LFZZ.json'?{value:invented}:null},airports:false,zones:{}});
const kept=await db.vfrRoutes('LFZZ');assert.equal(kept.points[0].sources[0].page,7);
box.S={vrpBase:new Map([['LFZZ',[{id:'ZZ-N',code:'N',name:'North',lat:52,lon:12.0001}]]]),vfr:new Map([['LFZZ',kept]])};box.MapsRender={vrpNorm:s=>String(s||'').replace(/\s/g,'').toUpperCase()};box.dLon=(a,b)=>a-b;
let source=fs.readFileSync('modules/maps/vfr.js','utf8').replace(/^import[\s\S]*?;[ \t]*(?:\/\/[^\n]*)?$/gm,'').replace(/\bexport /g,'');
vm.runInContext(source+'\nglobalThis.mapReporting={reportPoints};',box);
let rows=box.mapReporting.reportPoints('LFZZ');assert.equal(rows.length,2,'a different nearby published code must survive');assert.equal(rows.find(p=>p.code==='HA').sources[0].sha256,sha);
kept.points[0].code='N';rows=box.mapReporting.reportPoints('LFZZ');assert.equal(rows.length,1);assert.equal(rows[0].sources[0].page,7);
if(process.argv[2]){
 const real=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 box.S.vrpBase.set(real.ad,[]);box.S.vfr.set(real.ad,real);rows=box.mapReporting.reportPoints(real.ad);
 assert.equal(rows.length,19);for(const code of ['HA','HB','HC','HD','NE','W2'])assert.ok(rows.some(p=>p.code===code&&p.chartKinds.includes('VACH')),code);
 console.log('LFML: 19 points reach the production Map selector, including 6 VACH additions');
}
console.log('Invented VACH: actual AeroDB API and Map selector preserve source identities and distinct nearby codes');
