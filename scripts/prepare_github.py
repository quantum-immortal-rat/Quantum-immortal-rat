"""Export a clean repository tree without local data or historical credentials."""
from pathlib import Path, PurePosixPath
import zipfile

ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'.data/github-release/quantum-immortal-rat'
DEST.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(ROOT/'dist/downloads/immortal-rat-source.zip') as archive:
    for entry in archive.infolist():
        parts=PurePosixPath(entry.filename).parts
        if not parts or parts[0]!='immortal-rat' or '..' in parts:
            raise ValueError('Unexpected archive path')
        relative=Path(*parts[1:])
        target=(DEST/relative).resolve()
        if not target.is_relative_to(DEST.resolve()):
            raise ValueError('Repository export escaped target directory')
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(archive.read(entry))
print('Prepared public repository source:',DEST)
