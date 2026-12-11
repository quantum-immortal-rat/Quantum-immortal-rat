"""Make a public source ZIP from an explicit allowlist; no .env/.data/credentials."""
from pathlib import Path
import zipfile
root=Path(__file__).resolve().parents[1]
out=root/'dist/downloads';out.mkdir(parents=True,exist_ok=True)
folders=['frontend','backend','quantum','vision','behavior','models','verification','tests','docs','scripts','deploy','worker','.github']
files=['README.md','LICENSE','CONTRIBUTING.md','SECURITY.md','CITATION.cff','.gitattributes','Start-ImmortalRat.cmd','.env.example','.gitignore','.dockerignore','Dockerfile','docker-compose.yml','pyproject.toml','requirements.lock','package.json','package-lock.json','alembic.ini']
excluded={'node_modules','__pycache__','.pytest_cache','.venv','.data','.tools'}
with zipfile.ZipFile(out/'immortal-rat-source.zip','w',zipfile.ZIP_DEFLATED) as archive:
    for name in files:
        p=root/name
        if p.exists():archive.write(p,'immortal-rat/'+name)
    for folder in folders:
        for p in (root/folder).rglob('*'):
            if p.is_file() and not set(p.relative_to(root).parts)&excluded:
                assert p.name!='.env' and not p.name.endswith(('.pt','.pth'))
                archive.write(p,'immortal-rat/'+p.relative_to(root).as_posix())
print('Public source ZIP created without credentials, user uploads, checkpoints, dependency folders or private local data.')
