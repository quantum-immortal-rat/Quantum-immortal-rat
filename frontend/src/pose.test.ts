import {describe,it,expect} from 'vitest';
import {samplePose,validatePose,bodyTransform,PoseSequence} from './pose';
const p:PoseSequence={schema:'immortal.pose/v1',coordinate_system:'normalized_image',depth_source:'estimated-ground-plane',provenance:{source:'test-fixture'},frames:[{time:0,landmarks:{nose:{x:.5,y:.4,confidence:.9},body_center:{x:.5,y:.5,confidence:.8},paw:null}},{time:.2,landmarks:{nose:{x:.7,y:.4,confidence:.7},body_center:{x:.7,y:.5,confidence:.9},paw:null}}]};
describe('video-timestamp motion sampling',()=>{
 it('interpolates short gaps and preserves missing points',()=>{const f=samplePose(p,.1)!;expect(f.landmarks.nose!.x).toBeCloseTo(.6);expect(f.landmarks.nose!.confidence).toBe(.7);expect(f.landmarks.paw).toBeNull();});
 it('does not extrapolate or invent motion over long gaps',()=>{expect(samplePose(p,.3)).toBeNull();expect(samplePose({...p,frames:[p.frames[0],{...p.frames[1],time:1}]},.5)).toBeNull();});
 it('validates timestamps and bounds',()=>{expect(()=>validatePose({...p,frames:[p.frames[1],p.frames[0]]})).toThrow();expect(validatePose(p)).toBe(p);});
 it('places the body using measured image-plane coordinates',()=>{expect(bodyTransform(p.frames[0])!.x).toBe(0);expect(bodyTransform(null)).toBeNull();});
 it('uses a published head marker to orient the body without inventing a nose',()=>{
  const f={time:1,landmarks:{spine_mid:{x:.5,y:.5,confidence:1},head:{x:.6,y:.5,confidence:1}}};
  expect(bodyTransform(f)?.heading).toBeCloseTo(Math.PI/2);
  expect(bodyTransform(f)?.hasHeading).toBe(true);
  expect(bodyTransform({time:2,landmarks:{spine_mid:null,head:f.landmarks.head}})).toBeNull();
 });
});
