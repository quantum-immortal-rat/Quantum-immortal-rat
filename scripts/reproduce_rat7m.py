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
    (folder/'concat.txt').write_text(''.join("file '"+s['name']+"'\n" for s in manifest['segments']))
    output=ROOT/'.data/rat7m-session.mp4'
    subprocess.run(['ffmpeg','-f','concat','-safe','0','-i',str(folder/'concat.txt'),'-vf','fps=30,scale=768:-2','-c:v','libx264','-preset','veryfast','-crf','24','-pix_fmt','yuv420p','-an','-movflags','+faststart','-y',str(output)],check=True)
    print('Output SHA-256:',hashlib.sha256(output.read_bytes()).hexdigest())
    print('Encoder versions can change file bytes; review and update provenance if necessary.')


if __name__=='__main__':main()
