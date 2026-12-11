import {describe,it,expect} from 'vitest';
import raw from '../../tests/fixtures/telemetry.json?raw';
import saved from '../public/quantum/latest.json?raw';
import {counts,correlation,convergence,chshValue,verifyRecord,basisAgreement,ReferenceExperiment} from './telemetry';
const experiment=JSON.parse(raw) as ReferenceExperiment;
describe('synthetic telemetry contract (never a displayed experiment)',()=>{
 it('checks shot/count consistency for every setting',()=>{
  for(const s of [experiment.same_basis_z,experiment.same_basis_x,...experiment.chsh.settings])expect(counts(s)).toEqual(s.counts_q1q0);
 });
 it('calculates correlation and the final cumulative value',()=>{
  expect(correlation(experiment.same_basis_z.memory_q1q0)).toBe(1);
  expect(chshValue(experiment)).toBe(4); // Deliberately synthetic, not a physical claim.
  expect(convergence(experiment.same_basis_z.memory_q1q0).at(-1)).toEqual({x:128,y:1});
 });
 it('rejects inconsistent recorded counts',()=>{
  const bad=structuredClone(experiment.same_basis_z);bad.counts_q1q0['00']++;
  expect(()=>counts(bad)).toThrow();
 });
});
describe('saved QRAT hardware record',()=>{
 it('boots with complete verified measurements without a network request',async()=>{
  const record=await verifyRecord(JSON.parse(saved));
  expect(record.experiment.hardware_job_id).toBe('dce2bq5orb1c738t8q20');
  expect(record.experiment.same_basis_z.memory_q1q0).toHaveLength(1024);
  expect(basisAgreement(record.experiment.same_basis_z)).toBe(0.978515625);
  expect(basisAgreement(record.experiment.same_basis_x)).toBe(0.9814453125);
 });
 it('rejects cache tampering and unrelated project provenance',async()=>{
  const record=JSON.parse(saved);record.hash='0'.repeat(64);
  await expect(verifyRecord(record)).rejects.toThrow('hash mismatch');
  const other=JSON.parse(saved);const e=JSON.parse(other.raw);e.project_id='unrelated';other.raw=JSON.stringify(e);
  await expect(verifyRecord(other)).rejects.toThrow('QRAT hardware provenance');
 });
});
