import {simulate} from './engine.mjs';
export const roster=[{name:'Guardian',hp:48,attack:4},{name:'Striker',hp:24,attack:9},{name:'Brawler',hp:34,attack:6}];
export function createRun(seed,picks,length=3){
 if(!Number.isInteger(seed)||seed<0||seed>4294967295||!Array.isArray(picks)||picks.length!==3||picks.some(i=>!Number.isInteger(i)||i<0||i>2))throw Error('Invalid draft');
 if(![3,6].includes(length))throw Error('Invalid tournament length');
 return {seed,length,stage:0,status:'ready',team:picks.map(i=>({...roster[i]})),survivors:[]};
}
export function opponent(run){
 let s=(run.seed+Math.imul(run.stage+1,2654435761))>>>0;
 return Array.from({length:3},()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;const u=roster[(s>>>16)%3];return {...u,hp:u.hp+run.stage*2,attack:u.attack+Math.floor(run.stage/2)};});
}
export function fight(run){
 if(run.status!=='ready')throw Error('Not ready');
 const enemy=opponent(run),battle=simulate((run.seed+run.stage*7919)>>>0,run.team,enemy);
 const survivors=battle.units.filter(u=>u.side===0&&u.hp>0).map(u=>Number(u.id.split(':')[1]));
 return {enemy,battle,run:{...run,survivors,status:battle.winner!=='blue'?'lost':run.stage===run.length-1?'won':'reward'}};
}
export function upgrade(run,slot,kind){
 if(run.status!=='reward'||!run.survivors.includes(slot)||!['hp','attack'].includes(kind))throw Error('Invalid upgrade');
 return {...run,stage:run.stage+1,status:'ready',survivors:[],team:run.team.map((u,i)=>i===slot?{...u,rank:(u.rank??0)+1,[kind]:u[kind]+(kind==='hp'?10:3)}:{...u})};
}
