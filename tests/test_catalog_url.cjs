const {test} = require('node:test');
const assert = require('node:assert/strict');
const {resolve, matches} = require('../docs/assets/js/catalog.js');
const data = require('../docs/assets/data/catalog.json');
const cards = data.risorse.map(r => ({...r, annualita:r.annualita.map(String)}));
const options = {ambito:['tutti',...data.ambiti.map(a=>a.id)],tipo:['tutti',...data.tipologie.map(t=>t.id)],anno:['tutti','1','2','3','4','5','non-specificato']};
const state = suffix => resolve(new URL('https://micsalv.github.io/laboratori/'+suffix), options, cards);
const cases = [
 ['default','', 'ambito','tutti',10], ['C','?ambito=c','ambito','c',3], ['tipo','?tipo=escape-room','tipo','escape-room',8], ['anno 3','?anno=3','anno','3',3], ['anno 5','?anno=5','anno','5',0], ['ignote','?anno=non-specificato','anno','non-specificato',4], ['anno tutti','?anno=tutti','anno','tutti',10], ['duplicato','?ambito=c&ambito=cpp','ambito','c',3], ['primo invalido','?ambito=inesistente&ambito=c','ambito','tutti',10], ['conflitto','?ambito=c&tipo=flashcard','ambito','tutti',10], ['ignoto','?ambito=c&extra=123','ambito','c',3], ['hash prevalente','?ambito=c#swappybase','ambito','tutti',10], ['hash coerente','?ambito=c#la-notte-del-lupo-rand','ambito','c',3], ['hash ignoto','?ambito=c#ignoto','ambito','c',3]
];
for(const [name,input,mode,value,total] of cases) test(name,()=>{const s=state(input);assert.equal(s.mode,mode);assert.equal(s.value,value);assert.equal(cards.filter(c=>matches(c,s.mode,s.value)).length,total); const n=resolve(new URL('https://micsalv.github.io'+s.url),options,cards);assert.equal(n.url,s.url);assert.equal(n.mode,s.mode);assert.equal(n.value,s.value);});
test('canonicalizzazione e hash',()=>{assert.equal(state('?ambito=c&extra=123').url,'/laboratori/?ambito=c');assert.equal(state('?ambito=c#swappybase').target,'swappybase');assert.ok(state('?ambito=c#swappybase').message);assert.ok(state('#ignoto').message);assert.equal(state('?ambito=c#ambito-c').anchor,'ambito-c');});

test('Ebenezer Byte nei filtri',()=>{const card=cards.find(c=>c.id==='il-natale-di-ebenezer-byte');assert.ok(card);for(const [mode,value] of [['ambito','c'],['tipo','escape-room'],['anno','2'],['anno','3']]) assert.ok(matches(card,mode,value));assert.equal(state('#il-natale-di-ebenezer-byte').target,card.id);});
