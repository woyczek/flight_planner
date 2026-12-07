'use strict';
import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert';
const elements=new Map(),calls=[];
function element(){return {children:[],dataset:{},value:'',checked:false,hidden:false,textContent:'',append(...v){this.children.push(...v);},replaceChildren(...v){this.children=v;},addEventListener(){},querySelector(){return null;},removeAttribute(){},add(v){this.children.push(v);},scrollIntoView(){}};}
const document={getElementById(id){if(!elements.has(id))elements.set(id,element());return elements.get(id);},createElement(){return element();},querySelectorAll(){return[];},documentElement:{},title:''};
const context=vm.createContext({document,console,URLSearchParams,location:{search:''},fetch(url){calls.push(url);return new Promise(()=>{});},Option:function(t,v){this.text=t;this.value=v;}});
vm.runInContext(fs.readFileSync('tools/source-atlas/atlas.js','utf8'),context);
const row={id:'chart-invented',name:'Invented visual approach',country:'si',countryNames:['Invented','Invented','Invented','Invented'],section:'VAC',kinds:['VAC'],airport:'ZZAA',format:'link',url:'https://publisher.invalid/a.pdf',publisherUrl:'https://publisher.invalid/a.pdf',sourcePageUrl:'https://publisher.invalid/a.html',pagesRead:[],data:[],sha256:null,bytes:null};
context.row=row;elements.get('country').value='all';elements.get('family').value='all';elements.get('section').value='all';elements.get('airport').value='';
vm.runInContext('catalogue={retainedCount:0,originals:[row],charts:[row],countries:[],data:[]};byId.set(row.id,row);choose(row.id);',context);
assert.equal(elements.get('original').src,'about:blank');assert.equal(elements.get('original').hidden,true);assert.equal(elements.get('page-controls').hidden,true);assert.deepEqual(calls,['/catalogue.json']);assert(elements.get('links').children.some(v=>v.href===row.url));assert(elements.get('links').children.some(v=>v.href===row.sourcePageUrl));
assert(vm.runInContext('Object.values(words).every(v=>v.length===4)',context));
console.log('7 chart-link UI assertions passed; no browser/publisher request');
