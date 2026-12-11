import {Suspense,useEffect,useMemo,useRef} from 'react';
import {Canvas,useFrame,useThree} from '@react-three/fiber';
import {OrbitControls,Grid,Html,useGLTF} from '@react-three/drei';
import {Bone,BufferAttribute,BufferGeometry,Group,Mesh,MeshStandardMaterial,PerspectiveCamera,Quaternion,Vector3} from 'three';
import {clone} from 'three/addons/utils/SkeletonUtils.js';
import {Frame,bodyTransform,visible} from './pose';
import {createRig3D,retarget3D,MARKER_LINKS} from './retarget3d';
import {matchVideoCamera,CameraCalibration} from './camera3d';

const pawMap=[['front_left_paw','Front_Upper_L','Front_Lower_L','Front_Pastern_L','Front_Paw_L'],['front_right_paw','Front_Upper_R','Front_Lower_R','Front_Pastern_R','Front_Paw_R'],['hind_left_paw','Hind_Upper_L','Hind_Lower_L','Hind_Pastern_L','Hind_Paw_L'],['hind_right_paw','Hind_Upper_R','Hind_Lower_R','Hind_Pastern_R','Hind_Paw_R']];
function ccd(chain:Bone[],end:Bone,target:Vector3){
 const joint=new Vector3(),tip=new Vector3(),a=new Vector3(),b=new Vector3(),parentQ=new Quaternion();
 for(let k=0;k<4;k++)for(let i=chain.length-1;i>=0;i--){
  const bone=chain[i];bone.updateWorldMatrix(true,true);bone.getWorldPosition(joint);end.getWorldPosition(tip);
  a.copy(tip).sub(joint).normalize();b.copy(target).sub(joint).normalize();
  if(a.lengthSq()<.5||b.lengthSq()<.5)continue;
  const rotation=new Quaternion().setFromUnitVectors(a,b);const angle=rotation.angleTo(new Quaternion());
  if(angle>.8)rotation.slerp(new Quaternion(),1-.8/angle);
  bone.parent!.getWorldQuaternion(parentQ);const local=parentQ.clone().invert().multiply(rotation).multiply(parentQ);
  bone.quaternion.premultiply(local);bone.updateWorldMatrix(true,true);
 }
}
function Rat({wireframe,frame,position,modelUrl,motion3d,torsoLength}:{wireframe:boolean;frame:Frame|null;position?:{x:number;z:number;heading:number};modelUrl:string;motion3d?:boolean;torsoLength?:number}){
 const gltf=useGLTF(modelUrl);const scene=useMemo(()=>{const copy=clone(gltf.scene);copy.traverse(o=>{const mesh=o as Mesh;if(mesh.isMesh){const copyMaterial=(m:any)=>{const material=m.clone() as MeshStandardMaterial;material.userData.baseColor=material.color.getHex();material.userData.baseEmissive=material.emissive?.getHex()||0;return material;};mesh.material=Array.isArray(mesh.material)?mesh.material.map(copyMaterial):copyMaterial(mesh.material);mesh.castShadow=true;mesh.receiveShadow=true;}});return copy;},[gltf.scene]);const group=useRef<Group>(null);
 const bones=useMemo(()=>{const map:Record<string,Bone>={};scene.traverse(o=>{if((o as Bone).isBone)map[o.name]=o as Bone;});return map;},[scene]);
 const rig3d=useMemo(()=>createRig3D(scene),[scene]);
 const was3d=useRef(false);
 const rest=useMemo(()=>Object.fromEntries(Object.entries(bones).map(([name,b])=>[name,b.quaternion.clone()])),[bones]);
 const lastTime=useRef<number|null>(null);const lastTransform=useRef({x:0,z:0,heading:0});
 useEffect(()=>{scene.traverse(o=>{const m=o as Mesh;if(m.isMesh)for(const material of (Array.isArray(m.material)?m.material:[m.material]) as MeshStandardMaterial[]){material.wireframe=wireframe;material.color.setHex(wireframe?0x76af83:material.userData.baseColor);material.emissive?.setHex(wireframe?0x112a17:material.userData.baseEmissive);}});},[scene,wireframe]);
 useFrame(()=>{
  if(!group.current)return;
  if(motion3d){
   was3d.current=true;
   if(frame?.world)retarget3D(rig3d,group.current,frame,torsoLength||.09);
   group.current.visible=rig3d.lastTime!==null;
   return;
  }
  group.current.visible=true;
  if(was3d.current){
   for(const [name,bone] of Object.entries(bones)){bone.position.copy(rig3d.rest[name].position);bone.quaternion.copy(rig3d.rest[name].quaternion);}
   group.current.scale.setScalar(1);group.current.quaternion.identity();was3d.current=false;rig3d.lastTime=null;
  }
  if(frame&&lastTime.current!==null&&(frame.time<lastTime.current||frame.time-lastTime.current>1))for(const [name,bone] of Object.entries(bones))bone.quaternion.copy(rest[name]);
  if(frame)lastTime.current=frame.time;
  const observed=position||bodyTransform(frame);if(observed)lastTransform.current=observed;
  const transform=lastTransform.current;
  group.current.position.set(transform?.x||0,0,transform?.z||0);group.current.rotation.y=transform?.heading||0;
  group.current.updateWorldMatrix(true,true);
  if(!frame)return;
  // Single-camera lifting assumption: paws are projected to the ground plane;
  // depth and joint angles are estimated by constrained IK, never measured 3D.
  for(const [landmark,...names] of pawMap){const p=visible(frame,landmark);if(!p)continue;
   const chain=names.slice(0,-1).map(n=>bones[n]);const end=bones[names[names.length-1]];
   if(chain.every(Boolean)&&end)ccd(chain,end,new Vector3((p.x-.5)*1.2,.004,(p.y-.5)*1.2));
  }
  const nose=visible(frame,'nose')||visible(frame,'head'),body=bodyTransform(frame);if(nose&&body&&bones.Head){
   const head=bones.Head;const localTarget=group.current.worldToLocal(new Vector3((nose.x-.5)*1.2,.06,(nose.y-.5)*1.2));
   head.getWorldPosition(new Vector3());head.rotation.y=Math.max(-.65,Math.min(.65,Math.atan2(localTarget.x,Math.max(.02,localTarget.z))));
  }
  for(let i=1;i<=6;i++){const a=visible(frame,i===1?'tail_base':`tail_${i-1}`),b=visible(frame,`tail_${i}`),bone=bones[`Tail${i}`];
   if(a&&b&&bone){const angle=Math.atan2(b.x-a.x,b.y-a.y)-(transform?.heading||0)-Math.PI;bone.rotation.y=Math.max(-.9,Math.min(.9,angle));}
  }
 });
 return <group ref={group}><primitive object={scene}/></group>;
}
function MeasuredMarkers({frame}:{frame:Frame|null}){
 const geometry=useMemo(()=>{const g=new BufferGeometry();g.setAttribute('position',new BufferAttribute(new Float32Array(MARKER_LINKS.length*6),3));return g;},[]);
 useEffect(()=>()=>geometry.dispose(),[geometry]);
 useFrame(()=>{const positions=geometry.attributes.position;let n=0;
  for(const [a,b] of MARKER_LINKS){const x=frame?.world?.[a],y=frame?.world?.[b];if(!x||!y)continue;positions.setXYZ(n++,x.x,x.y,x.z);positions.setXYZ(n++,y.x,y.y,y.z);}
  positions.needsUpdate=true;geometry.setDrawRange(0,n);geometry.computeBoundingSphere();
 });
 return <group><lineSegments geometry={geometry} frustumCulled={false}><lineBasicMaterial color="#b2ffd1" depthTest={false} transparent opacity={.8}/></lineSegments>{Object.entries(frame?.world||{}).map(([name,p])=>p&&<mesh key={name} position={[p.x,p.y,p.z]} renderOrder={10}><sphereGeometry args={[.002,8,6]}/><meshBasicMaterial color="#b2ffd1" depthTest={false}/></mesh>)}</group>;
}
function MatchedCamera({calibration}:{calibration:CameraCalibration}){
 const {camera,size}=useThree();
 useEffect(()=>{matchVideoCamera(camera as PerspectiveCamera,calibration,size.width,size.height);return()=>{(camera as PerspectiveCamera).updateProjectionMatrix();};},[camera,calibration,size.width,size.height]);
 return null;
}
function FollowCamera({frame,resetKey}:{frame:Frame|null;resetKey:number}){
 const controls=useRef<any>(null),last=useRef(new Vector3(0,.05,0));const {camera}=useThree();
 useEffect(()=>{const p=bodyTransform(frame);if(p)last.current.set(p.x,'y' in p&&typeof p.y==='number'?p.y:.05,p.z);camera.position.copy(last.current).add(new Vector3(.29,.18,.32));if(controls.current){controls.current.target.copy(last.current);controls.current.update();}},[resetKey,camera]);
 useFrame(()=>{if(!controls.current)return;const p=bodyTransform(frame);if(p)last.current.set(p.x,'y' in p&&typeof p.y==='number'?p.y:.05,p.z);const delta=last.current.clone().sub(controls.current.target);camera.position.add(delta);controls.current.target.copy(last.current);controls.current.update();});
 return <OrbitControls ref={controls} makeDefault target={[0,.05,0]} minDistance={.18} maxDistance={2.2} maxPolarAngle={Math.PI*.49}/>;
}
export default function RatScene(props:{wireframe:boolean;frame:Frame|null;position?:{x:number;z:number;heading:number};modelUrl:string;resetKey:number;motion3d?:boolean;torsoLength?:number;showMarkers?:boolean;calibration?:CameraCalibration}){
 return <Canvas shadows camera={{position:[.42,.27,.47],fov:38,near:.001,far:20}} dpr={[1,1.8]}><color attach="background" args={['#090e0b']}/><ambientLight intensity={.9}/><directionalLight position={[1,2,1]} intensity={2.5} castShadow shadow-mapSize={[1024,1024]}/><directionalLight position={[-1,.7,-.7]} color="#89b18c" intensity={1.2}/><Suspense fallback={<Html center><span className="scene-loading">Loading licensed rat rig?</span></Html>}><Rat {...props}/></Suspense>{props.showMarkers&&<MeasuredMarkers frame={props.frame}/>}<Grid position={[0,-.002,0]} args={[2,2]} cellSize={.05} cellThickness={.5} cellColor="#1f3528" sectionSize={.25} sectionColor="#395040" fadeDistance={2} infiniteGrid/>{props.calibration?<MatchedCamera calibration={props.calibration}/>:<FollowCamera frame={props.frame} resetKey={props.resetKey}/>}</Canvas>;
}
