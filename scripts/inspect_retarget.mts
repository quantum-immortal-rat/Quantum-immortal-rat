/** Offline geometry diagnostic, using the same retargeter and actual GLB. */
import {readFileSync,writeFileSync} from 'node:fs';
import {Group,Vector3,SkinnedMesh} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {createRig3D,retarget3D} from '../frontend/src/retarget3d.ts';

const root=new URL('../',import.meta.url);
const source=readFileSync(new URL('frontend/public/models/rat.glb',root));
const size=source.readUInt32LE(12),json=JSON.parse(source.subarray(20,20+size).toString());
json.buffers[0].uri='data:application/octet-stream;base64,'+source.subarray(28+size).toString('base64');
json.images=[];json.textures=[];json.materials=json.materials.map((m:{name:string})=>({name:m.name}));json.extensionsUsed=[];json.extensionsRequired=[];
globalThis.ProgressEvent=class extends Event{constructor(type:string){super(type);}} as typeof ProgressEvent;
const result=await new GLTFLoader().parseAsync(JSON.stringify(json),'');
const rig=createRig3D(result.scene),group=new Group();group.add(result.scene);
const fixture=JSON.parse(readFileSync(new URL('tests/fixtures/rat7m-3d-poses.json',root),'utf8'));
const output=[];
for(const frame of fixture.frames){
 retarget3D(rig,group,frame,fixture.torso_length_m);group.updateMatrixWorld(true);
 const meshes:{vertices:number[][];indices:number[];name:string}[]=[];
 result.scene.traverse(o=>{if((o as SkinnedMesh).isSkinnedMesh){const m=o as SkinnedMesh;m.skeleton.update();const vertices=[];for(let i=0;i<m.geometry.attributes.position.count;i++)vertices.push(m.localToWorld(m.getVertexPosition(i,new Vector3())).toArray());meshes.push({name:m.name,vertices,indices:Array.from(m.geometry.index!.array)});}});
 output.push({label:frame.label,time:frame.time,world:frame.world,meshes});
}
writeFileSync(new URL('.data/retarget-diagnostic.json',root),JSON.stringify(output));
process.stdout.write('Wrote actual skinned mesh diagnostics for '+output.length+' measured poses.\n');
