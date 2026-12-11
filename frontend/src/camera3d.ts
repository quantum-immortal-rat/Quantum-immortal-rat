import {Matrix4,PerspectiveCamera} from 'three';
export type CameraCalibration={day:number;start_seconds:number;duration_seconds:number;width:number;height:number;intrinsic:number[][];rotation:number[][];translation_mm:number[]};
/** Match the original calibrated camera, with contain-style letterboxing.
 * MATLAB row-vector world->camera extrinsics are converted to Three's Y-up,
 * negative-Z-forward convention. Lens distortion stays in the original video.
 */
export function matchVideoCamera(camera:PerspectiveCamera,c:CameraCalibration,width:number,height:number){
 const r=c.rotation,t=c.translation_mm;
 const view=new Matrix4().set(r[0][0],r[2][0],-r[1][0],t[0]/1000,
  -r[0][1],-r[2][1],r[1][1],-t[1]/1000,
  -r[0][2],-r[2][2],r[1][2],-t[2]/1000,
  0,0,0,1);
 camera.matrixWorld.copy(view).invert();camera.matrixWorld.decompose(camera.position,camera.quaternion,camera.scale);camera.updateMatrixWorld(true);
 const scale=Math.min(width/c.width,height/c.height),padX=(width-c.width*scale)/2,padY=(height-c.height*scale)/2;
 const k=c.intrinsic,near=.001,far=20;
 camera.near=near;camera.far=far;
 camera.projectionMatrix.set(2*k[0][0]*scale/width,-2*k[1][0]*scale/width,1-2*(k[2][0]*scale+padX)/width,0,
  0,2*k[1][1]*scale/height,2*(k[2][1]*scale+padY)/height-1,0,
  0,0,-(far+near)/(far-near),-2*far*near/(far-near),
  0,0,-1,0);
 camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
}
