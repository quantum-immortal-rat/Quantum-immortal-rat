export type Landmark={x:number;y:number;confidence:number;interpolated?:boolean}|null;
export type WorldPoint={x:number;y:number;z:number;confidence:number;interpolated?:boolean};
export type Frame={time:number;landmarks:Record<string,Landmark>;world?:Record<string,WorldPoint|null>};
export type PoseSequence={schema:string;coordinate_system:'normalized_image';depth_source:string;provenance:Record<string,unknown>;frames:Frame[]};
export function validatePose(value:unknown):PoseSequence{
 const p=value as PoseSequence;
 if(p?.schema!=='immortal.pose/v1'||p.coordinate_system!=='normalized_image'||!Array.isArray(p.frames)||!p.frames.length)throw new Error('Expected immortal.pose/v1 normalized image coordinates');
 let previous=-Infinity;
 for(const f of p.frames){
  if(!Number.isFinite(f.time)||f.time<0||f.time<=previous)throw new Error('Pose timestamps must increase');previous=f.time;
  for(const point of Object.values(f.landmarks))if(point!==null && (![point.x,point.y,point.confidence].every(Number.isFinite)||point.x<0||point.x>1||point.y<0||point.y>1||point.confidence<0||point.confidence>1))throw new Error('Invalid landmark coordinates or confidence');
 }
 return p;
}
export function samplePose(p:PoseSequence|null,t:number,maxGap=.25):Frame|null{
 if(!p||!p.frames.length||!Number.isFinite(t))return null;
 const frames=p.frames;let lo=0,hi=frames.length-1;
 if(t<frames[0].time||t>frames[hi].time)return null;
 while(lo<hi){const mid=Math.floor((lo+hi)/2);if(frames[mid].time<t)lo=mid+1;else hi=mid;}
 const b=frames[lo];if(Math.abs(b.time-t)<1e-6)return b;
 const a=frames[Math.max(0,lo-1)];if(b.time-a.time>maxGap)return null;
 const q=(t-a.time)/(b.time-a.time);const landmarks:Record<string,Landmark>={};
 for(const name of new Set([...Object.keys(a.landmarks),...Object.keys(b.landmarks)])){
  const x=a.landmarks[name],y=b.landmarks[name];landmarks[name]=x&&y?{x:x.x+(y.x-x.x)*q,y:x.y+(y.y-x.y)*q,confidence:Math.min(x.confidence,y.confidence),interpolated:true}:null;
 }
 return {time:t,landmarks};
}
export function visible(f:Frame|null,name:string,threshold=.5){const p=f?.landmarks[name];return p&&p.confidence>=threshold?p:null;}
export function bodyTransform(frame:Frame|null,arena=1.2){
 if(frame?.world){
  const l=frame.world.hip_left,r=frame.world.hip_right;
  const body=frame.world.spine_mid||frame.world.spine_rear||(l&&r?{x:(l.x+r.x)/2,y:(l.y+r.y)/2,z:(l.z+r.z)/2}:null);
  const head=frame.world.head_front||frame.world.spine_front;
  if(body)return {x:body.x,y:body.y,z:body.z,heading:head?Math.atan2(head.x-body.x,head.z-body.z):0,hasHeading:!!head};
 }
 const body=visible(frame,'body_center')||visible(frame,'spine_mid')||visible(frame,'spine')||visible(frame,'tail_base');
 const nose=visible(frame,'nose')||visible(frame,'head')||visible(frame,'spine_front');
 if(!body)return null;
 return {x:(body.x-.5)*arena,z:(body.y-.5)*arena,heading:nose?Math.atan2(nose.x-body.x,nose.y-body.y):0,hasHeading:!!nose};
}
