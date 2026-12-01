import {createRun,opponent,fight,upgrade,roster} from './tournament.mjs';
const index=u=>roster.findIndex(r=>r.name===u.name);
const policies={balanced:s=>[0,1,2],counter:s=>opponent(createRun(s,[0,1,2])).map(u=>(index(u)+2)%3),allGuardian:s=>[0,0,0],allStriker:s=>[1,1,1],allBrawler:s=>[2,2,2]};
const results={};
for(const [name,draft] of Object.entries(policies)){
 const stats={first:0,won:0,battles:0};
 for(let s=10000;s<12000;s++){
  let run=createRun(s,draft(s));
  while(run.status==='ready'){
   const result=fight(run);stats.battles++;if(run.stage===0&&result.battle.winner==='blue')stats.first++;
   run=result.run;
   if(run.status==='reward')run=upgrade(run,run.survivors[0],'attack');
  }
  if(run.status==='won')stats.won++;
 }
 results[name]=stats;
}
console.log(JSON.stringify({seedStart:10000,seedEnd:11999,runsPerPolicy:2000,upgrade:'first surviving slot, +3 attack',results},null,2));
