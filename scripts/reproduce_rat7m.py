"""Reproduce the continuous licensed recording; FFmpeg must be on PATH."""
import hashlib
import json
from pathlib import Path
import subprocess
import requests
ROOT=Path(__file__).resolve().parents[1]


def main():
    manifest=json.loads((ROOT/'models/rat7m-video-provenance.json').read_text())
    folder=ROOT/'.data/rat7m';folder.mkdir(parents=True,exist_ok=True)
    for segment in manifest['segments']:
        target=folder/segment['name']
        if not target.exists():
            response=requests.get(segment['download_url'],timeout=60);response.raise_for_status();target.write_bytes(response.content)
        if hashlib.md5(target.read_bytes()).hexdigest()!=segment['computed_md5']:raise RuntimeError('Source segment checksum mismatch')
    from prepare_long_observation import render_recording
    output, media = render_recording(manifest['segments'])
    with output.open('rb') as stream:
        digest=hashlib.file_digest(stream,'sha256').hexdigest()
    print('Output SHA-256:',digest)
    if digest != manifest['sha256']:
        raise ValueError('Reproduced video differs from the pinned manifest; review encoder/tool versions')
    output.replace(ROOT/'.data/rat7m-session.mp4')
    print('Reproduced corrected 30 Hz video and',len(media),'seekable playback parts.')


if __name__=='__main__':main()
