import {describe,it,expect} from 'vitest';
import {sessionSeconds,playbackPhase,playbackLocation,savedEpoch,parseClock} from './timeline';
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
 it('selects the correct media at boundaries, after refresh, and on the program loop',()=>{
  const parts=[{file:'a.mp4',start_seconds:0,duration_seconds:600},{file:'b.mp4',start_seconds:600,duration_seconds:200}];
  expect(playbackLocation(parts,599)).toEqual({index:0,time:599});
  expect(playbackLocation(parts,600)).toEqual({index:1,time:0});
  expect(playbackLocation(parts,650)).toEqual({index:1,time:50});
  expect(playbackLocation(parts,800)).toEqual({index:0,time:0});
  expect(playbackLocation(parts,1450)).toEqual({index:1,time:50});
 });
});
