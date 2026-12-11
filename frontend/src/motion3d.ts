import type {WorldPoint} from './pose';
import type {CameraCalibration} from './camera3d';

export type MotionPart={file:string;start_seconds:number;duration_seconds:number;frames:number;bytes:number;sha256:string};
export type MotionManifest={schema:string;encoding:string;coordinate_system:string;video_sha256:string;markers:string[];stride:number;fps:number;torso_length_m:number;parts:MotionPart[];cameras?:CameraCalibration[]};
export type MotionBuffer={manifest:MotionManifest;part:MotionPart;values:Float32Array};
export function validateMotionManifest(value:unknown,videoHash:string):MotionManifest{
 const m=value as MotionManifest;
 if(m?.schema!=='immortal.motion3d/v1'||m.encoding!=='float32-le'||m.coordinate_system!=='world_metres_y_up'||m.video_sha256!==videoHash||!Array.isArray(m.markers)||m.markers.length<4||m.markers.length>64||new Set(m.markers).size!==m.markers.length||m.stride!==1+3*m.markers.length||m.fps!==30||!Number.isFinite(m.torso_length_m)||m.torso_length_m<.03||m.torso_length_m>.4||!Array.isArray(m.parts)||!m.parts.length)throw new Error('Invalid 3D motion provenance');
 for(const p of m.parts)if(!/^motion-\d{3}\.bin$/.test(p.file)||!Number.isFinite(p.start_seconds)||p.start_seconds<0||!Number.isFinite(p.duration_seconds)||p.duration_seconds<=0||!Number.isInteger(p.frames)||p.frames<0||p.bytes!==p.frames*m.stride*4||!/^[a-f0-9]{64}$/.test(p.sha256))throw new Error('Invalid 3D motion part');
 for(const c of m.cameras||[])if(c.width<=0||c.height<=0||c.rotation.length!==3||c.intrinsic.length!==3||c.rotation.some(r=>r.length!==3)||c.intrinsic.some(r=>r.length!==3)||c.translation_mm.length!==3||![...c.rotation.flat(),...c.intrinsic.flat(),...c.translation_mm].every(Number.isFinite))throw new Error('Invalid source camera calibration');
 return m;
}
export async function decodeMotion(manifest:MotionManifest,part:MotionPart,bytes:ArrayBuffer):Promise<MotionBuffer>{
 if(bytes.byteLength!==part.bytes)throw new Error('3D motion length mismatch');
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
 if(hash!==part.sha256)throw new Error('3D motion checksum mismatch');
 // Explicit little-endian decoding also supports hosts with another byte order.
 const view=new DataView(bytes),values=new Float32Array(bytes.byteLength/4);
 for(let i=0;i<values.length;i++)values[i]=view.getFloat32(i*4,true);
 let prior=-Infinity;
 for(let i=0;i<part.frames;i++){
  const time=values[i*manifest.stride];
  if(!Number.isFinite(time)||time<0||time<=prior||time>part.duration_seconds+.001)throw new Error('Invalid 3D timestamps');
  prior=time;
  for(let j=1;j<manifest.stride;j++){const v=values[i*manifest.stride+j];if(!Number.isNaN(v)&&(!Number.isFinite(v)||Math.abs(v)>2))throw new Error('Invalid 3D coordinate');}
 }
 return {manifest,part,values};
}
export function sampleMotion(buffer:MotionBuffer|null,time:number):Record<string,WorldPoint|null>|null{
 if(!buffer||!Number.isFinite(time)||!buffer.part.frames)return null;
 const {manifest:m,part,values:v}=buffer,t=time-part.start_seconds,s=m.stride;
 if(t<v[0]-1e-5||t>v[(part.frames-1)*s]+1e-5)return null;
 let lo=0,hi=part.frames-1;
 while(lo<hi){const mid=(lo+hi)>>1;if(v[mid*s]<t)lo=mid+1;else hi=mid;}
 const b=lo,a=Math.abs(v[b*s]-t)<1e-4?b:Math.max(0,b-1),gap=v[b*s]-v[a*s];
 if(gap>.1)return null;
 const q=gap?Math.max(0,Math.min(1,(t-v[a*s])/gap)):0;
 const points:Record<string,WorldPoint|null>={};
 for(let j=0;j<m.markers.length;j++){
  const ai=a*s+1+j*3,bi=b*s+1+j*3;
  if(![v[ai],v[ai+1],v[ai+2],v[bi],v[bi+1],v[bi+2]].every(Number.isFinite)){points[m.markers[j]]=null;continue;}
  points[m.markers[j]]={x:v[ai]+(v[bi]-v[ai])*q,y:v[ai+1]+(v[bi+1]-v[ai+1])*q,z:v[ai+2]+(v[bi+2]-v[ai+2])*q,confidence:1,interpolated:a!==b};
 }
 return Object.values(points).some(Boolean)?points:null;
}
