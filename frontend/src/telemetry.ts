export type Setting={circuit:string;counts_q1q0:Record<string,number>;memory_q1q0:string[]};
export type ReferenceExperiment={backend:string;hardware_job_id:string;retrieved_at:string;same_basis_z:Setting;same_basis_x:Setting;chsh:{settings:Setting[]}};
export type HardwareRecord={experiment:ReferenceExperiment;raw:string;hash:string};
export function decodeRecord(value:unknown):HardwareRecord{
 const r=value as HardwareRecord;
 if(typeof r?.raw!=='string'||typeof r.hash!=='string'||!/^[a-f0-9]{64}$/.test(r.hash))throw new Error('Invalid hardware record envelope');
 const e=JSON.parse(r.raw);
 if(e.mode!=='ibm_quantum_hardware'||e.project_id!=='quantum-immortal-rat'||!e.hardware_job_id||!e.backend)throw new Error('QRAT hardware provenance required');
 for(const s of [e.same_basis_z,e.same_basis_x,...(e.chsh?.settings||[])])counts(s);
 chshValue(e);
 return {experiment:e,raw:r.raw,hash:r.hash};
}
export async function verifyRecord(value:unknown){
 const r=decodeRecord(value);const bytes=new TextEncoder().encode(r.raw);
 const digest=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');
 if(digest!==r.hash)throw new Error('Hardware record hash mismatch');
 return r;
}
export function recordTime(r:HardwareRecord){
 const e=r.experiment as ReferenceExperiment&{metrics?:{timestamps?:{finished?:string}}};
 return Date.parse(e.metrics?.timestamps?.finished||e.retrieved_at)||0;
}
export function basisAgreement(setting:Setting){const d=counts(setting);return ((d['00']||0)+(d['11']||0))/setting.memory_q1q0.length;}
export function counts(setting:Setting){
 const result:Record<string,number>={};
 if(!setting.memory_q1q0.length)throw new Error('Empty hardware measurement record');
 for(const bit of setting.memory_q1q0){if(!/^[01]{2}$/.test(bit))throw new Error('Invalid two-qubit outcome');result[bit]=(result[bit]||0)+1;}
 const keys=new Set([...Object.keys(result),...Object.keys(setting.counts_q1q0)]);
 for(const key of keys)if((result[key]||0)!==(setting.counts_q1q0[key]||0))throw new Error('Hardware counts differ from shot memory');
 return result;
}
export function correlation(memory:string[]){return memory.length?memory.reduce((n,b)=>n+(b[0]===b[1]?1:-1),0)/memory.length:0;}
export function chshValue(experiment:ReferenceExperiment){const v=experiment.chsh.settings.map(s=>correlation(s.memory_q1q0));if(v.length!==4)throw new Error('Four CHSH settings required');return Math.abs(v[0]+v[1]+v[2]-v[3]);}
export function convergence(memory:string[],stride=8){let sum=0;const values:{x:number;y:number}[]=[];memory.forEach((b,i)=>{sum+=b[0]===b[1]?1:-1;if((i+1)%stride===0||i===memory.length-1)values.push({x:i+1,y:sum/(i+1)});});return values;}
