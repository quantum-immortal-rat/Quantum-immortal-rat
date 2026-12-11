import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import worker from './index.js';
const experiment=JSON.parse(readFileSync(new URL('../tests/fixtures/telemetry.json',import.meta.url),'utf8'));
class Bucket{
 constructor(){this.values=new Map();}
 async put(key,value){this.values.set(key,String(value));}
 async get(key){const value=this.values.get(key);return value===undefined?null:{json:async()=>JSON.parse(value)};}
}
const request=body=>new Request('https://test.invalid/api/update',{method:'POST',headers:{Authorization:'Bearer test-only-token','Content-Type':'application/json'},body:JSON.stringify(body)});
test('rejects unauthorized writes and retains last-good data on later failure',async()=>{
 const env={UPDATE_TOKEN:'test-only-token',BUCKET:new Bucket()};
 assert.equal((await worker.fetch(new Request('https://test.invalid/api/update',{method:'POST',body:'{}'}),env)).status,401);
 const raw=JSON.stringify(experiment),hash=createHash('sha256').update(raw).digest('hex');
 assert.equal((await worker.fetch(request({experiment,raw,hash,status:{connected:true,state:'connected'}}),env)).status,200);
 assert.equal((await worker.fetch(request({status:{connected:false,state:'network-error'}}),env)).status,200);
 let result=await (await worker.fetch(new Request('https://test.invalid/api/telemetry'),env)).json();
 assert.equal(result.latest.experiment.hardware_job_id,experiment.hardware_job_id);assert.equal(result.status.connected,false);
 const bad=structuredClone(experiment);bad.same_basis_z.counts_q1q0['00']++;
 assert.equal((await worker.fetch(request({experiment:bad,raw:JSON.stringify(bad),hash}),env)).status,422);
 result=await (await worker.fetch(new Request('https://test.invalid/api/telemetry'),env)).json();
 assert.equal(result.latest.hash,hash);
 assert.equal(await (await worker.fetch(new Request('https://test.invalid/api/telemetry/raw'),env)).text(),raw);
});
