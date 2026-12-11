import {describe,it,expect} from 'vitest';
import {PerspectiveCamera,Vector3} from 'three';
import {matchVideoCamera} from './camera3d';
import fixture from '../../tests/fixtures/rat7m-3d-poses.json';
describe('calibrated video view',()=>{
 it('projects the original 3D markers to the same image coordinates, with letterboxing',()=>{
  const c=fixture.camera,camera=new PerspectiveCamera();const width=800,height=500;
  matchVideoCamera(camera,c,width,height);
  const scale=Math.min(width/c.width,height/c.height),padX=(width-c.width*scale)/2,padY=(height-c.height*scale)/2;
  for(const f of fixture.frames)for(const p of Object.values(f.world)){
   const source=[p.x*1000,-p.z*1000,p.y*1000];
   const xyz=[0,1,2].map(j=>source.reduce((sum,v,i)=>sum+v*c.rotation[i][j],c.translation_mm[j]));
   const x=(c.intrinsic[0][0]*xyz[0]/xyz[2]+c.intrinsic[1][0]*xyz[1]/xyz[2]+c.intrinsic[2][0])*scale+padX;
   const y=(c.intrinsic[1][1]*xyz[1]/xyz[2]+c.intrinsic[2][1])*scale+padY;
   const screen=new Vector3(p.x,p.y,p.z).project(camera);
   expect((screen.x+1)*width/2).toBeCloseTo(x,6);
   expect((1-screen.y)*height/2).toBeCloseTo(y,6);
  }
 });
});
