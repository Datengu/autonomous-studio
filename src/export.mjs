import {pathToFileURL} from 'node:url';
import {simulate} from './engine.mjs';
import {roster} from './tournament.mjs';
export function makeReplay(seed){
 if(!Number.isInteger(seed)||seed<0||seed>4294967295)throw Error('Invalid seed');
 let s=seed>>>0;
 const teams=Array.from({length:2},()=>Array.from({length:3},()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return {...roster[(s>>>16)%3]};}));
 return {seed,teams,...simulate(seed,...teams)};
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)console.log(JSON.stringify(makeReplay(Number(process.argv[2]??42))));
