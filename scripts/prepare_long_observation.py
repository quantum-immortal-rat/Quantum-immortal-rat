"""Build a Rat7M program using the study's documented 30 Hz capture timing.

Source MP4s are marked 120 FPS although the original study documents 30 Hz.
Packet timestamps and durations are scaled by four without dropping frames.
The recording-day transition is retained in the public provenance/timeline.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import requests

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / '.data/rat7m'
CAPTURE_FPS = 30
ENCODED_FPS = 120
TIMING_SOURCE = 'https://pmc.ncbi.nlm.nih.gov/articles/PMC8530226/'


def file_digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def render_recording(segments):
    """Preserve all original H.264 frames and package seekable 10-minute parts."""
    (FOLDER/'long-concat.txt').write_text(''.join("file '" + s['name'] + "'\n" for s in segments))
    output = ROOT / '.data/rat7m-corrected-session.mp4'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0',
                    '-i', str(FOLDER/'long-concat.txt'), '-map', '0:v:0', '-c:v', 'copy',
                    '-bsf:v', 'setts=pts=4*PTS:dts=4*DTS:duration=4*DURATION,h264_metadata=tick_rate=60',
                    '-video_track_timescale', '120000', '-an', '-movflags', '+faststart', '-y', str(output)], check=True)
    folder = ROOT / '.data/rat7m-playback'
    folder.mkdir(exist_ok=True)
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', str(output), '-map', '0:v:0',
                    '-c:v', 'copy', '-f', 'segment', '-segment_time', '600', '-reset_timestamps', '1',
                    '-segment_format_options', 'movflags=+faststart', '-segment_list', str(folder/'parts.csv'),
                    '-segment_list_type', 'csv', '-y', str(folder/'arena-06-%03d.mp4')], check=True)
    media = []
    with (folder/'parts.csv').open(newline='') as source:
        for name, start, end in csv.reader(source):
            path = folder/Path(name).name
            media.append({'file': path.name, 'start_seconds': float(start),
                          'duration_seconds': float(end)-float(start),
                          'sha256': file_digest(path), 'bytes': path.stat().st_size})
    if any(p['bytes'] >= 100_000_000 for p in media):
        raise ValueError('Playback part exceeds the static file size budget')
    return output, media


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
            if a / b != ENCODED_FPS: raise ValueError('Unexpected source encoding frame rate')
            item['frames'] = int(info['nb_frames'])
            duration += item['frames'] / CAPTURE_FPS
        session.update(start_seconds=offset, duration_seconds=duration)
        offset += duration
    print(f'Correcting {offset:.2f} seconds to documented 30 Hz capture timing.', flush=True)
    output, media = render_recording(segments)
    digest = file_digest(output)
    duration = float(json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', str(output)]))['format']['duration'])
    if abs(duration-offset) > .1: raise ValueError('Output duration does not match sources')
    manifest = {'title': 'Rat7M Subject 5 / two-session long laboratory observation',
                'source_doi': sessions[0]['source_doi'], 'source_url': sessions[0]['source_url'],
                'license': 'CC BY 4.0', 'license_evidence': 'Versioned DataCite DOI rights metadata for both source recordings.',
                'attribution': 'Marshall, J. D.; Aldarondo, D.; Wang, W.; Olveczky, B. P.; Dunn, T. (2021). Rat 7M Videos Subject 5 - Days 1 and 2. Figshare. CC BY 4.0.',
                'camera': 6, 'feed_name': 'QRAT / ARENA-06', 'native_fps': CAPTURE_FPS, 'encoded_source_fps': ENCODED_FPS, 'output_fps': CAPTURE_FPS,
                'pose_sampling_fps': 10,
                'timing_source': TIMING_SOURCE, 'timestamp_scale': ENCODED_FPS / CAPTURE_FPS,
                'width': 1328, 'height': 1048, 'duration_seconds': duration, 'sha256': digest, 'bytes': output.stat().st_size,
                'modifications': '130 unique source chunks across two recording days in frame order. Source packet times and durations multiplied by four to match the original study\'s documented 30 Hz capture timing. Every H.264 frame retained at original resolution, no re-encoding. Seekable parts for delivery; no repeated source segments.',
                'prerecorded': True, 'scope': 'Two sessions of the same research subject, joined at the documented day boundary; not one uninterrupted experiment.',
                'sessions': sessions, 'segments': segments, 'media': media}
    prior = ROOT/'.data/rat7m-session.mp4'
    backup = ROOT/'.data/rat7m-s5-fast-session.mp4'
    if prior.exists() and not backup.exists(): prior.rename(backup)
    output.replace(prior)
    (ROOT/'models/rat7m-video-provenance.json').write_text(json.dumps(manifest, indent=2)+'\n')
    clock = json.loads((ROOT/'models/observatory.json').read_text())
    clock.update(duration=duration, video_sha256=digest)
    (ROOT/'models/observatory.json').write_text(json.dumps(clock, indent=2)+'\n')
    print(f'Prepared {duration:.2f}s / {digest}', flush=True)


if __name__ == '__main__':
    main()
