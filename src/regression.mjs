import assert from 'node:assert/strict';
import {simulate} from './engine.mjs';
const names=['Guardian','Striker','Brawler'];
for(let a=0;a<3;a++)for(let b=0;b<3;b++){
 const result=simulate(42,[{name:names[a],hp:100,attack:5}],[{name:names[b],hp:100,attack:5}],1);
 assert.equal(result.events.find(e=>e.from==='0:0').damage,5+((a+1)%3===b?3:0));
}
const team=names.map(name=>({name,hp:30,attack:5}));
for(let seed=0;seed<1000;seed++){
 const result=simulate(seed,team,team);
 assert.deepEqual(result,simulate(seed,team,team));
 const hp=new Map([0,1].flatMap(s=>team.map((u,i)=>[s+':'+i,u.hp])));
 for(const e of result.events){assert.ok(hp.get(e.from)>0);assert.ok(hp.get(e.to)>=e.damage);assert.notEqual(e.from[0],e.to[0]);hp.set(e.to,hp.get(e.to)-e.damage);}
 for(const u of result.units)assert.equal(hp.get(u.id),u.hp);
}
console.log('PASS: 9 counter matchups and 1000 deterministic replay reconstructions');
