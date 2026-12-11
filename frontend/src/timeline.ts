export type ObservatoryClock={epoch:number;server_time:number;duration:number;video_sha256:string};
export function sessionSeconds(epoch:number,now:number){return Math.max(0,now-epoch);}
export function playbackPhase(epoch:number,now:number,duration:number){
 if(!Number.isFinite(duration)||duration<=0)return 0;
 return sessionSeconds(epoch,now)%duration;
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
