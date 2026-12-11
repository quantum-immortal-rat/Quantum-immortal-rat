import {describe,it,expect} from 'vitest';
import {decodeMotion,sampleMotion,validateMotionManifest,MotionManifest} from './motion3d';
const hash='a'.repeat(64);
const manifest:MotionManifest={schema:'immortal.motion3d/v1',encoding:'float32-le',coordinate_system:'world_metres_y_up',video_sha256:hash,markers:['hip_left','hip_right','spine_mid','head_front'],stride:13,fps:30,torso_length_m:.09,parts:[]};
async function fixture(){
 const values=new Float32Array([0,0,.05,0,.02,.05,0,.01,.1,.01,NaN,NaN,NaN,.033333,0,.07,.01,.02,.07,.01,.01,.12,.02,.01,.2,.03]);
 const bytes=values.buffer;
 const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
 const part={file:'motion-000.bin',start_seconds:100,duration_seconds:600,frames:2,bytes:bytes.byteLength,sha256:sha};
 return {bytes,part};
}
describe('verified source 3D timeline',()=>{
 it('preserves measured height and missing markers when interpolating against program time',async()=>{
  const {bytes,part}=await fixture();const buffer=await decodeMotion(manifest,part,bytes);
  const points=sampleMotion(buffer,100.016666)!;
  expect(points.spine_mid?.y).toBeCloseTo(.11);expect(points.head_front).toBeNull();
  expect(sampleMotion(buffer,99)).toBeNull();expect(sampleMotion(buffer,101)).toBeNull();
 });
 it('rejects corrupted measurements and a manifest for another video',async()=>{
  const {bytes,part}=await fixture();new Uint8Array(bytes)[5]^=1;
  await expect(decodeMotion(manifest,part,bytes)).rejects.toThrow('checksum');
  expect(()=>validateMotionManifest({...manifest,parts:[part]},'b'.repeat(64))).toThrow('provenance');
 });
});
