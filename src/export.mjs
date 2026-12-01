import {simulate} from './engine.mjs';
const roster=[{name:'Guardian',hp:48,attack:4},{name:'Striker',hp:24,attack:9},{name:'Brawler',hp:34,attack:6}];
const teams=[roster,[roster[2],roster[2],roster[0]]];
console.log(JSON.stringify({teams,...simulate(42,...teams)}));
