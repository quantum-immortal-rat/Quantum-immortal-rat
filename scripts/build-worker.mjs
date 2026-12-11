import {readFileSync,readdirSync,statSync,mkdirSync,writeFileSync} from 'node:fs';
import path from 'node:path';
const root=path.resolve(import.meta.dirname,'..'),dist=path.join(root,'dist');
const types={'.html':'text/html; charset=utf-8','.js':'application/javascript','.css':'text/css','.json':'application/json','.md':'text/plain; charset=utf-8','.png':'image/png','.jpg':'image/jpeg','.bin':'application/octet-stream','.glb':'model/gltf-binary'};
const assets={};
function add(dir){for(const name of readdirSync(dir)){const file=path.join(dir,name),relative=path.relative(dist,file).split(path.sep).join('/');if(relative.startsWith('server')||relative.startsWith('downloads')||relative.endsWith('.mp4'))continue;if(statSync(file).isDirectory())add(file);else assets['/'+relative]={data:readFileSync(file).toString('base64'),type:types[path.extname(file)]||'application/octet-stream'};}}
add(dist);mkdirSync(path.join(dist,'server'),{recursive:true});
const worker=readFileSync(path.join(root,'worker/index.js'),'utf8').replace('/* PUBLIC_ASSETS */ {}',JSON.stringify(assets));
writeFileSync(path.join(dist,'server/index.js'),worker);
console.log('Built hosted Worker with '+Object.keys(assets).length+' public assets; no credentials or private data.');
