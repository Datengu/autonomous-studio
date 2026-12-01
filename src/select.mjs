import {simulate} from './engine.mjs';
import {roster} from './tournament.mjs';
export function candidate(seed){
 let s=seed>>>0;
 const teams=Array.from({length:2},()=>Array.from({length:3},()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return roster[(s>>>16)%3]}));
 const battle=simulate(seed,...teams),hp=teams.map(t=>t.reduce((a,u)=>a+u.hp,0)),initial=[...hp];
 let deficit=0;const winner=battle.winner==='blue'?0:1;
 for(const e of battle.events){hp[Number(e.to[0])]-=e.damage;deficit=Math.max(deficit,hp[1-winner]/initial[1-winner]-hp[winner]/initial[winner]);}
 const remaining=hp[winner]/initial[winner];
 return {seed,winner:battle.winner,remaining,deficit,score:2*deficit+1-remaining,events:battle.events.length};
}
const ranked=Array.from({length:1000},(_,i)=>candidate(i)).filter(x=>x.winner!=='draw').sort((a,b)=>b.score-a.score||a.seed-b.seed);
const count=Number(process.argv[2]??5);
if(!Number.isInteger(count)||count<1||count>20)throw Error('Invalid count');
console.log(JSON.stringify(ranked.slice(0,count),null,2));
