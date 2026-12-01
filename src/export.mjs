import {simulate} from './engine.mjs';
import {roster} from './tournament.mjs';
const seed=Number(process.argv[2]??42);
if(!Number.isInteger(seed)||seed<0||seed>4294967295)throw Error('Invalid seed');
let s=seed>>>0;
const teams=Array.from({length:2},()=>Array.from({length:3},()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return roster[(s>>>16)%3]}));
console.log(JSON.stringify({seed,teams,...simulate(seed,...teams)}));
