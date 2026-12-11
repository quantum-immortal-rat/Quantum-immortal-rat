import json
from pathlib import Path
from uuid import uuid4
import numpy as np
import pytest
import os
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.settings import Settings
from backend.db import Database
from backend.models import QuantumJob,QuantumBit,LearnedModel,Specimen
from backend.runtime import step
from behavior.temporal import train
from verification.hashing import file_hash


@pytest.fixture
def lab(tmp_path):
    url=os.environ.get('IMMORTAL_TEST_DATABASE_URL','sqlite:///'+str(tmp_path/'db.sqlite'))
    schema=None;root_engine=None
    if url.startswith('postgresql'):
        from sqlalchemy import create_engine
        from sqlalchemy.schema import CreateSchema
        from sqlalchemy.engine import make_url
        root_engine=create_engine(url);schema='immortal_test_'+uuid4().hex
        with root_engine.begin() as connection:connection.execute(CreateSchema(schema))
        url=make_url(url).update_query_dict({'options':'-csearch_path='+schema}).render_as_string(hide_password=False)
    settings=Settings(_env_file=None,env='development',database_url=url,storage=tmp_path/'data',api_token='test-operator-token-not-a-real-secret')
    db=Database(settings.database_url)
    with TestClient(create_app(settings,db)) as c:
        yield c,db,settings,{'Authorization':'Bearer test-operator-token-not-a-real-secret'}
    db.engine.dispose()
    if schema:
        from sqlalchemy.schema import DropSchema
        with root_engine.begin() as connection:connection.execute(DropSchema(schema,cascade=True))
        root_engine.dispose()


def reference(c,headers):
    response=c.post('/api/videos/reference',headers=headers)
    assert response.status_code==201,response.text
    return response.json()


def pose_for(v):
    return {'schema':'immortal.pose/v1','coordinate_system':'normalized_image','depth_source':'not-measured',
      'provenance':{'method':'synthetic test fixture, never published as research','video_sha256':v['sha256']},
      'frames':[{'time':i/10,'landmarks':{'body_center':{'x':.4+.05*np.sin(i/10),'y':.5,'confidence':1},'nose':{'x':.4+.05*np.sin(i/10),'y':.45,'confidence':1}}} for i in range(220)]}


def test_auth_curated_pose_matching_and_signed_media(lab,tmp_path):
    c,db,settings,h=lab
    assert c.get('/api/overview').status_code==401
    v=reference(c,h)
    assert c.get(v['media_url']).status_code==200
    assert c.get('/api/media/'+v['id']+'?expires=0&signature=bad').status_code==403
    p=pose_for(v);p['provenance']['video_sha256']='0'*64
    assert c.post('/api/videos/'+v['id']+'/poses',headers=h,json=p).status_code==422
    p['provenance']['video_sha256']=v['sha256']
    assert c.post('/api/videos/'+v['id']+'/poses',headers=h,json=p).status_code==201
    assert c.post('/api/videos/import',headers=h,json={'url':'https://example.com/rat.mp4'}).status_code in (404,405)
    assert c.post('/api/videos',headers=h,content=b'unwanted upload').status_code in (404,405)
    paths=c.get('/openapi.json').json()['paths']
    assert '/api/videos' not in paths and '/api/videos/import' not in paths


def test_modes_clones_and_event_integrity(lab):
    c,db,settings,h=lab;s=c.get('/api/overview',headers=h).json()['specimens'][0]
    assert c.post('/api/specimens/'+s['id']+'/mode',headers=h,json={'mode':'immortal'}).status_code==409
    clone=c.post('/api/specimens/'+s['id']+'/clone',headers=h,json={'name':'Independent clone'}).json()
    assert clone['id']!=s['id'] and clone['parent_id']==s['id'] and 'motion' not in clone['state']
    assert c.get('/api/specimens/'+clone['id']+'/verification',headers=h).json()['valid']
    assert c.post('/api/quantum/jobs',headers=h,json={'kind':'hadamard','shots':1024,'qubits':8}).status_code==409


def test_real_training_task_and_no_entropy_fallback(lab,tmp_path):
    from backend.worker import train_task
    c,db,settings,h=lab;v=reference(c,h);p=pose_for(v)
    assert c.post('/api/videos/'+v['id']+'/poses',headers=h,json=p).status_code==201
    assert c.put('/api/videos/'+v['id']+'/annotations',headers=h,json={'intervals':[{'start':0,'end':22,'state':'walking','reviewed':True}]}).status_code==200
    specimen=c.get('/api/overview',headers=h).json()['specimens'][0]
    r=c.post('/api/models/train',headers=h,json={'video_ids':[v['id']],'specimen_id':specimen['id'],'epochs':1,'window':4});assert r.status_code==202,r.text
    train_task(db,settings,r.json()['id'])
    overview=c.get('/api/overview',headers=h).json();model=overview['models'][0]
    with db.session() as s:
        rat=s.get(Specimen,specimen['id']);rat.mode='immortal'
    result=step(db,specimen['id'])
    assert result['paused'] and 'buffer' in result['reason']
    assert c.get('/api/quantum/consumption',headers=h).json()['consumed']==0


def test_consumption_is_atomic_and_clones_never_reuse_bits(lab,tmp_path):
    c,db,settings,h=lab
    source=tmp_path/'p.json';p=pose_for({'sha256':'test'});source.write_text(json.dumps(p))
    checkpoint=settings.storage/'models/test.pt';manifest,metrics=train([{'video_id':'test','pose_path':str(source),'annotations':[{'start':0,'end':22,'state':'walking','reviewed':True}]}],checkpoint,epochs=1,window=4)
    with db.session() as s:
        m=LearnedModel(name='test-only',path=str(checkpoint),sha256=file_hash(checkpoint),manifest=manifest,metrics=metrics);s.add(m);s.flush()
        parent=Specimen(name='test-parent',model_id=m.id,mode='mirror',state={});s.add(parent);s.flush();parent_id=parent.id
        from verification.hashing import canonical, digest
        from quantum.sampling import extract
        memory=['00000000','11111111']*64
        raw={'source':'ibm-hardware','kind':'hadamard','job_id':'TEST-FIXTURE-NOT-A-QPU','shots':128,'memory_qn_to_q0':memory,'counts':{'00000000':64,'11111111':64},'TEST_ONLY':True}
        rawpath=settings.storage/'quantum/test-only.json';rawpath.parent.mkdir(exist_ok=True);rawpath.write_bytes(canonical(raw))
        j=QuantumJob(remote_id='TEST-FIXTURE-NOT-A-QPU',kind='hadamard',qubits=8,shots=128,status='completed',source='ibm-hardware',raw_path=str(rawpath),result_hash=digest(raw),metadata_json={'TEST_ONLY':'No real hardware claim; DB transaction fixture'})
        s.add(j);s.flush()
        for i,bit in enumerate(extract(memory)[:100]):s.add(QuantumBit(job_id=j.id,offset=i,**bit))
    cohort=c.post('/api/specimens/'+parent_id+'/clones',headers=h,json={'count':2,'name_prefix':'test-quantum','mode':'immortal','request_id':'test-quantum-cohort'})
    assert cohort.status_code==201,cohort.text
    clones=cohort.json()['clones'];ids=[r['id'] for r in clones]
    assert all(r['mode']=='immortal' and r['parent_id']==parent_id for r in clones)
    for id in ids:assert not step(db,id).get('paused',False)
    audit=c.get('/api/quantum/consumption',headers=h).json();assert audit['consumed']>0
    streams={id:{b['id'] for b in audit['measurements'] if b['specimen_id']==id} for id in ids}
    assert streams[ids[0]] and streams[ids[1]] and streams[ids[0]].isdisjoint(streams[ids[1]])
    for id in ids:
        report=c.get('/api/specimens/'+id+'/verification',headers=h).json()
        assert report['valid'] and report['no_reused_bits'] and report['consumption_matches_events']
        bundle=c.get('/api/specimens/'+id+'/audit-bundle',headers=h).json()
        assert bundle['verification']['valid'],bundle['verification']
        assert bundle['verification']['replayed_decisions']==1
        from verification.branch import verify_bundle
        import copy
        tampered=copy.deepcopy(bundle);tampered['measurements'][0]['value']^=1
        assert not verify_bundle(tampered)['valid']
        duplicate=copy.deepcopy(bundle);duplicate['measurements'].append(duplicate['measurements'][0])
        assert not verify_bundle(duplicate)['valid']
    # Even after partially reading a 20-bit draw, exhaustion commits no bits.
    from sqlalchemy import select
    with db.session() as s:
        unused=s.scalars(select(QuantumBit).where(QuantumBit.decision_id.is_(None))).all()
        for bit in unused[9:]:s.delete(bit)
        rat=s.get(Specimen,ids[0]);rat.state={**rat.state,'next_decision_at':0}
    before=c.get('/api/quantum/consumption',headers=h).json()['consumed']
    assert step(db,ids[0])['paused']
    assert c.get('/api/quantum/consumption',headers=h).json()['consumed']==before


def test_independence_requires_model_and_hardware_preserving_history(lab):
    from backend.runtime import independence
    c,db,settings,h=lab
    specimen=c.get('/api/overview',headers=h).json()['specimens'][0]
    with db.session() as s:
        rat=s.get(Specimen,specimen['id']);rat.state={'history':[[1,2,3]],'position':{'x':.4,'y':.6}};rat.independence_at=1
    independence(db);independence(db)
    updated=c.get('/api/overview',headers=h).json()['specimens'][0]
    assert updated['mode']=='mirror' and updated['state']['history']==[[1,2,3]]
    assert 'blocked' in updated['pause_reason'].lower()
    assert c.get('/api/specimens/'+specimen['id']+'/verification',headers=h).json()['valid']


def test_websocket_requires_token(lab):
    c,db,settings,h=lab
    with c.websocket_connect('/ws') as socket:
        socket.send_json({'token':'test-operator-token-not-a-real-secret'})
        assert socket.receive_json()['quantum_mode']=='hardware-only'


def test_original_reference_recording(lab):
    client,db,settings,headers=lab
    result=client.post('/api/videos/reference',headers=headers)
    assert result.status_code==201
    recording=result.json()
    assert recording['duration']==53
    manifest=json.loads((Path(__file__).resolve().parents[1]/'models/research-video-provenance.json').read_text())
    assert recording['sha256']==manifest['sha256']
    again=client.post('/api/videos/reference',headers=headers).json()
    assert again['id']==recording['id']
    media=client.get(recording['media_url'],headers={'Range':'bytes=0-63'})
    assert media.status_code==206 and len(media.content)==64
    assert client.post('/api/videos/reference?recording=long',headers=headers).status_code==422


def test_shared_observatory_clock_has_stable_epoch(lab):
    c,db,settings,h=lab
    a=c.get('/api/observatory').json();b=c.get('/api/observatory').json()
    assert a['epoch']==b['epoch'] and b['server_time']>=a['server_time']
    assert a['duration']>15000 and len(a['video_sha256'])==64
    assert c.get('/media/observation/not-a-program-part.mp4').status_code==404
    manifest=json.loads((Path(__file__).resolve().parents[1]/'models/rat7m-video-provenance.json').read_text())
    part=manifest['media'][0]['file']
    assert c.get('/media/observation/'+part).status_code==503
    folder=settings.storage/'rat7m-playback';folder.mkdir(parents=True,exist_ok=True)
    (folder/part).write_bytes(b'local-playback-part')
    response=c.get('/media/observation/'+part,headers={'Range':'bytes=0-4'})
    assert response.status_code==206 and response.content==b'local'


def test_clone_cohort_idempotency_lineage_and_atomic_preconditions(lab):
    from sqlalchemy import select,func
    from backend.models import Event
    c,db,settings,h=lab
    parent=c.get('/api/overview',headers=h).json()['specimens'][0]
    with db.session() as s:
        rat=s.get(Specimen,parent['id']);rat.state={'history':[[1,2,3]],'position':{'x':.4,'y':.6},'motion':{'must_not_copy':True},'last_decision_id':'must-not-copy'}
    request={'count':3,'name_prefix':'Cohort','mode':'mirror','request_id':'test-cohort-key-001'}
    url='/api/specimens/'+parent['id']+'/clones'
    first=c.post(url,headers=h,json=request);assert first.status_code==201,first.text
    first=first.json();assert len(first['clones'])==3 and not first['replayed_request']
    again=c.post(url,headers=h,json=request).json()
    assert again['replayed_request'] and [r['id'] for r in again['clones']]==[r['id'] for r in first['clones']]
    assert c.post(url,headers=h,json={**request,'count':2}).status_code==409
    assert c.post(url,headers=h,json={**request,'count':17,'request_id':'too-many-branches'}).status_code==422
    assert c.post(url,headers=h,json={**request,'mode':'immortal','request_id':'blocked-quantum-key'}).status_code==409
    with db.session() as s:assert s.scalar(select(func.count()).select_from(Specimen))==4
    for clone in first['clones']:
        assert clone['state']=={'history':[[1,2,3]],'position':{'x':.4,'y':.6}}
        chain=c.get('/api/specimens/'+clone['id']+'/lineage',headers=h).json()['ancestors']
        assert [n['id'] for n in chain]==[parent['id'],clone['id']]
        bundle=c.get('/api/specimens/'+clone['id']+'/audit-bundle',headers=h).json()
        assert bundle['verification']['valid'],bundle['verification']
    with db.session() as s:
        one=s.get(Specimen,first['clones'][0]['id']);one.state={'history':[[9,9,9]]}
        sibling=s.get(Specimen,first['clones'][1]['id']);assert sibling.state['history']==[[1,2,3]]
