import {describe,it,expect,vi} from 'vitest';
import {readFileSync} from 'node:fs';
import {Buffer} from 'node:buffer';
import {Group,Vector3,SkinnedMesh} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {createRig3D,retarget3D,LIMBS} from './retarget3d';
import fixture from '../../tests/fixtures/rat7m-3d-poses.json';
import {Frame} from './pose';

async function rig(){
 // Parse the actual GLB geometry, skin and bones in Node. Only texture decoding
 // is omitted, since these checks exercise animation rather than material UI.
 const bytes=readFileSync(new URL('../public/models/rat.glb',import.meta.url));
 const length=bytes.readUInt32LE(12),json=JSON.parse(bytes.subarray(20,20+length).toString());
 const bin=bytes.subarray(28+length);
 json.buffers[0].uri='data:application/octet-stream;base64,'+Buffer.from(bin).toString('base64');
 json.images=[];json.textures=[];json.extensionsUsed=[];json.extensionsRequired=[];
 json.materials=json.materials.map((m:{name:string})=>({name:m.name}));
 vi.stubGlobal('ProgressEvent',class extends Event{constructor(type:string){super(type);}});
 const gltf=await new GLTFLoader().parseAsync(JSON.stringify(json),'');
 const rig=createRig3D(gltf.scene),group=new Group();group.add(gltf.scene);group.updateMatrixWorld(true);
 return {rig,group,scene:gltf.scene};
}
describe('measured 3D motion on the actual licensed rat skeleton',()=>{
 it('retains a reliable orientation when the hip axis reverses, including on the first frame',async()=>{
  for(const retarget of [retarget3D]){
   const {rig:r,group}=await rig();
   const normal=structuredClone(fixture.frames[0]) as Frame;
   retarget(r,group,normal,fixture.torso_length_m);
   const reliable=group.quaternion.clone();
   const inverted=structuredClone(normal);inverted.time+=.033;
   [inverted.world!.hip_left,inverted.world!.hip_right]=[inverted.world!.hip_right,inverted.world!.hip_left];
   retarget(r,group,inverted,fixture.torso_length_m);
   expect(group.quaternion.angleTo(reliable)).toBeLessThan(1e-7);
   expect(new Vector3(0,1,0).applyQuaternion(group.quaternion).y).toBeGreaterThanOrEqual(0);
   const fresh=await rig();retarget(fresh.rig,fresh.group,inverted,fixture.torso_length_m);
   expect(new Vector3(0,1,0).applyQuaternion(fresh.group.quaternion).y).toBeGreaterThanOrEqual(0);
  }
 });
 it('holds orientation for nearly collinear axes and recovers for measured rearing',async()=>{
  for(const retarget of [retarget3D]){
   const {rig:r,group}=await rig();
   const normal=structuredClone(fixture.frames[0]) as Frame;
   retarget(r,group,normal,fixture.torso_length_m);const reliable=group.quaternion.clone();
   const collapsed=structuredClone(normal);collapsed.time+=.033;
   const w=collapsed.world!,l=w.hip_left!,h=w.hip_right!;
   const center=new Vector3(l.x+h.x,l.y+h.y,l.z+h.z).multiplyScalar(.5);
   const side=new Vector3(l.x-h.x,l.y-h.y,l.z-h.z).normalize().multiplyScalar(.1);
   for(const key of ['shoulder_left','shoulder_right'])w[key]={x:center.x+side.x,y:center.y+side.y+.000001,z:center.z+side.z,confidence:1};
   retarget(r,group,collapsed,fixture.torso_length_m);
   expect(group.quaternion.angleTo(reliable)).toBeLessThan(1e-7);
   retarget(r,group,fixture.frames[1] as Frame,fixture.torso_length_m);
   expect(new Vector3(0,0,1).applyQuaternion(group.quaternion).y).toBeGreaterThan(.7);
  }
 });
 it('places both arms and both legs at their measured surface-marker targets',async()=>{
  const {rig:r,group,scene}=await rig();
  for(const f of fixture.frames){
   expect(retarget3D(r,group,f as Frame,fixture.torso_length_m)).toBe(true);
   for(const limb of LIMBS)for(let i=0;i<3;i++){
    const target=f.world[limb[i] as keyof typeof f.world];
    const at=r.bones[limb[i+3]].getWorldPosition(new Vector3());
    expect(at.distanceTo(new Vector3(target.x,target.y,target.z))).toBeLessThan(1e-6);
   }
   scene.traverse(o=>{if((o as SkinnedMesh).isSkinnedMesh){const mesh=o as SkinnedMesh;mesh.skeleton.update();for(let i=0;i<mesh.geometry.attributes.position.count;i+=31){const v=mesh.getVertexPosition(i,new Vector3());expect([v.x,v.y,v.z].every(Number.isFinite)).toBe(true);expect(v.length()).toBeLessThan(1);}}});
  }
 });
 it('raises and pitches the body for an actual upright source pose, instead of locking it to the floor',async()=>{
  const {rig:r,group}=await rig();
  retarget3D(r,group,fixture.frames[0] as Frame,fixture.torso_length_m);
  const low=r.bones.Chest.getWorldPosition(new Vector3()).y;
  retarget3D(r,group,fixture.frames[1] as Frame,fixture.torso_length_m);
  expect(r.bones.Chest.getWorldPosition(new Vector3()).y).toBeGreaterThan(low+.04);
  expect(new Vector3(0,0,1).applyQuaternion(group.quaternion).y).toBeGreaterThan(.7);
  expect(r.bones.Front_Paw_L.getWorldPosition(new Vector3()).y).toBeGreaterThan(.05);
 });
 it('retains the last fitted pose when 3D measurements are missing',async()=>{
  const {rig:r,group}=await rig();retarget3D(r,group,fixture.frames[1] as Frame,fixture.torso_length_m);
  const before=r.bones.Head.getWorldPosition(new Vector3());
  expect(retarget3D(r,group,{time:9000,landmarks:{},world:{}},fixture.torso_length_m)).toBe(false);
  expect(r.bones.Head.getWorldPosition(new Vector3()).distanceTo(before)).toBe(0);
 });
});
