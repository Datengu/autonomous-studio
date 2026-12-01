import assert from 'node:assert/strict';
import {makeReplay} from './export.mjs';
import {candidate,select} from './select.mjs';
const first=select(5),second=select(5,1000);
assert.deepEqual(first.map(x=>x.seed),[83,535,846,744,758]);
assert.deepEqual(first,select(5));
assert.ok(second.every(x=>x.seed>=1000&&x.seed<2000));
for(const list of [first,second]){
 assert.equal(new Set(list.map(x=>x.seed)).size,list.length);
 for(let i=1;i<list.length;i++)assert.ok(list[i-1].score>=list[i].score);
 for(const c of list){
  const replay=makeReplay(c.seed);
  assert.equal(replay.winner,c.winner);assert.equal(replay.events.length,c.events);
  assert.ok(c.remaining>0&&c.remaining<=1);assert.ok(c.deficit>=0&&c.deficit<=1);
  assert.deepEqual(candidate(c.seed),c);
 }
}
for(const args of [[0],[21],[1,-1],[2,0,1],[1,4294967295,2],[1,0,100001]])assert.throws(()=>select(...args));
for(const seed of [-1,4294967296,0.1,NaN])assert.throws(()=>makeReplay(seed));
assert.equal(makeReplay(4294967295).seed,4294967295);
console.log('PASS: deterministic ranking, disjoint ranges, replay consistency, invalid inputs');
console.log(JSON.stringify({first:first.map(c=>c.seed),second:second.map(c=>c.seed)}));
