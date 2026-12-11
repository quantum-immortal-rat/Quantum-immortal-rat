"""Project matching published Camera6 mocap onto the curated recording.

No tracker or invented gait is used. The published labels cover only part of
the recording; missing markers and uncovered time remain missing.
"""
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
import requests
from scipy.io import loadmat

ROOT = Path(__file__).resolve().parents[1]
URL = 'https://ndownloader.figshare.com/files/26379283'
MD5 = '75edbcad6b96506c9d587841dfb602b7'
MAPPING = {'HeadF': 'head', 'SpineF': 'spine_front',
           'SpineM': 'spine_mid', 'SpineL': 'spine_rear'}


def project(points, camera):
    """MATLAB uses row-vector extrinsics and a transposed intrinsic matrix."""
    xyz = points @ camera['rotationMatrix'] + camera['translationVector']
    xy = xyz[:, :2] / xyz[:, 2:]
    r2 = (xy ** 2).sum(axis=1)
    k1, k2 = camera['RadialDistortion']
    p1, p2 = camera['TangentialDistortion']
    x, y = xy[:, 0].copy(), xy[:, 1].copy()
    xy *= (1 + k1 * r2 + k2 * r2 ** 2)[:, None]
    xy[:, 0] += 2 * p1 * x * y + p2 * (r2 + 2 * x ** 2)
    xy[:, 1] += p1 * (r2 + 2 * y ** 2) + 2 * p2 * x * y
    pixels = np.c_[xy, np.ones(len(xy))] @ camera['IntrinsicMatrix']
    pixels[xyz[:, 2] <= 0] = np.nan
    return pixels[:, :2]


def main():
    manifest = json.loads((ROOT / 'models/rat7m-video-provenance.json').read_text())
    video = ROOT / '.data/rat7m-session.mp4'
    with video.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != manifest['sha256']:
        raise ValueError('Curated video checksum mismatch')
    sessions = manifest.get('sessions', [{'day': 1, 'camera': 6, 'start_seconds': 0,
        'duration_seconds': manifest['duration_seconds'], 'first_segment': 0,
        'mocap': {'name': 'mocap-s4-d1.mat', 'download_url': URL, 'computed_md5': MD5}}])
    frames, sources = [], []
    for session in sessions:
        meta = session['mocap']
        source = ROOT / '.data/rat7m' / meta['name']
        source.parent.mkdir(parents=True, exist_ok=True)
        if not source.exists():
            response = requests.get(meta['download_url'], timeout=120)
            response.raise_for_status()
            source.write_bytes(response.content)
        if hashlib.md5(source.read_bytes()).hexdigest() != meta['computed_md5']:
            raise ValueError('Published mocap checksum mismatch')
        sources.append(meta)
        data = loadmat(source, simplify_cells=True)
        camera = data['cameras']['Camera' + str(session['camera'])]
        native = ROOT / '.data/rat7m' / manifest['segments'][session['first_segment']]['name']
        capture = cv2.VideoCapture(str(native))
        width, height = capture.get(cv2.CAP_PROP_FRAME_WIDTH), capture.get(cv2.CAP_PROP_FRAME_HEIGHT)
        capture.release()
        if width <= 0 or height <= 0:
            raise ValueError('Native camera segment is required to normalize calibration')
        projected = {target: project(data['mocap'][name], camera) / [width, height]
                     for name, target in MAPPING.items()}
        last_bucket = -1
        first = len(frames)
        for i, native_frame in enumerate(camera['frame']):
            local_time = float(native_frame) / manifest['native_fps']
            if not np.isfinite(local_time) or local_time <= 0 or local_time >= session['duration_seconds']:
                continue
            time = session['start_seconds'] + local_time
            bucket = int(time * manifest.get('pose_sampling_fps', 10))
            if bucket <= last_bucket:
                continue
            last_bucket = bucket
            landmarks = {}
            for name, points in projected.items():
                x, y = points[i]
                landmarks[name] = ({'x': round(float(x), 6), 'y': round(float(y), 6),
                                    'confidence': 1} if np.isfinite([x, y]).all()
                                   and 0 <= x <= 1 and 0 <= y <= 1 else None)
            frames.append({'time': round(time, 6), 'landmarks': landmarks})
        # An explicit empty frame prevents interpolation across recording days.
        if first and frames[first]['time'] - frames[first-1]['time'] < .25:
            frames.insert(first, {'time': round(session['start_seconds'], 6),
                                 'landmarks': {name: None for name in MAPPING.values()}})
        print(f"Day {session['day']}: {len(frames)-first} measured frames", flush=True)
    pose = {'schema': 'immortal.pose/v1', 'coordinate_system': 'normalized_image',
            'depth_source': 'not-measured', 'provenance': {
                'method': 'Published Rat7M motion capture projected through Camera6 calibration',
                'video_sha256': manifest['sha256'],
                'source_url': 'https://figshare.com/articles/dataset/13739233/1',
                'sources': sources,
                'license': 'CC BY 4.0',
                'attribution': manifest['attribution'],
                'camera': 6, 'native_width': width, 'native_height': height,
                'sampling_fps': manifest.get('pose_sampling_fps', 10),
                'confidence_meaning': '1 = finite published marker, not a detector probability',
                'scope': 'Head and spine markers only. No nose, paws or tail labels. '
                         'Each recording retains its native timestamps, offset by its program start; uncovered times remain untracked.'},
            'frames': frames}
    from vision.schema import PoseSequence
    PoseSequence.model_validate(pose)
    output = ROOT / 'frontend/public/research/rat7m.pose.json'
    output.write_text(json.dumps(pose, separators=(',', ':'), allow_nan=False), encoding='utf-8')
    print(f'Prepared {len(frames)} measured frames; {frames[0]["time"]:.2f}–{frames[-1]["time"]:.2f}s')


if __name__ == '__main__':
    main()
