"""Stage only public assets and the read-only IBM adapter for Vercel."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]


def main():
    target = ROOT / '.data/vercel-release'
    target.mkdir(parents=True, exist_ok=True)
    public = target / 'public'
    if public.exists():
        resolved=public.resolve()
        if not resolved.is_relative_to((ROOT/'.data').resolve()) or resolved.name!='public':
            raise ValueError('Refusing to replace a public directory outside the release workspace')
        shutil.rmtree(resolved)
    public.mkdir(exist_ok=True)
    # Explicit allowlist: no .env, local database, logs or publisher tokens.
    for name in ['index.html', 'favicon-qrat.png', 'assets', 'docs', 'downloads', 'models',
                 'provenance', 'research', 'quantum']:
        source = ROOT / 'dist' / name
        if source.is_dir():
            shutil.copytree(source, public / name, dirs_exist_ok=True)
        else:
            shutil.copy2(source, public / name)
    manifest = json.loads((ROOT / 'models/rat7m-video-provenance.json').read_text())
    video = ROOT / '.data/rat7m-session.mp4'
    with video.open('rb') as stream:
        video_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
    if video_hash != manifest['sha256']:
        raise ValueError('Video checksum mismatch')
    motion_path=ROOT/'frontend/public/research/motion3d/manifest.json'
    if motion_path.exists():
        motion=json.loads(motion_path.read_text())
        if motion['video_sha256']!=video_hash or motion['fps']!=30:
            raise ValueError('3D motion/video provenance mismatch')
        for part in motion['parts']:
            if Path(part['file']).name!=part['file']:
                raise ValueError('Unsafe 3D motion path')
            with (motion_path.parent/part['file']).open('rb') as stream:
                digest=hashlib.file_digest(stream,'sha256').hexdigest()
            if digest!=part['sha256']:
                raise ValueError('3D motion checksum mismatch')
    (public / 'media').mkdir(exist_ok=True)
    if manifest.get('media'):
        (public/'media/observation').mkdir(exist_ok=True)
        for part in manifest['media']:
            if Path(part['file']).name != part['file']:
                raise ValueError('Unsafe playback part path')
            source = ROOT/'.data/rat7m-playback'/part['file']
            with source.open('rb') as stream:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
            if digest != part['sha256']:
                raise ValueError('Playback part checksum mismatch')
            shutil.copy2(source, public/'media/observation'/part['file'])
    else:
        shutil.copy2(video, public / 'media/rat-session.mp4')
    for name in ['api', 'vercel.json', 'requirements.txt']:
        source = ROOT / 'deploy/vercel' / name
        if source.is_dir():
            shutil.copytree(source, target / name, dirs_exist_ok=True)
        else:
            shutil.copy2(source, target / name)
    (target / 'quantum').mkdir(exist_ok=True)
    (target / 'config').mkdir(exist_ok=True)
    shutil.copy2(ROOT / 'models/observatory.json', target / 'config/observatory.json')
    from quantum.telemetry_record import validate_record
    record=validate_record(json.loads((ROOT/'frontend/public/quantum/latest.json').read_text(encoding='utf-8')))
    (target/'config/telemetry-latest.json').write_text(json.dumps(record,separators=(',',':')),encoding='utf-8')
    for name in ['__init__.py', 'telemetry_record.py']:
        shutil.copy2(ROOT / 'quantum' / name, target / 'quantum' / name)
    (target / '.python-version').write_text('3.12\n')
    (target / '.vercelignore').write_text('.env\n.env.*\n__pycache__/\n**/__pycache__/\n*.pyc\n')
    print('Prepared secret-free Vercel release at', target)


if __name__ == '__main__':
    main()
