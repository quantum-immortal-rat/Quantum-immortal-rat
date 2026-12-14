import {Bone,Group,Matrix4,Object3D,Quaternion,Vector3} from 'three';
import type {Frame,WorldPoint} from './pose';

type Rest={position:Vector3;quaternion:Quaternion;world:Vector3};
export type Rig3D={bones:Record<string,Bone>;rest:Record<string,Rest>;hip:Vector3;shoulder:Vector3;torso:number;lastTime:number|null;orientation:Quaternion};
export const LIMBS=[
 ['shoulder_left','elbow_left','arm_left','Front_Upper_L','Front_Lower_L','Front_Pastern_L','Front_Paw_L'],
 ['shoulder_right','elbow_right','arm_right','Front_Upper_R','Front_Lower_R','Front_Pastern_R','Front_Paw_R'],
 ['hip_left','knee_left','shin_left','Hind_Upper_L','Hind_Lower_L','Hind_Pastern_L','Hind_Paw_L'],
 ['hip_right','knee_right','shin_right','Hind_Upper_R','Hind_Lower_R','Hind_Pastern_R','Hind_Paw_R'],
];
export const MARKER_LINKS=[['head_front','head_back'],['head_back','head_left'],['head_left','head_front'],['head_back','spine_front'],['spine_front','spine_mid'],['spine_mid','spine_rear'],['hip_left','hip_right'],['shoulder_left','shoulder_right'],...LIMBS.flatMap(l=>[[l[0],l[1]],[l[1],l[2]]])];
const vec=(p:WorldPoint|undefined|null)=>p&&p.confidence>=.5?new Vector3(p.x,p.y,p.z):null;
const mid=(a:Vector3|null,b:Vector3|null)=>a&&b?a.clone().add(b).multiplyScalar(.5):null;
/** Rendering constraint for uncertain marker fits, not a correction to measured data.
 * Keep the last reliable orientation for collapsed axes; disambiguate body roll.
 * Pitch is unconstrained so genuine rearing and nose-down movement remain visible.
 */
function orientation(side:Vector3,forward:Vector3,fallback:Quaternion){
 if(![...side.toArray(),...forward.toArray()].every(Number.isFinite)||side.lengthSq()<1e-10||forward.lengthSq()<1e-10)return fallback.clone();
 const x=side.clone().normalize(),z=forward.clone().normalize();
 z.addScaledVector(x,-z.dot(x));
 // Nearly parallel marker axes cannot define a reliable body plane.
 if(z.lengthSq()<.0025)return fallback.clone();
 z.normalize();
 const y=z.clone().cross(x).normalize();
 // Surface-marker laterality can imply a half-turn about the body axis.
 // Keep the measured forward/pitch and choose the floor-facing belly instead.
 // This is a presentation constraint: genuine rolling is not reconstructed.
 if(y.y<0){x.negate();y.negate();}
 z.copy(x).cross(y).normalize();
 return new Quaternion().setFromRotationMatrix(new Matrix4().makeBasis(x,y,z));
}
export function createRig3D(scene:Object3D):Rig3D{
 scene.updateWorldMatrix(true,true);
 const bones:Record<string,Bone>={},rest:Record<string,Rest>={};
 scene.traverse(o=>{if((o as Bone).isBone){const b=o as Bone;bones[b.name]=b;rest[b.name]={position:b.position.clone(),quaternion:b.quaternion.clone(),world:b.getWorldPosition(new Vector3())};}});
 const hip=rest.Hind_Upper_L.world.clone().add(rest.Hind_Upper_R.world).multiplyScalar(.5);
 const shoulder=rest.Front_Upper_L.world.clone().add(rest.Front_Upper_R.world).multiplyScalar(.5);
 return {bones,rest,hip,shoulder,torso:hip.distanceTo(shoulder),lastTime:null,orientation:new Quaternion()};
}
function place(bone:Bone,target:Vector3){bone.parent!.updateWorldMatrix(true,false);bone.position.copy(bone.parent!.worldToLocal(target.clone()));bone.updateWorldMatrix(false,true);}
function rotate(bone:Bone,world:Quaternion){const parent=bone.parent!.getWorldQuaternion(new Quaternion());bone.quaternion.copy(parent.invert().multiply(world));bone.updateWorldMatrix(false,true);}
function aim(rig:Rig3D,boneName:string,childName:string,target:Vector3,base:Quaternion){
 const bone=rig.bones[boneName];
 const direction=target.clone().sub(bone.getWorldPosition(new Vector3()));
 const rest=rig.rest[childName].world.clone().sub(rig.rest[boneName].world).applyQuaternion(base);
 if(direction.lengthSq()<1e-10||rest.lengthSq()<1e-10)return;
 const q=new Quaternion().setFromUnitVectors(rest.normalize(),direction.normalize()).multiply(base);
 rotate(bone,q);
}
/** Fit surface-marker positions to an artist skeleton; unmeasured tips stay estimates. */
export function retarget3D(rig:Rig3D,group:Group,frame:Frame,torsoLength:number){
 if(!frame.world)return false;
 const p=Object.fromEntries(Object.entries(frame.world).map(([k,v])=>[k,vec(v)]));
 const hipPair=mid(p.hip_left,p.hip_right),shoulderPair=mid(p.shoulder_left,p.shoulder_right);
 const hip=hipPair||p.spine_rear?.clone(),shoulder=shoulderPair||p.spine_front?.clone();
 if(!hip||!shoulder)return false;
 if(rig.lastTime===frame.time)return true;
 if(rig.lastTime!==null&&(frame.time<rig.lastTime||frame.time-rig.lastTime>1))for(const [name,b] of Object.entries(rig.bones)){b.position.copy(rig.rest[name].position);b.quaternion.copy(rig.rest[name].quaternion);}
 rig.lastTime=frame.time;
 const scale=Math.max(.6,Math.min(2,torsoLength/rig.torso));
 const side=p.hip_left&&p.hip_right?p.hip_left.clone().sub(p.hip_right):p.shoulder_left&&p.shoulder_right?p.shoulder_left.clone().sub(p.shoulder_right):new Vector3(1,0,0).applyQuaternion(rig.orientation);
 const bodyQ=orientation(side,shoulder.clone().sub(hip),rig.orientation);rig.orientation.copy(bodyQ);
 const up=new Vector3(0,1,0).applyQuaternion(bodyQ);
 if(!hipPair)hip.addScaledVector(up,-.02*scale);
 if(!shoulderPair)shoulder.addScaledVector(up,-.02*scale);
 group.scale.setScalar(scale);group.quaternion.copy(bodyQ);
 group.position.copy(hip).sub(rig.hip.clone().multiplyScalar(scale).applyQuaternion(bodyQ));
 group.updateWorldMatrix(true,true);
 const chestSide=p.shoulder_left&&p.shoulder_right?p.shoulder_left.clone().sub(p.shoulder_right):side;
 const chestForward=p.spine_front&&p.spine_mid?p.spine_front.clone().sub(p.spine_mid):shoulder.clone().sub(hip);
 const chestQ=orientation(chestSide,chestForward,bodyQ);
 const hipTarget=hip.clone().add(rig.rest.Hips.world.clone().sub(rig.hip).multiplyScalar(scale).applyQuaternion(bodyQ));
 const chestTarget=shoulder.clone().add(rig.rest.Chest.world.clone().sub(rig.shoulder).multiplyScalar(scale).applyQuaternion(chestQ));
 place(rig.bones.Hips,hipTarget);rotate(rig.bones.Hips,bodyQ);
 const spineTarget=p.spine_mid?p.spine_mid.clone().addScaledVector(up,-.022*scale):hipTarget.clone().lerp(chestTarget,.5);
 place(rig.bones.Spine,spineTarget);rotate(rig.bones.Spine,orientation(side,chestTarget.clone().sub(spineTarget),bodyQ));
 place(rig.bones.Chest,chestTarget);rotate(rig.bones.Chest,chestQ);
 if(p.head_front&&p.head_back){
  const headSide=p.head_left?p.head_left.clone().sub(p.head_back.clone().lerp(p.head_front,.5)):chestSide;
  const headQ=orientation(headSide,p.head_front.clone().sub(p.head_back),chestQ);
  const head=p.head_back.clone().add(new Vector3(0,-.008,.005).multiplyScalar(scale).applyQuaternion(headQ));
  for(const [bone,t] of [['Neck1',.45],['Neck2',.78],['Head',1]] as const){
   place(rig.bones[bone],chestTarget.clone().lerp(head,t));rotate(rig.bones[bone],chestQ.clone().slerp(headQ,t));
  }
 }
 for(const [a,b,c,upper,lower,pastern,paw] of LIMBS){
  if(!p[a]||!p[b]||!p[c])continue;
  // Endpoints are arm/shin surface markers. The small terminal extension is
  // inferred from rig anatomy; it is never described as a measured paw tip.
  const extension=rig.rest[paw].world.distanceTo(rig.rest[pastern].world)*scale;
  const tip=p[c]!.clone().add(p[c]!.clone().sub(p[b]!).normalize().multiplyScalar(extension));
  tip.y=Math.max(.002,tip.y);
  place(rig.bones[upper],p[a]!);aim(rig,upper,lower,p[b]!,bodyQ);
  place(rig.bones[lower],p[b]!);aim(rig,lower,pastern,p[c]!,bodyQ);
  place(rig.bones[pastern],p[c]!);aim(rig,pastern,paw,tip,bodyQ);
  place(rig.bones[paw],tip);rotate(rig.bones[paw],bodyQ);
 }
 // Tail markers are absent. Keep the rest shape, applying only a floor bound.
 for(let i=1;i<=6;i++){
  const b=rig.bones['Tail'+i];b.position.copy(rig.rest[b.name].position);b.quaternion.copy(rig.rest[b.name].quaternion);b.updateWorldMatrix(true,true);
  const at=b.getWorldPosition(new Vector3());if(at.y<.002){at.y=.002;place(b,at);}
 }
 return true;
}
