import assert from 'node:assert/strict';
import {createRun,fight,upgrade} from './tournament.mjs';
let wins=0,losses=0,battles=0;
for(let seed=0;seed<1000;seed++){
 let run=createRun(seed,[0,1,2]);
 while(run.status==='ready'){
  const result=fight(run);assert.deepEqual(result,fight(run));battles++;
  run=result.run;
  if(run.status==='reward'){
   const slot=run.survivors[0];const next=upgrade(run,slot,'attack');
   assert.equal(next.team[slot].attack,run.team[slot].attack+3);assert.equal(next.stage,run.stage+1);run=next;
  }
 }
 assert.throws(()=>fight(run));assert.throws(()=>upgrade(run,0,'hp'));
 if(run.status==='won')wins++;else{assert.equal(run.status,'lost');losses++;}
}
assert.equal(wins+losses,1000);assert.ok(wins>0&&losses>0);
console.log(JSON.stringify({runs:1000,wins,losses,battles}));
