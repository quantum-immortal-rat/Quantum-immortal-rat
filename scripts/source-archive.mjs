// Public release export: explicit source allowlist, no local settings or data.
import {readFileSync,readdirSync,statSync,mkdirSync,writeFileSync} from 'node:fs';
import path from 'node:path';
import {zipSync} from 'fflate';
const root=path.resolve(import.meta.dirname,'..');
const folders=['frontend','backend','quantum','vision','behavior','models','verification','tests','docs','scripts','deploy','worker','.github'];
const files=['README.md','LICENSE','CONTRIBUTING.md','SECURITY.md','CITATION.cff','.gitattributes','Start-ImmortalRat.cmd','.env.example','.gitignore','.dockerignore','Dockerfile','docker-compose.yml','pyproject.toml','requirements.lock','package.json','package-lock.json','alembic.ini'];
const excluded=new Set(['node_modules','__pycache__','.pytest_cache','.venv','.data','.tools']);
const entries={};
function add(relative){
 const name=relative.split(path.sep).join('/');
 if(name.split('/').some(p=>excluded.has(p)))return;
 const source=path.join(root,relative);
 if(statSync(source).isDirectory()){for(const child of readdirSync(source).sort())add(path.join(relative,child));return;}
 if(path.basename(name)==='.env'||/\.(pt|pth|log)$/.test(name))throw new Error('Private file encountered in public export');
 entries['immortal-rat/'+name]=[new Uint8Array(readFileSync(source)),{mtime:new Date('2026-01-01T00:00:00Z')}];
}
for(const name of [...files,...folders])add(name);
mkdirSync(path.join(root,'dist/downloads'),{recursive:true});
writeFileSync(path.join(root,'dist/downloads/immortal-rat-source.zip'),zipSync(entries,{level:6}));
console.log(`Created public source ZIP (${Object.keys(entries).length} files); private data and credentials excluded.`);
