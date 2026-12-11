import json
from pathlib import Path
from verification.hashing import file_hash
root=Path(__file__).resolve().parents[1]
from quantum.telemetry_record import validate_record
record=validate_record(json.loads((root/'frontend/public/quantum/latest.json').read_text(encoding='utf-8')))
print('VERIFIED saved QRAT hardware record',record['experiment']['hardware_job_id'],record['hash'])
for name,asset in [('rat-provenance.json','frontend/public/models/rat.glb'),('research-video-provenance.json','frontend/public/research/rat-session.mp4')]:
    manifest=json.loads((root/'models'/name).read_text(encoding='utf-8'))
    assert file_hash(root/asset)==manifest['sha256'],asset
    print('VERIFIED',asset,manifest['sha256'])

long_recording=root/'.data/rat7m-session.mp4'
if long_recording.exists():
    provenance=json.loads((root/'models/rat7m-video-provenance.json').read_text())
    assert file_hash(long_recording)==provenance['sha256']
    print('VERIFIED long Rat7M observation media')

pose_path=root/'frontend/public/research/rat7m.pose.json'
if pose_path.exists():
    from vision.schema import PoseSequence
    pose=PoseSequence.model_validate_json(pose_path.read_text())
    provenance=json.loads((root/'models/rat7m-video-provenance.json').read_text())
    assert pose.provenance['video_sha256']==provenance['sha256']
    assert pose.frames[-1].time <= provenance['duration_seconds']
    assert len({segment['name'] for segment in provenance['segments']}) == len(provenance['segments'])
    assert abs(sum(s['duration_seconds'] for s in provenance.get('sessions', [])) - provenance['duration_seconds']) < .1
    assert provenance['native_fps'] == provenance['output_fps'] == 30
    assert provenance['encoded_source_fps'] == 120
    assert provenance['duration_seconds'] > 15000
    if long_recording.exists():
        import subprocess
        stream=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames','-of','json',str(long_recording)]))['streams'][0]
        assert int(stream['nb_frames']) == sum(p['frames'] for p in provenance['segments'])
        for part in provenance['media']:
            assert file_hash(root/'.data/rat7m-playback'/part['file']) == part['sha256']
    assert all(set(f.landmarks)=={'head','spine_front','spine_mid','spine_rear'} for f in pose.frames)
    print('VERIFIED published Rat7M head/spine pose and bounded coverage')

motion_path=root/'frontend/public/research/motion3d/manifest.json'
if motion_path.exists():
    import numpy as np
    motion=json.loads(motion_path.read_text())
    video=json.loads((root/'models/rat7m-video-provenance.json').read_text())
    assert motion['schema']=='immortal.motion3d/v1'
    assert motion['video_sha256']==video['sha256'] and motion['fps']==30
    assert motion['stride']==1+3*len(motion['markers']) and len(motion['markers'])==18
    assert len(motion['parts'])==len(video['media'])
    total=0
    for part,media in zip(motion['parts'],video['media']):
        path=motion_path.parent/part['file']
        assert path.parent==motion_path.parent and file_hash(path)==part['sha256']
        assert abs(part['start_seconds']-media['start_seconds'])<.001
        values=np.frombuffer(path.read_bytes(),dtype='<f4').reshape(-1,motion['stride'])
        assert len(values)==part['frames'] and values.nbytes==part['bytes']
        assert np.isfinite(values[:,0]).all() and (np.diff(values[:,0])>0).all()
        coordinates=values[:,1:]
        assert (np.isnan(coordinates)|(np.isfinite(coordinates)&(np.abs(coordinates)<=2))).all()
        total+=len(values)
    assert total==sum(s['samples'] for s in motion['sources'])
    print('VERIFIED',total,'original 3D frames, 18 markers, matching playback parts and hashes')
