import {mkdir,copyFile,readdir,readFile} from 'node:fs/promises';
import path from 'node:path';
const root=path.resolve(import.meta.dirname,'..');
for(const name of ['docs','provenance'])await mkdir(path.join(root,'frontend/public',name),{recursive:true});
for(const name of ['rat-provenance.json','research-video-provenance.json','rat7m-video-provenance.json'])await copyFile(path.join(root,'models',name),path.join(root,'frontend/public/provenance',name));
try{await copyFile(path.join(root,'README.md'),path.join(root,'frontend/public/docs/README.md'));}catch(e){if(e.code!=='ENOENT')throw e;}
try{for(const name of await readdir(path.join(root,'docs')))if(name.endsWith('.md')||name==='openapi.json')await copyFile(path.join(root,'docs',name),path.join(root,'frontend/public/docs',name));}catch(e){if(e.code!=='ENOENT')throw e;}
const locks=JSON.parse(await readFile(path.join(root,'package-lock.json'),'utf8'));
if(!locks.packages['frontend'])throw new Error('Workspace lock file is required');
console.log('Prepared public documentation and asset provenance. Credentials and private data are never copied.');
