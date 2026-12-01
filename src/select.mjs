import {pathToFileURL} from 'node:url';
import {makeReplay} from './export.mjs';
export function candidate(seed){
 const battle=makeReplay(seed),hp=battle.teams.map(t=>t.reduce((a,u)=>a+u.hp,0)),initial=[...hp];
 if(battle.winner==='draw')return {seed,winner:'draw',remaining:0,deficit:0,score:0,events:battle.events.length};
 let deficit=0;const winner=battle.winner==='blue'?0:1;
 for(const e of battle.events){hp[Number(e.to[0])]-=e.damage;deficit=Math.max(deficit,hp[1-winner]/initial[1-winner]-hp[winner]/initial[winner]);}
 const remaining=hp[winner]/initial[winner];
 return {seed,winner:battle.winner,remaining,deficit,score:2*deficit+1-remaining,events:battle.events.length};
}
export function select(count=5,start=0,pool=1000){
 if(!Number.isInteger(count)||count<1||count>20)throw Error('Invalid count');
 if(!Number.isInteger(start)||start<0||!Number.isInteger(pool)||pool<count||pool>100000||start+pool>4294967296)throw Error('Invalid seed range');
 const ranked=Array.from({length:pool},(_,i)=>candidate(start+i)).filter(x=>x.winner!=='draw').sort((a,b)=>b.score-a.score||a.seed-b.seed);
 if(ranked.length<count)throw Error('Not enough decisive battles');
 return ranked.slice(0,count);
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 console.log(JSON.stringify(select(Number(process.argv[2]??5),Number(process.argv[3]??0),Number(process.argv[4]??1000)),null,2));
}
