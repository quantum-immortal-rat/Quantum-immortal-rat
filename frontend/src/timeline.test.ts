import {describe,it,expect} from 'vitest';
import {sessionSeconds,playbackPhase,playbackLocation,savedEpoch,parseClock} from './timeline';
import observation from '../../models/rat7m-video-provenance.json';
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
 it('advances through every real decimal MP4 boundary without bouncing to the preceding clip',()=>{
  const parts=observation.media,duration=parts.at(-1)!.start_seconds+parts.at(-1)!.duration_seconds;
  for(const cycle of [0,1,3,50])for(let i=0;i<parts.length;i++){
   const target=playbackLocation(parts,cycle*duration+parts[i].start_seconds);
   expect(target.index).toBe(i);expect(target.time).toBeCloseTo(0,7);
   if(i){expect(playbackLocation(parts,parts[i].start_seconds-.001).index).toBe(i-1);expect(playbackLocation(parts,parts[i].start_seconds+.001).index).toBe(i);}
  }
  expect(playbackLocation(parts,duration)).toEqual({index:0,time:0});
 });
 it('rejects nonfinite playback time',()=>{expect(()=>playbackLocation(observation.media,NaN)).toThrow('Invalid observation time');});
});
