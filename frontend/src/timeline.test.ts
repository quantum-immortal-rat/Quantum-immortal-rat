import {describe,it,expect} from 'vitest';
import {sessionSeconds,playbackPhase,savedEpoch,parseClock} from './timeline';
describe('persistent observatory clock',()=>{
 it('keeps the session and video phase through refresh and across visitors',()=>{
  const epoch=1000,duration=959.5;
  expect(sessionSeconds(epoch,2200)).toBe(1200);
  expect(playbackPhase(epoch,2200,duration)).toBe(240.5);
  expect(playbackPhase(epoch,2205,duration)).toBe(245.5);
  expect(sessionSeconds(epoch,999)).toBe(0);
 });
 it('persists the fallback epoch and handles storage restrictions',()=>{
  const values=new Map<string,string>();const store={getItem:(k:string)=>values.get(k)||null,setItem:(k:string,v:string)=>{values.set(k,v);}};
  expect(savedEpoch(store,1000)).toBe(1000);expect(savedEpoch(store,1300)).toBe(1000);
  expect(savedEpoch({getItem:()=>{throw new Error('blocked');},setItem:()=>{}},1400)).toBe(1400);
 });
 it('rejects invalid server anchors',()=>{expect(()=>parseClock({epoch:0,server_time:1,duration:10})).toThrow();});
});
