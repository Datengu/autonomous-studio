import {simulate} from './engine.mjs';
const types=[{name:'G',hp:48,attack:4},{name:'S',hp:24,attack:9},{name:'B',hp:34,attack:6}];
const teams=[];
for(let a=0;a<3;a++)for(let b=a;b<3;b++)for(let c=b;c<3;c++)teams.push([types[a],types[b],types[c]]);
const stats=teams.map(t=>({team:t.map(u=>u.name).join(''),wins:0,draws:0,games:0}));
for(let i=0;i<teams.length;i++)for(let j=0;j<teams.length;j++)for(let seed=0;seed<200;seed++){
 const {winner}=simulate(seed,teams[i],teams[j]);
 stats[i].games++;stats[j].games++;
 if(winner==='blue')stats[i].wins++;else if(winner==='red')stats[j].wins++;else{stats[i].draws++;stats[j].draws++;}
}
console.table(stats.map(s=>({...s,winRate:100*s.wins/s.games})).sort((a,b)=>b.winRate-a.winRate));
