import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const source=fs.readFileSync('tools/source-atlas/atlas.js','utf8');
const digest='a'.repeat(64),other='b'.repeat(64);
function element(){return {children:[],dataset:{},value:'',checked:false,hidden:false,textContent:'',append(...v){this.children.push(...v);},replaceChildren(...v){this.children=v;},addEventListener(){},querySelector(){return null;},removeAttribute(){},add(v){this.children.push(v);},scrollIntoView(){}};}
async function scenario(search,format='pdf') {
 const elements=new Map(),calls=[],addresses=[];
 const document={getElementById(id){if(!elements.has(id))elements.set(id,element());return elements.get(id);},createElement(){return element();},querySelectorAll(){return[];},documentElement:{},title:''};
 for (const id of ['country','family','section'])document.getElementById(id).value='all';
 const row={id:digest,sha256:digest,name:'ZZAA aircraft parking north west',names:['Invented Kilo apron'],country:'zz',countryNames:['Invented','Invented','Invented','Invented'],section:'AD 2.24',kinds:['APDC'],airport:'ZZAA',format,url:'/original/'+digest,publisherUrl:'https://publisher.invalid/a.pdf',pagesRead:[],data:[],bytes:100};
 const data={countries:[],originals:[row],charts:[],data:[]};
 const context=vm.createContext({document,console,URLSearchParams,location:{search},history:{replaceState(a,b,url){addresses.push(url);}},fetch(url){calls.push(url);return Promise.resolve({ok:true,json:async()=>url==='/catalogue.json'?data:{png:'invented',pages:2000}});},Option:function(t,v){this.text=t;this.value=v;}});
 vm.runInContext(source,context);for(let n=0;n<10;n++)await Promise.resolve();
 return {context,elements,calls,addresses,row};
}
let d=await scenario('?document='+digest+'&page=3');assert(d.calls.includes('/preview/'+digest+'/3'));assert.equal(d.elements.get('page-number').value,'3');assert.equal(d.addresses.at(-1),'?document='+digest+'&page=3');
d=await scenario('?document='+other+'&page=3');assert.equal(d.elements.get('selected-title').textContent,'Document inconnu');assert.deepEqual(d.calls,['/catalogue.json']);
d=await scenario('?document='+digest+'&page=2000');assert(d.calls.includes('/preview/'+digest+'/2000'));
for(const page of ['0','2001','3.0','-1','abc']) {d=await scenario('?document='+digest+'&page='+page);assert.deepEqual(d.calls,['/catalogue.json']);assert.match(d.elements.get('selected-title').textContent,/Page invalide/);}
d=await scenario('?document='+digest+'&page=3','html');assert.deepEqual(d.calls,['/catalogue.json']);assert.match(d.elements.get('selected-title').textContent,/Page invalide/);
d=await scenario('');d.elements.get('country').value='zz';d.elements.get('family').value='APDC';d.elements.get('section').value='AD';d.elements.get('airport').value='ZZAA';d.elements.get('search').value='parking west';vm.runInContext('render()',d.context);assert.equal(d.elements.get('list').children.length,1);d.elements.get('family').value='STAR';vm.runInContext('render()',d.context);assert.equal(d.elements.get('list').children.length,0);
console.log('Atlas identity/page bounds/unknown document and country-type-AD filters passed; no browser');
