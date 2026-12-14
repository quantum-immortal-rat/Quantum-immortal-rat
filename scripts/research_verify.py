"""Offline research checks using Python's standard library; no credentials/jobs."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify(root=ROOT):
    record = json.loads((root/'frontend/public/quantum/latest.json').read_text('utf-8'))
    raw = record['raw']
    require(hashlib.sha256(raw.encode()).hexdigest() == record['hash'], 'Raw record hash mismatch')
    e = json.loads(raw)
    require(e['project_id'] == 'quantum-immortal-rat' and e['mode'] == 'ibm_quantum_hardware', 'Record type mismatch')
    settings = [e['same_basis_z'], e['same_basis_x'], *e['chsh']['settings']]
    names = ['bell-z.qasm', 'bell-x.qasm', 'chsh-a0-b0.qasm', 'chsh-a0-b1.qasm', 'chsh-a1-b0.qasm', 'chsh-a1-b1.qasm']
    require(len(settings) == 6, 'Expected six settings')
    rows = []
    for s, name in zip(settings, names):
        bits = s['memory_q1q0']
        require(s['circuit'] == name, 'Circuit order mismatch')
        require(bits and all(isinstance(b, str) and len(b) == 2 and set(b) <= {'0', '1'} for b in bits), 'Invalid bits')
        require(dict(Counter(bits)) == s['counts_q1q0'] and s['shots'] == len(bits), 'Count/shot mismatch')
        agreement = sum(b[0] == b[1] for b in bits)/len(bits)
        rows.append({'circuit': name, 'shots': len(bits), 'agreement': agreement, 'correlation': 2*agreement-1})
    require(len({r['shots'] for r in rows}) == 1, 'Inconsistent shots')
    correlations = [r['correlation'] for r in rows[2:]]
    video = json.loads((root/'models/rat7m-video-provenance.json').read_text('utf-8'))
    folder = root/'frontend/public/research/motion3d'
    motion = json.loads((folder/'manifest.json').read_text('utf-8'))
    require(motion['video_sha256'] == video['sha256'] and motion['fps'] == 30, 'Motion provenance mismatch')
    require(motion['coordinate_system'] == 'world_metres_y_up', 'Coordinate convention mismatch')
    require(len(motion['markers']) == 18 and motion['stride'] == 55, 'Marker layout mismatch')
    require(len(motion['parts']) == len(video['media']), 'Part count mismatch')
    frames = 0
    for p, media in zip(motion['parts'], video['media']):
        require(Path(p['file']).name == p['file'], 'Unsafe motion path')
        path = folder/p['file']
        require(digest(path) == p['sha256'], 'Motion hash mismatch: '+p['file'])
        require(path.stat().st_size == p['bytes'] == p['frames']*55*4, 'Motion size mismatch')
        require(abs(p['start_seconds']-media['start_seconds']) < .001, 'Motion timeline mismatch')
        previous = -1.0
        for row in struct.iter_unpack('<55f', path.read_bytes()):
            require(previous < row[0] <= p['duration_seconds']+.001, 'Non-monotonic motion timestamp')
            previous = row[0]
        frames += p['frames']
    for manifest, asset in [('rat-provenance.json', 'frontend/public/models/rat.glb'), ('research-video-provenance.json', 'frontend/public/research/rat-session.mp4')]:
        provenance = json.loads((root/'models'/manifest).read_text('utf-8'))
        require(digest(root/asset) == provenance['sha256'], 'Asset hash mismatch: '+asset)
    return {'status': 'passed', 'scope': 'Offline integrity and descriptive recomputation; not independent hardware or biological validation',
            'job_id': e['hardware_job_id'], 'backend_as_recorded': e['backend'], 'raw_sha256': record['hash'],
            'total_shots': sum(r['shots'] for r in rows), 'chsh': abs(correlations[0]+correlations[1]+correlations[2]-correlations[3]),
            'settings': rows, 'motion_parts': len(motion['parts']), 'motion_frames': frames}


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
