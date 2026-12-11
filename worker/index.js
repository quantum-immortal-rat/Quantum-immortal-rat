// Owner-private hosted reader. IBM credentials stay on the local server.
// The deployment builder replaces this placeholder with public asset bytes.
const ASSETS = /* PUBLIC_ASSETS */ {};
export function validateExperiment(e) {
  if (!e || e.mode!=='ibm_quantum_hardware' || !e.hardware_job_id || !e.backend || !e.retrieved_at) throw new Error('Invalid hardware provenance');
  const settings=[e.same_basis_z,e.same_basis_x,...(e.chsh?.settings||[])];
  if(settings.length!==6)throw new Error('Six settings required');
  for(const s of settings){
    if(!Array.isArray(s?.memory_q1q0)||s.memory_q1q0.length<128||s.memory_q1q0.length>8192)throw new Error('Invalid shot count');
    const counts={};for(const bit of s.memory_q1q0){if(!/^[01]{2}$/.test(bit))throw new Error('Invalid outcome');counts[bit]=(counts[bit]||0)+1;}
    for(const bit of new Set([...Object.keys(counts),...Object.keys(s.counts_q1q0||{})]))if((counts[bit]||0)!==(s.counts_q1q0?.[bit]||0))throw new Error('Count mismatch');
  }
  return e;
}
function json(value,status=200){return Response.json(value,{status,headers:{'Cache-Control':'no-store'}});}
async function objectResponse(request,bucket,key){
  if(!bucket)return new Response('Media storage unavailable',{status:503});
  const object=await bucket.get(key,{range:request.headers});
  if(!object)return new Response('Media is being prepared',{status:503});
  const headers=new Headers({'Content-Type':key.endsWith('.mp4')?'video/mp4':'application/zip','Accept-Ranges':'bytes','Cache-Control':'private, max-age=3600'});
  if(object.range){const {offset,length}=object.range;headers.set('Content-Range',`bytes ${offset}-${offset+length-1}/${object.size}`);headers.set('Content-Length',String(length));}
  else headers.set('Content-Length',String(object.size));
  return new Response(request.method==='HEAD'?null:object.body,{status:object.range?206:200,headers});
}
export default {async fetch(request,env){
  const path=new URL(request.url).pathname;
  if(path==='/api/update'&&request.method==='POST'){
    if(!env.UPDATE_TOKEN||request.headers.get('Authorization')!=='Bearer '+env.UPDATE_TOKEN)return json({error:'Unauthorized'},401);
    try{
      if(Number(request.headers.get('Content-Length')||0)>2e6)return json({error:'Too large'},413);
      const data=await request.json();
      if(data.experiment){
        validateExperiment(data.experiment);
        if(typeof data.raw!=='string')throw new Error('Raw record required');
        const parsed=validateExperiment(JSON.parse(data.raw));
        const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(data.raw));
        const hash=[...new Uint8Array(digest)].map(v=>v.toString(16).padStart(2,'0')).join('');
        if(hash!==data.hash)throw new Error('Integrity mismatch');
        await env.BUCKET.put('dashboard-latest.json',JSON.stringify({experiment:parsed,raw:data.raw,hash,source:'immortal-rat-hardware'}));
      }
      const s=data.status||{};const status={connected:s.connected===true,state:String(s.state||'unknown').slice(0,80),checked_at:s.checked_at||null,job_id:s.job_id||null,message:String(s.message||'').slice(0,300)};
      await env.BUCKET.put('dashboard-status.json',JSON.stringify(status));return json({saved:true});
    }catch{return json({error:'Invalid telemetry; last good result retained'},422);}
  }
  if(path==='/api/provision/media'&&request.method==='PUT'){
    if(!env.UPDATE_TOKEN||request.headers.get('Authorization')!=='Bearer '+env.UPDATE_TOKEN)return json({error:'Unauthorized'},401);
    const key=new URL(request.url).searchParams.get('key');
    if(!['rat7m-session.mp4','immortal-rat-source.zip'].includes(key))return json({error:'Unknown asset'},422);
    await env.BUCKET.put(key,request.body);return json({saved:true});
  }
  if(path==='/api/telemetry'){
    const read=async key=>{const o=await env.BUCKET?.get(key);return o?o.json():null;};
    const [latest,status]=await Promise.all([read('dashboard-latest.json'),read('dashboard-status.json')]);
    return json({latest,status:status||{connected:false,state:'credentials-required',message:'IBM API key required in the local setup window'}});
  }
  if(path==='/api/telemetry/raw'){
    const object=await env.BUCKET?.get('dashboard-latest.json');if(!object)return json({error:'No completed rat telemetry yet'},404);
    const data=await object.json();return new Response(data.raw,{headers:{'Content-Type':'application/json','Cache-Control':'no-store','X-Content-SHA256':data.hash}});
  }
  if(path==='/media/rat-session.mp4')return objectResponse(request,env.BUCKET,'rat7m-session.mp4');
  if(path==='/downloads/immortal-rat-source.zip')return objectResponse(request,env.BUCKET,'immortal-rat-source.zip');
  if(request.method!=='GET'&&request.method!=='HEAD')return new Response('Not found',{status:404});
  const asset=ASSETS[path==='/'?'/index.html':path];
  if(!asset)return new Response('Not found',{status:404});
  const bytes=Uint8Array.from(atob(asset.data),c=>c.charCodeAt(0));
  return new Response(request.method==='HEAD'?null:bytes,{headers:{'Content-Type':asset.type,'Cache-Control':path.startsWith('/assets/')?'public, max-age=31536000, immutable':'no-cache'}});
}};
