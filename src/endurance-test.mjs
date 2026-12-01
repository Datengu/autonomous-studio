import assert from 'node:assert/strict';
import {createRun,fight,upgrade} from './tournament.mjs';
import {careerResult,challengeResult,dailySeed} from './challenge.mjs';
let won=0,lost=0,career=null;
for(let seed=20000;seed<21000;seed++){
 let run=createRun(seed,[0,1,2],6);
 while(run.status==='ready'){
  const result=fight(run);assert.deepEqual(result,fight(run));run=result.run;
  if(run.status==='reward'){
   assert.ok(run.stage<5);const slot=run.survivors[0];const next=upgrade(run,slot,'attack');
   assert.equal(next.team[slot].rank,(run.team[slot].rank??0)+1);assert.equal(next.team[slot].attack,run.team[slot].attack+3);run=next;
  }
 }
 if(run.status==='won'){assert.equal(run.stage,5);won++;}else lost++;
 career=careerResult(career,run);
}
assert.equal(won,45);assert.equal(lost,955);assert.deepEqual(career,{version:1,completed:1000,wins:45,best:6});
assert.throws(()=>createRun(1,[0,1,2],5));assert.throws(()=>careerResult(career,createRun(1,[0,1,2])));
assert.deepEqual(careerResult({version:1,completed:3,wins:9,best:6},{length:3,stage:0,status:'lost'}),{version:1,completed:1,wins:0,best:0});
const day='2026-12-01';const extended={...createRun(dailySeed(day),[0,1,2],6),status:'lost'};
assert.throws(()=>challengeResult(day,extended,{},[]));
console.log(JSON.stringify({enduranceRuns:1000,won,lost,career}));
console.log('PASS: six-battle progression, rank upgrades, career tracking and daily mode isolation');
