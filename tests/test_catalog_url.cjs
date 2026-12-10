const {test} = require('node:test');
const assert = require('node:assert/strict');
const {resolve, matches} = require('../docs/assets/js/catalog.js');
const data = require('../docs/assets/data/catalog.json');
const cards = data.risorse.map(r => ({...r, annualita:r.annualita.map(String)}));
const options = {ambito:['tutti',...data.ambiti.map(a=>a.id)],tipo:['tutti',...data.tipologie.map(t=>t.id)],anno:['tutti','1','2','3','4','5','non-specificato']};
const state = suffix => resolve(new URL('https://micsalv.github.io/laboratori/'+suffix), options, cards);
const cases = [
 ['default','', 'ambito','tutti',9], ['C','?ambito=c','ambito','c',2], ['tipo','?tipo=escape-room','tipo','escape-room',7], ['anno 3','?anno=3','anno','3',2], ['anno 5','?anno=5','anno','5',0], ['ignote','?anno=non-specificato','anno','non-specificato',4], ['anno tutti','?anno=tutti','anno','tutti',9], ['duplicato','?ambito=c&ambito=cpp','ambito','c',2], ['primo invalido','?ambito=inesistente&ambito=c','ambito','tutti',9], ['conflitto','?ambito=c&tipo=flashcard','ambito','tutti',9], ['ignoto','?ambito=c&extra=123','ambito','c',2], ['hash prevalente','?ambito=c#swappybase','ambito','tutti',9], ['hash coerente','?ambito=c#la-notte-del-lupo-rand','ambito','c',2], ['hash ignoto','?ambito=c#ignoto','ambito','c',2]
];
for(const [name,input,mode,value,total] of cases) test(name,()=>{const s=state(input);assert.equal(s.mode,mode);assert.equal(s.value,value);assert.equal(cards.filter(c=>matches(c,s.mode,s.value)).length,total); const n=resolve(new URL('https://micsalv.github.io'+s.url),options,cards);assert.equal(n.url,s.url);assert.equal(n.mode,s.mode);assert.equal(n.value,s.value);});
test('canonicalizzazione e hash',()=>{assert.equal(state('?ambito=c&extra=123').url,'/laboratori/?ambito=c');assert.equal(state('?ambito=c#swappybase').target,'swappybase');assert.ok(state('?ambito=c#swappybase').message);assert.ok(state('#ignoto').message);assert.equal(state('?ambito=c#ambito-c').anchor,'ambito-c');});
