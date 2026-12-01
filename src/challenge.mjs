// Daily challenges are deterministic and local; no accounts or server leaderboard.
export function dailySeed(day){
 if(typeof day!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(day))throw Error('Invalid UTC date');
 const date=new Date(day+'T00:00:00Z');
 if(!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==day)throw Error('Invalid UTC date');
 let hash=2166136261;
 for(const c of 'evolution-arena-v1:'+day)hash=Math.imul(hash^c.charCodeAt(0),16777619)>>>0;
 return hash;
}
export function challengeResult(day,run,battle,enemy){
 if(run.seed!==dailySeed(day)||run.length!==3||!['won','lost'].includes(run.status))throw Error('Not a completed daily run');
 const won=run.status==='won';
 if(won!==(battle.winner==='blue')||(won&&run.stage!==2))throw Error('Inconsistent daily result');
 const wins=won?3:run.stage;
 const max=(won?run.team:enemy).reduce((sum,u)=>sum+u.hp,0);
 const remaining=battle.units.filter(u=>u.side===(won?0:1)).reduce((sum,u)=>sum+u.hp,0);
 const percent=Math.floor(100*(won?remaining:max-remaining)/max);
 if(!Number.isInteger(wins)||wins<0||wins>3||!Number.isInteger(percent)||percent<0||percent>100)throw Error('Invalid daily score');
 return {version:1,day,wins,percent,score:wins*1000+percent};
}
export function bestResult(previous,next){
 const valid=r=>r&&r.version===1&&r.day===next.day&&Number.isInteger(r.wins)&&r.wins>=0&&r.wins<=3&&Number.isInteger(r.percent)&&r.percent>=0&&r.percent<=100&&r.score===r.wins*1000+r.percent;
 if(!valid(next))throw Error('Invalid daily record');
 return valid(previous)&&previous.score>=next.score?previous:next;
}

export function careerResult(previous,run){
 if(![3,6].includes(run.length)||!['won','lost'].includes(run.status)||!Number.isInteger(run.stage)||run.stage<0||run.stage>=run.length)throw Error('Not a completed trial');
 const valid=previous&&previous.version===1&&['completed','wins','best'].every(k=>Number.isSafeInteger(previous[k])&&previous[k]>=0)&&previous.wins<=previous.completed&&previous.best<=6;
 const old=valid?previous:{version:1,completed:0,wins:0,best:0};
 const wins=run.status==='won'?run.length:run.stage;
 return {version:1,completed:old.completed+1,wins:old.wins+(run.status==='won'?1:0),best:Math.max(old.best,wins)};
}
