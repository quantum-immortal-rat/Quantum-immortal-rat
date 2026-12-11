import {describe,it,expect} from 'vitest';
import raw from '../../tests/fixtures/telemetry.json?raw';
import {counts,correlation,convergence,chshValue,ReferenceExperiment} from './telemetry';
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
