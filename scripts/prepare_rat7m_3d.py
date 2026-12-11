"""Export original 3D mocap, at video-frame timing, in small verified parts.

Coordinates are converted from millimetres/Z-up to metres/Y-up by (x,z,-y).
Missing measurements stay NaN in the binary; no pose or gait is synthesized.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.io import loadmat

ROOT = Path(__file__).resolve().parents[1]
MARKERS = {
    'HeadF': 'head_front', 'HeadB': 'head_back', 'HeadL': 'head_left',
    'SpineF': 'spine_front', 'SpineM': 'spine_mid', 'SpineL': 'spine_rear',
    'HipL': 'hip_left', 'HipR': 'hip_right',
    'ShoulderL': 'shoulder_left', 'ShoulderR': 'shoulder_right',
    'ElbowL': 'elbow_left', 'ElbowR': 'elbow_right',
    'ArmL': 'arm_left', 'ArmR': 'arm_right',
    'KneeL': 'knee_left', 'KneeR': 'knee_right',
    'ShinL': 'shin_left', 'ShinR': 'shin_right',
}


def main():
    video = json.loads((ROOT/'models/rat7m-video-provenance.json').read_text())
    if video['native_fps'] != 30:
        raise ValueError('3D motion must use the corrected 30 Hz video clock')
    parts = [[] for _ in video['media']]
    lengths = []
    sources, cameras = [], []
    for session in video['sessions']:
        meta = session['mocap']
        source = ROOT/'.data/rat7m'/meta['name']
        if hashlib.md5(source.read_bytes()).hexdigest() != meta['computed_md5']:
            raise ValueError('Original 3D mocap checksum mismatch')
        data = loadmat(source, simplify_cells=True)
        camera = data['cameras']['Camera6']
        camera_frames = camera['frame']
        cameras.append({'day': session['day'], 'start_seconds': session['start_seconds'],
                        'duration_seconds': session['duration_seconds'], 'width': 1328, 'height': 1048,
                        'intrinsic': camera['IntrinsicMatrix'].tolist(),
                        'rotation': camera['rotationMatrix'].tolist(),
                        'translation_mm': camera['translationVector'].tolist(),
                        'radial_distortion': camera['RadialDistortion'].tolist(),
                        'tangential_distortion': camera['TangentialDistortion'].tolist()})
        # Multiple mocap samples can refer to one video frame. Use the first
        # sample for each strictly increasing, nonzero original frame index.
        indices = []
        last = 0
        for i, frame in enumerate(camera_frames):
            if np.isfinite(frame) and frame > last and frame / 30 < session['duration_seconds']:
                indices.append(i)
                last = frame
        indices = np.array(indices)
        times = camera_frames[indices] / 30 + session['start_seconds']
        points = np.stack([data['mocap'][key][indices] for key in MARKERS], axis=1)
        points = points[:, :, [0, 2, 1]] * np.array([.001, .001, -.001])
        points[~np.isfinite(points).all(axis=2) | (np.abs(points) > 2).any(axis=2)] = np.nan
        keys = list(MARKERS.values())
        hip = (points[:, keys.index('hip_left')] + points[:, keys.index('hip_right')]) / 2
        shoulder = (points[:, keys.index('shoulder_left')] + points[:, keys.index('shoulder_right')]) / 2
        length = np.linalg.norm(shoulder-hip, axis=1)
        lengths.extend(length[np.isfinite(length) & (length > .03) & (length < .4)].tolist())
        for i, part in enumerate(video['media']):
            mask = (times >= part['start_seconds']) & (times < part['start_seconds']+part['duration_seconds'])
            if np.any(mask):
                rows = np.c_[times[mask]-part['start_seconds'], points[mask].reshape(mask.sum(), -1)]
                parts[i].append(rows)
        sources.append({**meta, 'subject': session['subject'], 'day': session['day'],
                        'start_seconds': session['start_seconds'], 'samples': len(indices)})
        print(f"Day {session['day']}: {len(indices)} original 3D video-frame samples", flush=True)
    folder = ROOT/'frontend/public/research/motion3d'
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {'schema': 'immortal.motion3d/v1', 'encoding': 'float32-le',
                'coordinate_system': 'world_metres_y_up', 'video_sha256': video['sha256'],
                'markers': list(MARKERS.values()), 'stride': 1+3*len(MARKERS),
                'fps': 30, 'missing': 'NaN', 'torso_length_m': float(np.median(lengths)),
                'coordinate_transform': 'Source millimetres (x,y,z) -> metres (x,z,-y). No floor-plane calibration is added.',
                'license': 'CC BY 4.0', 'attribution': video['attribution'], 'sources': sources, 'cameras': cameras,
                'scope': 'Measured surface markers, not anatomical joint centres. Paw tips, fingers and tail are unmeasured; mesh fitting estimates these.',
                'parts': []}
    for i, rows in enumerate(parts):
        array = np.concatenate(rows) if rows else np.empty((0, manifest['stride']))
        if len(array) > 1 and not np.all(np.diff(array[:, 0]) > 0):
            raise ValueError('Nonmonotonic 3D timestamps')
        payload = array.astype('<f4').tobytes()
        name = f'motion-{i:03}.bin'
        (folder/name).write_bytes(payload)
        manifest['parts'].append({'file': name, 'start_seconds': video['media'][i]['start_seconds'],
                                  'duration_seconds': video['media'][i]['duration_seconds'],
                                  'frames': len(array), 'bytes': len(payload),
                                  'sha256': hashlib.sha256(payload).hexdigest()})
    (folder/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print('Exported', sum(p['frames'] for p in manifest['parts']), '3D frames in', len(parts), 'parts; torso length', manifest['torso_length_m'])


if __name__ == '__main__':
    main()
