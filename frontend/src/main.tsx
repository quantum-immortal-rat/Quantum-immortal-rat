import React,{useEffect,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import RatScene from './RatScene';
import ProjectLinks from './ProjectLinks';
import {decodeMotion,sampleMotion,validateMotionManifest,MotionBuffer,MotionManifest} from './motion3d';
import {samplePose,validatePose,bodyTransform,PoseSequence} from './pose';
import {correlation,counts,convergence,chshValue,decodeRecord,verifyRecord,recordTime,basisAgreement,HardwareRecord,ReferenceExperiment} from './telemetry';
import './style.css';
import savedRecordText from '../public/quantum/latest.json?raw';
const SAVED_RECORD=decodeRecord(JSON.parse(savedRecordText));
const RECORD_CACHE='immortal.telemetry.last-good.v1';
import {parseClock,playbackPhase,playbackLocation,savedEpoch,sessionSeconds} from './timeline';
import observation from '../../models/rat7m-video-provenance.json';
const VIDEO_HASH=observation.sha256;
const clock=(s:number)=>[Math.floor(s/3600),Math.floor(s/60)%60,Math.floor(s)%60].map(n=>String(n).padStart(2,'0')).join(':');
const number=(n:number)=>n.toLocaleString('en-US');
const labels=['00','01','10','11'];
type Overview={server_time:number;specimens:any[];videos:any[];poses:any[];models:any[];quantum_jobs:any[];buffered_bits:number;events:any[];hardware_credentials_configured:boolean};
function Atom(){return <svg width="25" height="25" viewBox="0 0 30 30" fill="none" stroke="currentColor" strokeWidth="1.2" aria-hidden="true">{[0,60,120].map(a=><ellipse key={a} cx="15" cy="15" rx="13" ry="5" transform={`rotate(${a} 15 15)`}/>)}<circle cx="15" cy="15" r="2" fill="currentColor"/></svg>;}
function Title({label,title,aside}:{label:string;title:string;aside?:React.ReactNode}){return <div className="panel-title"><div><p className="eyebrow">{label}</p><h2>{title}</h2></div>{aside}</div>;}
function Orb(){return <div className="quantum-orb" aria-hidden="true"><svg viewBox="0 0 500 250"><defs><radialGradient id="core"><stop stopColor="#aaffc5"/><stop offset=".3" stopColor="#3cad79" stopOpacity=".35"/><stop offset="1" stopColor="#0e3024" stopOpacity="0"/></radialGradient></defs><circle cx="260" cy="125" r="115" fill="url(#core)"/>{[0,45,90,135].map(a=><ellipse key={a} cx="260" cy="125" rx="126" ry="35" transform={`rotate(${a} 260 125)`} fill="none" stroke="#75cba4" strokeOpacity=".35" strokeDasharray={a===90?'2 5':undefined}/>)}<circle cx="260" cy="125" r="8" fill="#ccffdf"/><circle cx="134" cy="125" r="4" fill="#b7fcd2"/><circle cx="349" cy="214" r="4" fill="#b7fcd2"/><path d="M25 125h90m285 0h75M260 5v25m0 190v25" stroke="#467d64"/><text x="28" y="110">|0&#10217;</text><text x="442" y="110">|1&#10217;</text></svg><span>OBSERVE / ENCODE / PERSIST</span></div>;}
function LineChart({memory}:{memory:string[]}){
 const [hover,setHover]=useState<number|null>(null);const values=convergence(memory);const W=600,H=190,L=42,R=12,T=12,B=30;
 const point=(p:{x:number;y:number})=>`${L+p.x/1024*(W-L-R)},${T+(1-p.y)/2*(H-T-B)}`;
 return <div className="line-wrap"><svg role="img" aria-label="Cumulative measured Z-basis correlation by shot count" viewBox={`0 0 ${W} ${H}`} onMouseLeave={()=>setHover(null)}>
 {[0,.5,1].map(y=><g key={y}><line x1={L} x2={W-R} y1={T+(1-y)/2*(H-T-B)} y2={T+(1-y)/2*(H-T-B)} className="chart-grid"/><text x="8" y={T+(1-y)/2*(H-T-B)+4}>{y.toFixed(1)}</text></g>)}
 {[0,256,512,768,1024].map(x=><text key={x} x={L+x/1024*(W-L-R)} y={H-6} textAnchor="middle">{x}</text>)}
 <defs><linearGradient id="line-fill" x1="0" y1="0" x2="0" y2="1"><stop stopColor="#80e7ac" stopOpacity=".2"/><stop offset="1" stopColor="#80e7ac" stopOpacity="0"/></linearGradient></defs>
 <path d={`M${L},${H-B} L${values.map(point).join(' L')} L${W-R},${H-B}Z`} fill="url(#line-fill)"/>
 <polyline points={values.map(point).join(' ')} fill="none" stroke="#9cf1bb" strokeWidth="2"/>
 {values.map((p,i)=><rect key={i} x={L+p.x/1024*(W-L-R)-4} y={T} width="8" height={H-B-T} fill="transparent" onMouseEnter={()=>setHover(i)}/>)}
 {hover!==null&&<line x1={L+values[hover].x/1024*(W-L-R)} x2={L+values[hover].x/1024*(W-L-R)} y1={T} y2={H-B} stroke="#b9f4ce" strokeDasharray="3 4"/>}
 </svg><div className="chart-caption"><span>SHOT INDEX / PROJECT HARDWARE</span><span>{hover!==null?`n = ${values[hover].x} / E = ${values[hover].y.toFixed(4)}`:'Hover to inspect'}</span></div></div>;
}
function Circuit(){return <svg className="circuit" viewBox="0 0 500 130" role="img" aria-label="Bell circuit: Hadamard, controlled NOT, measure both qubits"><text x="10" y="43">q0 |0&#10217;</text><text x="10" y="99">q1 |0&#10217;</text><path d="M90 38h390M90 94h390" stroke="#456756" strokeWidth="1.4"/><rect x="130" y="20" width="38" height="36" rx="3" fill="#193c2a" stroke="#a2e6b6"/><text x="149" y="44" textAnchor="middle" fill="#d0fbe0">H</text><path d="M242 38v56" stroke="#adf8c7" strokeWidth="2"/><circle cx="242" cy="38" r="5" fill="#adf8c7"/><circle cx="242" cy="94" r="12" fill="#0e1b14" stroke="#adf8c7"/><path d="M242 85v18m-9-9h18" stroke="#adf8c7"/>{[38,94].map(y=><g key={y}><rect x="350" y={y-18} width="40" height="36" rx="3" fill="#17231d" stroke="#698572"/><path d={`M357 ${y+5}a13 13 0 0 1 26 0m-13 0 8-13`} fill="none" stroke="#b2c8b9"/></g>)}</svg>;}
function App(){
 const video=useRef<HTMLVideoElement>(null),ws=useRef<WebSocket|null>(null);
 const epoch=useRef(savedEpoch((()=>{try{return localStorage;}catch{return null;}})(),Date.now()/1000));
 const serverAnchor=useRef({wall:Date.now()/1000,mono:performance.now()});
 const serverNow=()=>serverAnchor.current.wall+(performance.now()-serverAnchor.current.mono)/1000;
 const [partIndex,setPartIndex]=useState(0);
 const partRef=useRef(0),pendingPhase=useRef<number|null>(null);
 const alignVideo=()=>{
  const el=video.current;if(!el)return;
  const phase=pendingPhase.current??playbackPhase(epoch.current,serverNow(),observation.duration_seconds);
  pendingPhase.current=null;
  const target=playbackLocation(observation.media,phase);
  if(target.index!==partRef.current){pendingPhase.current=phase;partRef.current=target.index;setPartIndex(target.index);setPlaying(false);return;}
  if(Number.isFinite(el.duration)&&el.duration>0){el.playbackRate=1;el.currentTime=Math.min(target.time,Math.max(0,el.duration-.001));}
 };
 const advanceVideo=()=>{
  const next=(partRef.current+1)%observation.media.length;
  pendingPhase.current=observation.media[next].start_seconds;
  partRef.current=next;setPartIndex(next);setPlaying(false);
 };
 const [now,setNow]=useState(new Date()),[uptime,setUptime]=useState(()=>sessionSeconds(epoch.current,Date.now()/1000)),[time,setTime]=useState(0),[playing,setPlaying]=useState(false),[videoError,setVideoError]=useState('');
 const [experiment,setExperiment]=useState<ReferenceExperiment|null>(SAVED_RECORD.experiment),[loadError,setLoadError]=useState(''),[basis,setBasis]=useState<'z'|'x'>('z');
 const [resultHash,setResultHash]=useState(SAVED_RECORD.hash),[ibmStatus,setIbmStatus]=useState<any>(null);
 const [wireframe,setWireframe]=useState(false),[reset,setReset]=useState(0),[integrity,setIntegrity]=useState('Saved QRAT hardware record');
 const [modal,setModal]=useState(false),[apiUrl,setApiUrl]=useState(import.meta.env.VITE_API_URL||''),[token,setToken]=useState(''),[connected,setConnected]=useState(false),[notice,setNotice]=useState('');
 const [data,setData]=useState<Overview|null>(null),[specimenId,setSpecimenId]=useState(''),[pose,setPose]=useState<PoseSequence|null>(null);
 const [referencePose,setReferencePose]=useState<PoseSequence|null>(null);
 const [cloneCount,setCloneCount]=useState(2);
 const [motionManifest,setMotionManifest]=useState<MotionManifest|null>(null),[motionBuffer,setMotionBuffer]=useState<MotionBuffer|null>(null);
 const motionCache=useRef(new Map<number,MotionBuffer>());
 const [showMarkers,setShowMarkers]=useState(false),[matchCamera,setMatchCamera]=useState(true);
 const currentRecord=useRef<HardwareRecord>(SAVED_RECORD);
 const [recordRaw,setRecordRaw]=useState(SAVED_RECORD.raw);
 function retainRecord(record:HardwareRecord){if(recordTime(record)<recordTime(currentRecord.current))return;currentRecord.current=record;setExperiment(record.experiment);setResultHash(record.hash);setRecordRaw(record.raw);setIntegrity('SHA-256 verified');setLoadError('');try{localStorage.setItem(RECORD_CACHE,JSON.stringify(record));}catch{}}
 const specimen=data?.specimens.find(s=>s.id===specimenId)||data?.specimens[0];const model=data?.models.find(m=>m.id===specimen?.model_id);
 useEffect(()=>{const id=setInterval(()=>{setNow(new Date());setUptime(sessionSeconds(epoch.current,serverNow()));},200);return()=>{clearInterval(id);ws.current?.close();};},[]);
 useEffect(()=>{
  const abort=new AbortController();const sent=performance.now();
  fetch('/api/observatory',{cache:'no-store',signal:abort.signal}).then(async r=>{if(!r.ok)throw new Error('Clock unavailable');const c=parseClock(await r.json());if(c.video_sha256!==VIDEO_HASH)throw new Error('Clock video mismatch');epoch.current=c.epoch;try{localStorage.setItem('immortal.observatory.epoch.v1',String(c.epoch));}catch{}serverAnchor.current={wall:c.server_time+(performance.now()-sent)/2000,mono:performance.now()};setUptime(sessionSeconds(c.epoch,serverNow()));alignVideo();}).catch(()=>{});
  const drift=setInterval(()=>{const el=video.current;if(el&&!el.paused&&document.visibilityState==='visible'&&Number.isFinite(el.duration)){const phase=playbackPhase(epoch.current,serverNow(),observation.duration_seconds);const target=playbackLocation(observation.media,phase);if(target.index!==partRef.current||Math.abs(el.currentTime-target.time)>1.25)alignVideo();}},5000);
  return()=>{abort.abort();clearInterval(drift);};
 },[]);
 useEffect(()=>{
  const element=video.current;if(!element)return;
  const sync=()=>setTime(observation.media[partIndex].start_seconds+element.currentTime);
  let callback=0,timer=0;
  if('requestVideoFrameCallback' in element){const tick:VideoFrameRequestCallback=(_,metadata)=>{setTime(observation.media[partIndex].start_seconds+metadata.mediaTime);callback=element.requestVideoFrameCallback(tick);};callback=element.requestVideoFrameCallback(tick);}
  else timer=window.setInterval(sync,33);
  element.addEventListener('seeked',sync);element.addEventListener('loadeddata',sync);
  return()=>{if(callback)element.cancelVideoFrameCallback(callback);clearInterval(timer);element.removeEventListener('seeked',sync);element.removeEventListener('loadeddata',sync);};
 },[partIndex]);
 useEffect(()=>{
  const controller=new AbortController();
  fetch('/research/rat7m.pose.json?v='+VIDEO_HASH.slice(0,12),{signal:controller.signal}).then(async r=>{if(!r.ok)throw new Error('Reference motion capture unavailable');const p=validatePose(await r.json());if(p.provenance.video_sha256!==VIDEO_HASH)throw new Error('Reference pose belongs to a different recording');setReferencePose(p);}).catch(e=>{if(e.name!=='AbortError')setNotice(e.message);});
  return()=>controller.abort();
 },[]);
 useEffect(()=>{
  const controller=new AbortController();
  fetch('/research/motion3d/manifest.json?v='+VIDEO_HASH.slice(0,12),{signal:controller.signal}).then(async r=>{
   if(!r.ok)throw new Error('3D motion manifest unavailable');
   const m=validateMotionManifest(await r.json(),VIDEO_HASH);
   if(m.parts.length!==observation.media.length||m.parts.some((p,i)=>Math.abs(p.start_seconds-observation.media[i].start_seconds)>.001))throw new Error('3D motion/video timeline mismatch');
   setMotionManifest(m);
  }).catch(e=>{if(e.name!=='AbortError')setNotice(e.message);});
  return()=>controller.abort();
 },[]);
 useEffect(()=>{
  if(!motionManifest)return;
  const controller=new AbortController();let active=true;
  async function load(index:number){
   const cached=motionCache.current.get(index);if(cached)return cached;
   const part=motionManifest!.parts[index];
   const response=await fetch('/research/motion3d/'+part.file+'?v='+part.sha256.slice(0,12),{signal:controller.signal});
   if(!response.ok)throw new Error('3D measurements unavailable; last digital pose retained.');
   const data=await decodeMotion(motionManifest!,part,await response.arrayBuffer());
   motionCache.current.set(index,data);
   while(motionCache.current.size>3)motionCache.current.delete(motionCache.current.keys().next().value!);
   return data;
  }
  setMotionBuffer(motionCache.current.get(partIndex)||null);
  load(partIndex).then(data=>{if(active)setMotionBuffer(data);return load((partIndex+1)%motionManifest.parts.length);}).catch(e=>{if(active&&e.name!=='AbortError')setNotice(e.message);});
  return()=>{active=false;controller.abort();};
 },[motionManifest,partIndex]);
 async function verify(){try{await verifyRecord({raw:recordRaw,hash:resultHash});setIntegrity('SHA-256 verified');setLoadError('');}catch(e){setLoadError((e as Error).message);setIntegrity('Verification failed / last valid record retained');}}
 function downloadRaw(){const url=URL.createObjectURL(new Blob([recordRaw],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=`qrat-${experiment?.hardware_job_id}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 useEffect(()=>{let active=true;verifyRecord(SAVED_RECORD).then(r=>{if(active)retainRecord(r);}).catch(()=>{});try{const cached=localStorage.getItem(RECORD_CACHE);if(cached)verifyRecord(JSON.parse(cached)).then(r=>{if(active)retainRecord(r);}).catch(()=>{});}catch{}return()=>{active=false;};},[]);
 useEffect(()=>{const resume=()=>{if(document.visibilityState==='visible'){alignVideo();video.current?.play().catch(()=>setVideoError('Browser autoplay is blocked. Reload with autoplay allowed.'));}};document.addEventListener('visibilitychange',resume);return()=>document.removeEventListener('visibilitychange',resume);},[]);
 useEffect(()=>{
  let active=true;
  async function refresh(){try{const r=await fetch('/api/telemetry',{cache:'no-store'});if(!r.ok)return;const d=await r.json();if(!active)return;setIbmStatus(d.status);
   if(d.latest?.raw){const record=await verifyRecord(d.latest);if(active)retainRecord(record);}
  }catch{/* Retain the last completed, verified experiment on any refresh failure. */}}
  refresh();const timer=setInterval(refresh,30000);return()=>{active=false;clearInterval(timer);};
 },[]);
 async function request(path:string,body?:unknown){const r=await fetch(apiUrl.replace(/\/$/,'')+path,{method:body===undefined?'GET':'POST',headers:{Authorization:'Bearer '+token,...(body===undefined?{}:{'Content-Type':'application/json'})},body:body===undefined?undefined:JSON.stringify(body)});if(!r.ok){const e=await r.json();throw new Error(typeof e.detail==='string'?e.detail:'Laboratory request failed');}return r.json();}
 function update(d:Overview){setData(d);setSpecimenId(id=>id||d.specimens[0]?.id||'');}
 async function connect(){try{update(await request('/api/overview'));ws.current?.close();const u=new URL(apiUrl||location.origin);u.protocol=u.protocol==='https:'?'wss:':'ws:';u.pathname='/ws';u.search='';const socket=new WebSocket(u);ws.current=socket;socket.onopen=()=>socket.send(JSON.stringify({token}));socket.onmessage=e=>{try{update(JSON.parse(e.data));setConnected(true);}catch{}};socket.onclose=()=>setConnected(false);socket.onerror=()=>setNotice('Laboratory stream unavailable. Check URL and allowed origins.');setConnected(true);setModal(false);setNotice('Connected to the rat runtime. Project measurement provenance is available for verification.');}catch(e){setNotice((e as Error).message);}}
 async function action(fn:()=>Promise<unknown>){try{await fn();update(await request('/api/overview'));setNotice('Laboratory operation saved.');}catch(e){setNotice((e as Error).message);}}
 async function forkCohort(mode:'mirror'|'immortal'){
  if(!specimen)return;
  await action(()=>request(`/api/specimens/${specimen.id}/clones`,{count:cloneCount,name_prefix:specimen.name+' branch',mode,request_id:crypto.randomUUID()}));
 }
 async function exportAudit(){
  if(!specimen)return;
  try{const bundle=await request(`/api/specimens/${specimen.id}/audit-bundle`);const url=URL.createObjectURL(new Blob([JSON.stringify(bundle,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=`${specimen.id}.branch-audit.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);setNotice(bundle.verification.valid?'Audit exported: all decisions verified.':'Audit exported with verification failures.');}catch(e){setNotice((e as Error).message);}
 }
 useEffect(()=>{setPose(null);if(!connected||!specimen?.video_id)return;const v=data?.videos.find(v=>v.id===specimen.video_id);if(v?.sha256!==VIDEO_HASH)return;const p=data?.poses.filter(p=>p.video_id===v.id).at(-1);if(!p)return;let active=true;request('/api/poses/'+p.id).then(p=>{if(active)setPose(validatePose(p));}).catch(()=>{});return()=>{active=false;};},[connected,specimen?.video_id,specimenId,data?.poses.length]);
 const selected=experiment?(basis==='z'?experiment.same_basis_z:experiment.same_basis_x):null;const distribution=selected?counts(selected):null;
 const agreement=experiment?basisAgreement(experiment.same_basis_z):null;
 const xAgreement=experiment?basisAgreement(experiment.same_basis_x):null;
 const S=experiment?chshValue(experiment):null;
 const shots=experiment?experiment.same_basis_z.memory_q1q0.length+experiment.same_basis_x.memory_q1q0.length+experiment.chsh.settings.reduce((s,p)=>s+p.memory_q1q0.length,0):0;
 const fullBody=!!motionManifest&&specimen?.mode!=='immortal';
 const world=motionBuffer?.part.file===motionManifest?.parts[partIndex]?.file?sampleMotion(motionBuffer,time):null;
 let frame=fullBody?(world?{time,landmarks:{},world}:null):samplePose(pose||referencePose,time);
 if(!bodyTransform(frame))frame=null;
 if(specimen?.mode==='immortal'){const m=specimen.state?.motion;frame=m?samplePose({schema:'immortal.pose/v1',coordinate_system:'normalized_image',depth_source:'estimated-ground-plane',provenance:{},frames:m.frames},Math.max(0,Math.min(m.duration,(specimen.pause_reason?m.started_at+m.duration:now.getTime()/1000)-m.started_at))):null;}
 const ibmFresh=ibmStatus?.connected&&ibmStatus?.checked_at&&now.getTime()-Date.parse(ibmStatus.checked_at)<150000;
 const observationSession=observation.sessions.find(s=>time>=s.start_seconds&&time<s.start_seconds+s.duration_seconds)||observation.sessions[0];
 const calibration=fullBody&&matchCamera?motionManifest?.cameras?.find(c=>time>=c.start_seconds&&time<c.start_seconds+c.duration_seconds):undefined;
 const utc=now.toISOString().slice(11,19)+' UTC';
 return <div className="app-shell"><aside className="rail"><a href="#" className="rail-brand" aria-label="Immortal Rat home"><Atom/></a><nav aria-label="Laboratory navigation"><a href="#observation" title="Observation"><span className="rail-icon">&#9678;</span>Observe</a><a href="#quantum" title="Quantum telemetry"><span className="rail-icon">&#8767;</span>Quantum</a><a href="#provenance" title="Provenance"><span className="rail-icon">&#9638;</span>Records</a></nav><span className="rail-bottom">IR / QL</span></aside>
 <div className="lab"><ProjectLinks/><header><a href="#" className="brand">QUANTUM IMMORTAL<span>RAT</span><small>$QRAT / BEHAVIOR LAB</small></a><div className="header-right"><span className="system-status"><i/>OBSERVATORY ONLINE</span><time>{utc}</time><button className="operator-button" onClick={()=>setModal(true)}>{connected?'RUNTIME CONNECTED':'CONNECT RUNTIME'}</button></div></header><main>
 <section className="hero"><div><div className="eyebrow"><span className="tiny-line"/>BIOLOGICAL SIGNAL. DIGITAL CONTINUITY.</div><h1>The body is temporary.<br/><em>The data is eternal.</em></h1><p>A window into a physical life. A persistent digital representation.<br/>An experiment at the intersection of behavior and quantum measurement.</p><div className="hero-tags"><span>RATTUS NORVEGICUS</span><span>IBM QUANTUM HARDWARE</span><span>OPEN SCIENCE</span></div></div><Orb/></section>
 {notice&&<div className="notice" role="status">{notice}<button onClick={()=>setNotice('')} aria-label="Dismiss notification">&#215;</button></div>}
 <section className="observation-toolbar" id="observation"><div><span className="pulse-dot"/><strong>CONTINUITY OBSERVATORY</strong><span className="subtle">SESSION {clock(uptime)}</span></div><div className="mode-label">{specimen?.mode==='immortal'?'INDEPENDENT RUNTIME':'REFERENCE OBSERVATION'} <span className="subtle">/ {model?'MODEL ATTACHED':'UNTRAINED'}</span></div></section>
 <section className="realms" aria-label="Physical and digital observation"><article className="realm"><div className="realm-head"><div className="realm-name"><span className="realm-icon">&#9678;</span><h2>Physical Realm</h2></div><span className="live-badge"><i/>{playing?'OBSERVATION':'CONNECTING'}</span></div><div className="video-stage">
 <video key={partIndex} ref={video} src={'/media/observation/'+observation.media[partIndex].file+'?v='+VIDEO_HASH.slice(0,12)} poster={'/research/rat7m-poster.png?v='+VIDEO_HASH.slice(0,12)} autoPlay muted playsInline onEnded={advanceVideo} disablePictureInPicture disableRemotePlayback controlsList="nodownload noplaybackrate noremoteplayback" tabIndex={-1} aria-label="Rat7M laboratory rat observation" onLoadedMetadata={alignVideo} onContextMenu={e=>e.preventDefault()} onPlaying={()=>{setPlaying(true);setVideoError('');}} onPause={()=>setPlaying(false)} onWaiting={()=>setPlaying(false)} onError={()=>{setPlaying(false);setVideoError('Observation source unavailable. Reload to reconnect.');}}/>
 <div className="scanlines"/><span className="corner tl"/><span className="corner tr"/><span className="corner bl"/><span className="corner br"/><div className="feed-top"><span className="feed-code">{observationSession.label}</span><time>{utc}</time></div><div className="feed-bottom"><span><i className={playing?'record-dot':'waiting-dot'}/>{videoError?'SOURCE OFFLINE':playing?'OBSERVING':'BUFFERING'}</span></div>{videoError&&<p className="feed-error" role="alert">{videoError}</p>}</div><div className="realm-footer"><span>Authentic laboratory footage</span><span>{clock(observation.duration_seconds)} / 30 FPS</span></div></article>
 <article className="realm"><div className="realm-head"><div className="realm-name"><Atom/><h2>Digital Realm</h2></div><div className="render-tabs"><button className={!wireframe?'active':''} onClick={()=>setWireframe(false)}>SHADED</button><button className={wireframe?'active':''} onClick={()=>setWireframe(true)}>WIRE</button><button className={matchCamera?'active':''} onClick={()=>setMatchCamera(v=>!v)} aria-pressed={matchCamera}>MATCH</button><button className={showMarkers?'active':''} onClick={()=>setShowMarkers(v=>!v)} aria-pressed={showMarkers}>MARKERS</button><button onClick={()=>setReset(n=>n+1)} aria-label="Reset rat camera">RESET</button></div></div><div className="digital-stage"><RatScene frame={frame} wireframe={wireframe} modelUrl="/models/rat.glb" resetKey={reset} motion3d={fullBody} torsoLength={motionManifest?.torso_length_m} showMarkers={showMarkers} calibration={calibration}/><span className="corner tl"/><span className="corner tr"/><span className="corner bl"/><span className="corner br"/><div className="feed-top"><span className="feed-code">SPECIMEN / {specimen?.name||'RAT-001'}</span><span className="model-status">{frame?.world?'3D MOTION / '+Object.values(frame.world).filter(Boolean).length+' MARKERS':frame?'2D MOTION SYNCHRONIZED':'TRACKING GAP'}</span></div><div className="feed-bottom"><span>{frame?.world?'MEASURED 3D / PAW TIPS & TAIL ESTIMATED':frame?'IMAGE-PLANE TRACKING':'NO MEASURED POSE AT THIS TIME'}</span><span>{calibration?'VIDEO CAMERA VIEW':'DRAG TO ORBIT / ZOOM'}</span></div></div><div className="realm-footer"><span>32-bone body and limb retargeting</span><span>ARTIST RIG / CC BY 4.0</span></div></article></section>
 <section className="telemetry-header" id="quantum"><div><p className="eyebrow">QUANTUM INSTRUMENTATION</p><h2>Inside the measurement.</h2></div><span className="source-chip">{experiment?'IBM HARDWARE / PROJECT RESULT':'AWAITING PROJECT HARDWARE RESULT'}</span></section><p className="dataset-note">{experiment?<>Completed IMMORTAL RAT experiment on <strong>{experiment.backend}</strong>. Charts are computed from its verified measurement record.</>:<>No completed IMMORTAL RAT telemetry experiment yet. Charts populate after a project hardware job completes.</>}</p><div className="ibm-connection-strip"><span><i className={ibmFresh?'mini-dot':'waiting-dot'}/>{ibmFresh?'IBM API CONNECTED':'IBM API / '+(ibmStatus?.state||'CHECKING')}</span><span>{ibmStatus?.message||'Keeping the last verified results while checking the connector.'}</span><time>{ibmStatus?.checked_at?'Checked '+new Date(ibmStatus.checked_at).toLocaleTimeString():''}</time></div>
 {loadError&&<div className="notice" role="alert">{loadError}<button onClick={verify}>Retry verification</button></div>}
 <section className="stat-grid" aria-label="Measured quantum statistics"><div className="stat-card"><div className="stat-label">HARDWARE SHOTS<span>&#9638;</span></div><strong>{experiment?number(shots):'--'}<small>/ 6 CIRCUITS</small></strong><div className="stat-foot">Hardware measurement outcomes</div></div><div className="stat-card"><div className="stat-label">CHSH PARAMETER<span>&#8767;</span></div><strong>{S===null?'--':S.toFixed(4)}<small>S</small></strong><div className="stat-foot">Classical bound 2.000 / ideal 2.828</div></div><div className="stat-card"><div className="stat-label">Z-BASIS AGREEMENT<span>&#9678;</span></div><strong>{agreement===null?'--':(agreement*100).toFixed(2)}<small>%</small></strong><div className="stat-foot">Equal outcomes / {experiment?number(experiment.same_basis_z.memory_q1q0.length):'--'} shots</div></div><div className="stat-card"><div className="stat-label">X-BASIS AGREEMENT<span>&#8900;</span></div><strong>{xAgreement===null?'--':(xAgreement*100).toFixed(2)}<small>%</small></strong><div className="stat-foot">Equal outcomes / {experiment?number(experiment.same_basis_x.memory_q1q0.length):'--'} shots</div></div></section>
 <section className="chart-grid-layout"><article className="panel outcome-panel"><Title label="PROBABILITY DISTRIBUTION" title="Measured outcomes" aside={<div className="segmented"><button className={basis==='z'?'active':''} onClick={()=>setBasis('z')}>Z BASIS</button><button className={basis==='x'?'active':''} onClick={()=>setBasis('x')}>X BASIS</button></div>}/><div className="histogram" role="img" aria-label={distribution?labels.map(l=>`${l}: ${distribution[l]||0} counts`).join(', '):'No measurement data'}>{labels.map((label,i)=><div className="bar-column" key={label}><span>{distribution?number(distribution[label]||0):'--'}</span><div className="bar-track"><div className={i===0||i===3?'bar primary':'bar secondary-bar'} style={{height:distribution?`${(distribution[label]||0)/selected!.memory_q1q0.length*180}%`:'0%'}}/></div><b>|{label}&#10217;</b></div>)}</div><div className="chart-caption"><span><i className="legend-square"/>SAME OUTCOME</span><span><i className="legend-square dim"/>MISMATCH / NOISE</span></div></article>
 <article className="panel correlation-panel"><Title label="CUMULATIVE CORRELATION" title="Signal through the noise" aside={<span className="chart-value">E<sub>ZZ</sub> {experiment?correlation(experiment.same_basis_z.memory_q1q0).toFixed(4):'--'}</span>}/>{experiment?<LineChart memory={experiment.same_basis_z.memory_q1q0}/>:<div className="empty-chart">No project measurements available yet.</div>}<p className="panel-note">Cumulative parity correlation from actual Z-basis shots. Shot index is not execution time. Noise and mismatches are retained.</p></article>
 <article className="panel chsh-panel"><Title label="BELL CORRELATION TEST" title="Beyond the classical bound" aside={<span className="outline-tag">CHSH</span>}/><div className="chsh-big">{S===null?'--':S.toFixed(5)}<span>MEASURED S</span></div><div className="chsh-scale"><div style={{width:S===null?'0%':`${S/3*100}%`}}/><i style={{left:`${2/3*100}%`}}/><i className="ideal-mark" style={{left:`${Math.sqrt(8)/3*100}%`}}/></div><div className="scale-labels"><span>0</span><span>2 / CLASSICAL</span><span>2.828 / IDEAL</span></div><div className="setting-values">{experiment?.chsh.settings.map((s,i)=><div key={s.circuit}><span>E{['(A0,B0)','(A0,B1)','(A1,B0)','(A1,B1)'][i]}</span><b>{correlation(s.memory_q1q0).toFixed(4)}</b></div>)}</div><p className="panel-note">An IBM two-qubit hardware demonstration. Not a loophole-free Bell test or evidence of quantum advantage.</p></article>
 <article className="panel circuit-panel"><Title label="STATE PREPARATION" title="Two qubits. One Bell pair." aside={<span className="outline-tag">H + CX</span>}/><Circuit/><div className="circuit-equation">|&#934;<sup>+</sup>&#10217; = (|00&#10217; + |11&#10217;) / &#8730;2</div><div className="circuit-steps"><span><b>H</b>Superposition</span><span><b>CX</b>Entanglement</span><span><b>M</b>Measurement</span></div><p className="panel-note">Z and X same-basis circuits plus four CHSH settings. 1,024 shots per setting on a physical IBM processor.</p></article></section>
 <section className="runtime-panel panel"><Title label="SPECIMEN COMPUTATION" title="Behavioral continuity" aside={<span className="outline-tag">{connected?'RUNTIME CONNECTED':'OBSERVATION ONLY'}</span>}/><div className="runtime-grid"><div><span className="runtime-label">BEHAVIOR MODEL</span><strong>{model?model.name:'Awaiting measured training data'}</strong><p>{model?'Validation metrics come from held-out footage.':'The rig follows published 3D body and limb markers. Independent behavior requires a trained model.'}</p></div><div><span className="runtime-label">HARDWARE STREAM</span><strong>{connected?`${data?.quantum_jobs.length||0} rat quantum jobs`:'Not connected'}</strong><p>Bell/CHSH measurements are never used as clone entropy; independent branches consume Hadamard measurement rows.</p></div><div><span className="runtime-label">CONTINUITY STATE</span><strong>{specimen?.pause_reason||'Computational representation'}</strong><p>No biological immortality or consciousness transfer is demonstrated.</p></div></div>{connected&&<div className="runtime-controls"><label>Specimen<select value={specimen?.id||''} onChange={e=>setSpecimenId(e.target.value)}>{data?.specimens.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label>{['mirror','learning','immortal'].map(mode=><button className="secondary" key={mode} onClick={()=>action(()=>request(`/api/specimens/${specimen.id}/mode`,{mode}))}>{mode.toUpperCase()}</button>)}<label>Branches<select value={cloneCount} onChange={e=>setCloneCount(Number(e.target.value))}>{[1,2,4,8,16].map(n=><option key={n} value={n}>{n}</option>)}</select></label><button className="secondary" onClick={()=>forkCohort('mirror')}>FORK MIRROR COHORT</button><button className="secondary" disabled={!specimen?.model_id||(data?.buffered_bits||0)<20*cloneCount} onClick={()=>forkCohort('immortal')}>FORK QUANTUM COHORT</button><button className="secondary" onClick={exportAudit}>EXPORT BRANCH AUDIT</button><button disabled={!data?.hardware_credentials_configured} onClick={()=>action(()=>request('/api/quantum/jobs',{kind:'hadamard',qubits:8,shots:1024}))}>REQUEST RAT HARDWARE BATCH</button></div>}</section>
 <section className="provenance panel" id="provenance"><Title label="TRACEABLE BY DESIGN" title="Every result has a record." aside={<span className="integrity-badge">&#9671; {integrity}</span>}/><div className="provenance-grid"><dl><div><dt>HARDWARE BACKEND</dt><dd>{experiment?.backend||'--'}</dd></div><div><dt>IBM JOB ID</dt><dd className="job-id">{experiment?.hardware_job_id||'--'}</dd></div><div><dt>DATA SOURCE</dt><dd>{experiment?'IMMORTAL RAT / verified hardware record':'Awaiting project experiment'}</dd></div><div><dt>RETRIEVED</dt><dd>{experiment?new Date(experiment.retrieved_at).toISOString().replace('T',' ').slice(0,19)+' UTC':'--'}</dd></div></dl><div className="record-details"><span className="runtime-label">EXPERIMENT SHA-256</span><code>{resultHash||'No project record yet'}</code><p>Verified in your browser against the pinned record hash. The hash establishes record integrity; it is not an independent IBM attestation.</p><div className="buttons">{experiment&&<><button onClick={downloadRaw}>DOWNLOAD RAW DATA</button><button className="secondary" onClick={verify}>VERIFY RECORD</button></>}<a className="text-link" href="https://quantum.cloud.ibm.com/workloads" target="_blank" rel="noreferrer">IBM WORKLOADS</a></div></div></div></section>
 <footer><div className="footer-brand">QUANTUM IMMORTAL RAT ($QRAT)<span>THE PERSISTENT OBJECT IS DATA.</span></div><div><a href="https://github.com/quantum-immortal-rat/Quantum-immortal-rat" target="_blank" rel="noreferrer">GitHub</a><a href="/docs/ASSETS.md" target="_blank" rel="noreferrer">Sources & licenses</a><a href="/docs/QUANTUM.md" target="_blank" rel="noreferrer">Methodology</a><a href="/downloads/immortal-rat-source.zip" download>Open source</a><button className="text-link" onClick={()=>setModal(true)}>Operator connection</button></div><span className="footer-status"><i className="mini-dot"/>HARDWARE-ONLY RUNTIME</span></footer>
 </main></div>{modal&&<div className="modal-backdrop" onClick={e=>{if(e.target===e.currentTarget)setModal(false);}}><section className="modal" role="dialog" aria-modal="true" aria-labelledby="connection-title"><button className="close-modal" onClick={()=>setModal(false)} aria-label="Close connection dialog">&#215;</button><p className="eyebrow">OPERATOR ACCESS</p><h2 id="connection-title">Connect the rat runtime.</h2><p>Connect to the FastAPI laboratory for specimen state, pose, clones and hardware jobs. IBM credentials stay server-side.</p><label>Backend URL<input value={apiUrl} placeholder="Empty for same origin" onChange={e=>setApiUrl(e.target.value)}/></label><label>Operator token<input type="password" autoComplete="off" value={token} onChange={e=>setToken(e.target.value)}/></label><p className="panel-note">The token stays in this tab's memory. IBM credentials remain on the server.</p><button onClick={connect}>CONNECT LABORATORY</button></section></div>}</div>;
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
