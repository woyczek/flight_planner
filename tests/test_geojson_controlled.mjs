// Invented openAIP polygons: retain published controlled classes without guessing a kind.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const context=vm.createContext({window:{},console,localStorage:{getItem:()=>null},Math,Set,Map});
vm.runInContext(fs.readFileSync(new URL('../shared/aero_sources.js',import.meta.url),'utf8'),context);
const read=feature=>context.window.AeroSources.geojson(feature,'invented_asp.geojson').airspaces;
const feature=(type,icaoClass,name='INVENTED AREA')=>({type:'Feature',properties:{_id:'invented',name,type,icaoClass,country:'ZZ',upperLimit:{value:95,unit:6,referenceDatum:1},lowerLimit:{value:45,unit:6,referenceDatum:1}},geometry:{type:'Polygon',coordinates:[[[10,50],[11,50],[11,51],[10,51],[10,50]]]}});
let assertions=0;
for(let cls=0;cls<=4;cls++){
 const result=read(feature(0,cls));assert.equal(result.length,1);assert.equal(result[0].type,'OTHER');assert.equal(result[0].cls,'ABCDE'[cls]);assert.equal(result[0].src,'openaip');assert.equal(result[0].rings.length,1);assertions+=5;
}
for(const cls of [5,6,7,8,null,undefined,-1,99]){assert.equal(read(feature(0,cls)).length,0);assertions++;}
for(const type of [null,undefined,-1,99]){assert.equal(read(feature(type,2)).length,0);assertions++;}
assert.equal(read(feature(0,6,'INVENTED TMA CTR CONTROLLED')).length,0);assertions++;
assert.equal(read(feature(0,2,'INVENTED FIS AREA'))[0].type,'OTHER');assertions++;
assert.equal(read(feature(4,3))[0].type,'CTR');assertions++;
assert.equal(read(feature(1,7))[0].type,'R');assertions++;
const original=feature(0,2);const before=JSON.stringify(original);read(original);assert.equal(JSON.stringify(original),before);assertions++;
console.log(`${assertions} invented GeoJSON assertions OK`);
