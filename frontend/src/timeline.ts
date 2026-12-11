export type ObservatoryClock={epoch:number;server_time:number;duration:number;video_sha256:string};
export function sessionSeconds(epoch:number,now:number){return Math.max(0,now-epoch);}
export function playbackPhase(epoch:number,now:number,duration:number){
 if(!Number.isFinite(duration)||duration<=0)return 0;
 return sessionSeconds(epoch,now)%duration;
}
export type PlaybackPart={file:string;start_seconds:number;duration_seconds:number};
export function playbackLocation(parts:PlaybackPart[],phase:number){
 if(!parts.length)throw new Error('Observation program has no media');
 const duration=parts.at(-1)!.start_seconds+parts.at(-1)!.duration_seconds;
 if(!Number.isFinite(phase)||!Number.isFinite(duration)||duration<=0)throw new Error('Invalid observation time');
 // Adding a whole duration to an already-positive phase loses precision at
 // decimal MP4 boundaries and can select the clip that just finished.
 const remainder=phase%duration;
 let time=remainder<0?remainder+duration:remainder;
 const epsilon=1e-7; // Sub-microsecond snapping, far below a 30 FPS frame.
 if(duration-time<epsilon)time=0;
 let selected=0;
 for(let i=1;i<parts.length;i++){
  if(time+epsilon<parts[i].start_seconds)break;
  selected=i;
 }
 return {index:selected,time:Math.max(0,time-parts[selected].start_seconds)};
}
export function parseClock(value:unknown):ObservatoryClock{
 const c=value as ObservatoryClock;
 if(!c||![c.epoch,c.server_time,c.duration].every(Number.isFinite)||c.epoch<=0||c.duration<=0||typeof c.video_sha256!=='string')throw new Error('Invalid observatory clock');
 return c;
}
export function savedEpoch(storage:Pick<Storage,'getItem'|'setItem'>|null,now:number){
 const key='immortal.observatory.epoch.v1';
 try{const prior=Number(storage?.getItem(key));if(prior>0&&prior<=now)return prior;storage?.setItem(key,String(now));}catch{/* Storage may be unavailable in a private browser. */}
 return now;
}
