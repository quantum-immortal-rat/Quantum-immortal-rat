"""Build an hour-long Rat7M program from two original Subject 5 sessions.

Source segments stay in frame order at native speed. No segment is repeated.
The recording-day transition is retained in the public provenance/timeline.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import requests

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / '.data/rat7m'


def download(item):
    target = FOLDER / item['name']
    if not target.exists() or hashlib.md5(target.read_bytes()).hexdigest() != item['computed_md5']:
        response = requests.get(item['download_url'], timeout=120)
        response.raise_for_status()
        if hashlib.md5(response.content).hexdigest() != item['computed_md5']:
            raise ValueError('Source checksum mismatch: ' + item['name'])
        target.write_bytes(response.content)
    return target


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    sessions, segments = [], []
    for article, day, mocap_id, mocap_md5 in [
        (13770565, 1, 26379277, 'eb1570de8ed1fb96156a5a6f44c0eb44'),
        (13769833, 2, 26379280, '70c9961be463f4800456bc277d161c91'),
    ]:
        response = requests.get(f'https://api.figshare.com/v2/articles/{article}/versions/1', timeout=60)
        response.raise_for_status()
        rights_response = requests.get(f'https://api.datacite.org/dois/10.6084/m9.figshare.{article}.v1', timeout=60)
        rights_response.raise_for_status()
        rights = rights_response.json()['data']['attributes']['rightsList']
        if not any(r.get('rightsIdentifier') == 'cc-by-4.0' for r in rights):
            raise ValueError('Expected verified CC BY 4.0 license')
        files = sorted((f for f in response.json()['files'] if 'camera6-' in f['name']),
                       key=lambda f: int(f['name'].rsplit('-', 1)[1].split('.')[0]))
        if not files or [int(f['name'].rsplit('-', 1)[1].split('.')[0]) for f in files] != list(range(0, len(files)*3500, 3500)):
            raise ValueError('Missing source frames')
        session = {'subject': 5, 'day': day, 'camera': 6, 'label': f'QRAT / ARENA-06 / SESSION {day:02}',
                   'source_doi': f'10.6084/m9.figshare.{article}.v1',
                   'source_url': f'https://figshare.com/articles/dataset/{article}/1', 'rights': rights,
                   'mocap': {'name': f'mocap-s5-d{day}.mat', 'download_url': f'https://ndownloader.figshare.com/files/{mocap_id}', 'computed_md5': mocap_md5},
                   'first_segment': len(segments), 'segment_count': len(files)}
        sessions.append(session)
        segments.extend({k: f[k] for k in ['name', 'download_url', 'size', 'computed_md5']} for f in files)
    print(f'Downloading/verifying {len(segments)} unique source segments.', flush=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for i, _ in enumerate(pool.map(download, segments), 1):
            if i % 20 == 0: print(f'Verified {i}/{len(segments)} segments', flush=True)
    offset = 0
    for session in sessions:
        selected = segments[session['first_segment']:session['first_segment'] + session['segment_count']]
        duration = 0
        for item in selected:
            info = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'stream=nb_frames,r_frame_rate', '-of', 'json', str(FOLDER/item['name'])]))['streams'][0]
            a, b = map(int, info['r_frame_rate'].split('/'))
            if a / b != 120: raise ValueError('Unexpected source frame rate')
            duration += int(info['nb_frames']) / 120
        session.update(start_seconds=offset, duration_seconds=duration)
        offset += duration
    (FOLDER/'long-concat.txt').write_text(''.join("file '" + s['name'] + "'\n" for s in segments))
    output = ROOT / '.data/rat7m-long-session.mp4'
    print(f'Encoding {offset:.2f} seconds at original speed.', flush=True)
    with (ROOT/'.data/long-video-encode.log').open('w') as log:
        subprocess.run(['ffmpeg', '-hide_banner', '-f', 'concat', '-safe', '0', '-i', str(FOLDER/'long-concat.txt'),
                        '-vf', 'fps=30,scale=768:-2', '-c:v', 'libx264', '-threads', '6', '-preset', 'veryfast', '-crf', '24',
                        '-pix_fmt', 'yuv420p', '-an', '-movflags', '+faststart', '-y', str(output)], stdout=log, stderr=log, check=True)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    duration = float(json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', str(output)]))['format']['duration'])
    if abs(duration-offset) > .1: raise ValueError('Output duration does not match sources')
    manifest = {'title': 'Rat7M Subject 5 / two-session long laboratory observation',
                'source_doi': sessions[0]['source_doi'], 'source_url': sessions[0]['source_url'],
                'license': 'CC BY 4.0', 'license_evidence': 'Versioned DataCite DOI rights metadata for both source recordings.',
                'attribution': 'Marshall, J. D.; Aldarondo, D.; Wang, W.; Olveczky, B. P.; Dunn, T. (2021). Rat 7M Videos Subject 5 - Days 1 and 2. Figshare. CC BY 4.0.',
                'camera': 6, 'feed_name': 'QRAT / ARENA-06', 'native_fps': 120, 'output_fps': 30,
                'width': 768, 'height': 606, 'duration_seconds': duration, 'sha256': digest, 'bytes': output.stat().st_size,
                'modifications': '130 consecutive source chunks across two recording days, each day in original frame order. Native temporal rate; no repeated or slowed segment. H.264 768x606 at 30 fps, no audio.',
                'prerecorded': True, 'scope': 'Two sessions of the same research subject, joined at the documented day boundary; not one uninterrupted experiment.',
                'sessions': sessions, 'segments': segments}
    prior = ROOT/'.data/rat7m-session.mp4'
    backup = ROOT/'.data/rat7m-s4-d1-session.mp4'
    if prior.exists() and not backup.exists(): prior.rename(backup)
    output.replace(prior)
    (ROOT/'models/rat7m-video-provenance.json').write_text(json.dumps(manifest, indent=2)+'\n')
    clock = json.loads((ROOT/'models/observatory.json').read_text())
    clock.update(duration=duration, video_sha256=digest)
    (ROOT/'models/observatory.json').write_text(json.dumps(clock, indent=2)+'\n')
    print(f'Prepared {duration:.2f}s / {digest}', flush=True)


if __name__ == '__main__':
    main()
