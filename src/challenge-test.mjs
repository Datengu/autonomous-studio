import assert from 'node:assert/strict';
import {dailySeed,challengeResult,bestResult} from './challenge.mjs';
import {createRun,fight,upgrade} from './tournament.mjs';
assert.equal(dailySeed('2026-12-01'),dailySeed('2026-12-01'));
assert.notEqual(dailySeed('2026-12-01'),dailySeed('2026-12-02'));
assert.ok(dailySeed('2024-02-29')>=0);
for(const day of ['2026-02-29','2026-13-01','2026-11-31','2026-1-1','tomorrow',null])assert.throws(()=>dailySeed(day));
let won=0,lost=0;
for(let i=0;i<100;i++){
 const day=new Date(Date.UTC(2026,0,1+i)).toISOString().slice(0,10);
 let run=createRun(dailySeed(day),[0,1,2]);let result;
 while(run.status==='ready'){
  result=fight(run);run=result.run;
  if(run.status==='reward')run=upgrade(run,run.survivors[0],'attack');
 }
 const record=challengeResult(day,run,result.battle,result.enemy);
 assert.equal(record.wins,run.status==='won'?3:run.stage);
 assert.equal(record.score,record.wins*1000+record.percent);
 assert.ok(record.percent>=0&&record.percent<=100);
 assert.deepEqual(bestResult(null,record),record);
 assert.deepEqual(bestResult({...record,score:Infinity},record),record);
 assert.throws(()=>challengeResult('2027-01-01',run,result.battle,result.enemy));
 if(run.status==='won')won++;else lost++;
}
const a={version:1,day:'2026-12-01',wins:1,percent:100,score:1100};
const b={...a,wins:2,percent:0,score:2000};
assert.equal(bestResult(a,b),b);assert.equal(bestResult(b,a),b);
assert.throws(()=>bestResult(null,{...a,score:9999}));
assert.ok(won>0&&lost>0);
console.log(JSON.stringify({dailyRuns:100,won,lost}));
console.log('PASS: UTC seed validation, daily scoring, local best record ordering');
