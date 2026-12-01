import assert from 'node:assert/strict';
import {simulate} from './engine.mjs';
const team=[{hp:30,attack:5},{hp:20,attack:8}];
const original=JSON.stringify(team);
for(let seed=0;seed<1000;seed++){
 const a=simulate(seed,team,team);assert.deepEqual(a,simulate(seed,team,team));assert.ok(a.units.every(u=>u.hp>=0));assert.ok(a.rounds<=200);assert.notEqual(a.winner,'draw');
}
assert.equal(JSON.stringify(team),original);
assert.equal(simulate(1,team,[]).winner,'blue');
assert.equal(simulate(1,[],team).winner,'red');
assert.equal(simulate(1,[],[]).winner,'draw');
assert.equal(simulate(1,team,team,1).winner,'draw');
assert.throws(()=>simulate(1,[{hp:0,attack:1}],team));
console.log('PASS: 1000 seeds, deterministic replay, health bounds, termination, input preservation, outcomes, invalid input');
