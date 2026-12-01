export function simulate(seed, blue, red, limit=200) {
 if (!Number.isInteger(seed)||!Number.isInteger(limit)||limit<1||limit>10000) throw Error('Invalid seed or limit');
 let s=seed>>>0; const random=()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296};
 const units=[blue,red].flatMap((team,side)=>team.map((u,i)=>{
 if(!Number.isFinite(u.hp)||u.hp<=0||!Number.isFinite(u.attack)||u.attack<=0)throw Error('Invalid unit');
 return {id:side+':'+i,side,hp:u.hp,attack:u.attack,name:u.name};
 }));
 const events=[];let rounds=0;
 for(;rounds<limit&&[0,1].every(side=>units.some(u=>u.side===side&&u.hp>0));rounds++){
 const order=units.filter(u=>u.hp>0).map(u=>({u,k:random()})).sort((a,b)=>a.k-b.k);
 for(const {u} of order){if(u.hp<=0)continue;const targets=units.filter(v=>v.side!==u.side&&v.hp>0);if(!targets.length)break;
 const v=targets[Math.floor(random()*targets.length)];const role={Guardian:0,G:0,Striker:1,S:1,Brawler:2,B:2};const a=role[u.name],b=role[v.name];const bonus=a!==undefined&&b!==undefined&&(a+1)%3===b?3:0;const damage=Math.min(v.hp,u.attack+bonus);v.hp-=damage;events.push({round:rounds,from:u.id,to:v.id,damage});}
 }
 const alive=[0,1].map(side=>units.filter(u=>u.side===side&&u.hp>0).length);
 return {winner:alive[0]&&!alive[1]?'blue':alive[1]&&!alive[0]?'red':'draw',rounds,units,events};
}
