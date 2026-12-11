import asyncio
from contextlib import asynccontextmanager
import copy
import hashlib
import hmac
import json
from pathlib import Path
import time
from typing import Literal
from uuid import uuid4
from fastapi import FastAPI,Depends,HTTPException,Request,WebSocket,WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse,JSONResponse,Response
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel,Field,ConfigDict
from sqlalchemy import select,func
from backend.settings import Settings
from backend.db import Database
from backend.models import Video,Pose,Annotation,LearnedModel,Specimen,QuantumJob,QuantumBit,Event,Task
from backend.runtime import append_event,available_bits,step
from behavior.temporal import STATES
from verification.hashing import canonical,file_hash,verify_chain
from vision.preprocess import video_metadata
from vision.schema import PoseSequence


def columns(row,exclude=()):
    return {c.name:getattr(row,c.name) for c in row.__table__.columns if c.name not in exclude}


class SpecimenInput(BaseModel):
    name:str=Field(min_length=1,max_length=160)


class CloneBatchInput(BaseModel):
    count:int=Field(default=2,ge=1,le=16)
    name_prefix:str=Field(default='Branch',min_length=1,max_length=120)
    mode:Literal['mirror','immortal']='mirror'
    request_id:str=Field(min_length=8,max_length=80,pattern=r'^[a-zA-Z0-9_-]+$')


class ModeInput(BaseModel):
    mode:Literal['mirror','learning','immortal']
    model_id:str|None=None


class AnnotationsInput(BaseModel):
    intervals:list[dict]=Field(max_length=10000)


class TrainingInput(BaseModel):
    video_ids:list[str]=Field(min_length=1,max_length=50)
    specimen_id:str|None=None
    name:str=Field(default='Temporal rat model',max_length=200)
    epochs:int=Field(default=25,ge=1,le=200)
    window:int=Field(default=12,ge=4,le=120)


class QuantumInput(BaseModel):
    kind:Literal['hadamard','bell']='hadamard'
    qubits:int=Field(default=8,ge=1,le=16)
    shots:int=Field(default=1024,ge=128,le=8192)
    backend:str|None=Field(default=None,max_length=160,pattern=r'^[a-zA-Z0-9_]+$')


class EventInput(BaseModel):
    at:float=Field(gt=0,allow_inf_nan=False)


def create_app(settings=None,database=None):
    settings=settings or Settings();database=database or Database(settings.database_url)
    project_root=settings.project_root.resolve()
    settings.storage.mkdir(parents=True,exist_ok=True)
    @asynccontextmanager
    async def lifespan(app):
        database.check_schema() if settings.env=='production' else database.initialize()
        with database.session() as s:
            if not s.scalar(select(Specimen.id).limit(1)):
                rat=Specimen(name='RAT-001',state={});s.add(rat);s.flush()
                append_event(s,rat,'created',{'name':rat.name,'source':'new specimen; no trained behavior attached'})
        yield
    app=FastAPI(title='Quantum Immortal Rat ($QRAT)',version='0.2.1',lifespan=lifespan,
                description='Computational behavior preservation. No consciousness-transfer, biological immortality, or quantum-advantage claim.')
    app.state.settings=settings;app.state.database=database
    app.add_middleware(CORSMiddleware,allow_origins=settings.allowed_origins,allow_methods=['GET','POST','PUT'],allow_headers=['Authorization','Content-Type'])
    bearer=HTTPBearer(auto_error=False)
    def secure_equal(a,b):return hmac.compare_digest(str(a).encode('utf-8'),str(b).encode('utf-8'))
    def authorized(credentials:HTTPAuthorizationCredentials|None=Depends(bearer)):
        expected=settings.api_token.get_secret_value()
        if not expected and settings.env=='development':return
        if not credentials or not secure_equal(credentials.credentials,expected):raise HTTPException(401,'A valid backend API token is required')
    def require(s,kind,id):
        row=s.get(kind,id)
        if not row:raise HTTPException(404,'Resource not found')
        return row
    def file_in_storage(path):
        path=Path(path).resolve()
        if not path.is_relative_to(settings.storage.resolve()) or not path.is_file():raise HTTPException(404,'Stored file unavailable')
        return path
    def signed_media(id):
        expiry=int(time.time())+900
        sig=hmac.new(settings.api_token.get_secret_value().encode(),f'{id}:{expiry}'.encode(),hashlib.sha256).hexdigest()
        return f'/api/media/{id}?expires={expiry}&signature={sig}'
    def snapshot():
        with database.session() as s:
            jobs=s.scalars(select(QuantumJob).order_by(QuantumJob.created_at.desc()).limit(30)).all()
            specimens=s.scalars(select(Specimen).order_by(Specimen.created_at)).all()
            videos=s.scalars(select(Video).order_by(Video.created_at.desc())).all()
            models=s.scalars(select(LearnedModel).order_by(LearnedModel.created_at.desc())).all()
            events=s.scalars(select(Event).order_by(Event.created_at.desc()).limit(40)).all()
            return {'server_time':time.time(),'specimens':[columns(r) for r in specimens],
                'videos':[{**columns(v,('path',)),'media_url':signed_media(v.id)} for v in videos],
                'models':[columns(m,('path',)) for m in models],
                'poses':[columns(p,('path',)) for p in s.scalars(select(Pose))],
                'quantum_jobs':[{**columns(j,('raw_path',)),'remaining_bits':s.scalar(select(func.count()).select_from(QuantumBit).where(QuantumBit.job_id==j.id,QuantumBit.decision_id.is_(None)))} for j in jobs],
                'buffered_bits':available_bits(s),'events':[columns(e) for e in events],
                'tasks':[columns(t) for t in s.scalars(select(Task).order_by(Task.created_at.desc()).limit(20))],
                'hardware_credentials_configured':bool(settings.ibm_api_key.get_secret_value() and settings.ibm_instance),
                'quantum_mode':settings.quantum_mode,'worker_required':True}

    @app.exception_handler(ValueError)
    async def value_error(_,e):return JSONResponse(status_code=422,content={'detail':str(e)})

    @app.get('/api/health')
    def health():
        with database.session() as s:s.execute(select(1))
        return {'status':'ok','service':'immortal-rat','quantum_mode':'hardware-only','environment':settings.env,'database':'postgresql' if database.engine.dialect.name=='postgresql' else 'sqlite-development'}

    @app.get('/api/observatory')
    def observatory_clock():
        path=project_root/'models/observatory.json'
        return JSONResponse({**json.loads(path.read_text()),'server_time':time.time()},headers={'Cache-Control':'no-store'})

    @app.get('/api/overview',dependencies=[Depends(authorized)])
    def overview():return snapshot()

    @app.get('/media/observation/{filename}')
    def observation_part(filename:str):
        manifest=json.loads((project_root/'models/rat7m-video-provenance.json').read_text())
        if filename not in {part['file'] for part in manifest.get('media',[])}:
            raise HTTPException(404,'Unknown observation part')
        path=settings.storage/'rat7m-playback'/filename
        if not path.exists():raise HTTPException(503,'Observation part is being prepared')
        return FileResponse(path,media_type='video/mp4')

    @app.get('/media/rat-session.mp4')
    def observation_recording():
        path=settings.storage/'rat7m-session.mp4'
        if not path.exists():raise HTTPException(503,'Curated Rat7M recording is being prepared')
        return FileResponse(path,media_type='video/mp4')

    @app.get('/api/telemetry')
    def dashboard_telemetry():
        def read(name):
            path=settings.storage/name
            return json.loads(path.read_text()) if path.exists() else None
        from quantum.telemetry_record import validate_record
        latest=read('dashboard-latest.json')
        if not latest:
            snapshot=project_root/'frontend/public/quantum/latest.json'
            if snapshot.exists():latest=validate_record(json.loads(snapshot.read_text(encoding='utf-8')))
        return {'latest':latest,'status':read('dashboard-status.json') or {'connected':False,'state':'credentials-required','message':'Saved QRAT measurements retained. Configure IBM credentials for refresh.'}}

    @app.get('/api/telemetry/raw')
    def dashboard_raw():
        data=dashboard_telemetry()['latest']
        if not data:raise HTTPException(404,'No completed rat telemetry yet')
        return Response(data['raw'],media_type='application/json',headers={'X-Content-SHA256':data['hash'],'Cache-Control':'no-store'})

    @app.post('/api/specimens',dependencies=[Depends(authorized)],status_code=201)
    def create_specimen(data:SpecimenInput):
        with database.session() as s:
            rat=Specimen(name=data.name,state={});s.add(rat);s.flush();append_event(s,rat,'created',{'name':rat.name});return columns(rat)

    @app.post('/api/specimens/{id}/clone',dependencies=[Depends(authorized)],status_code=201)
    def clone_specimen(id:str,data:SpecimenInput):
        with database.session() as s:
            parent=s.scalar(select(Specimen).where(Specimen.id==id).with_for_update())
            if not parent:raise HTTPException(404,'Specimen not found')
            from backend.cloning import fork_batch
            clones,_,_=fork_batch(s,parent,count=1,name_prefix=data.name[:120],mode='mirror',request_id=uuid4().hex)
            rat=clones[0];rat.name=data.name
            return columns(rat)

    @app.post('/api/specimens/{id}/clones',dependencies=[Depends(authorized)],status_code=201)
    def clone_cohort(id:str,data:CloneBatchInput):
        from backend.cloning import fork_batch
        with database.session() as s:
            parent=s.scalar(select(Specimen).where(Specimen.id==id).with_for_update())
            if not parent:raise HTTPException(404,'Specimen not found')
            try:
                clones,origin,reused=fork_batch(s,parent,**data.model_dump())
            except ValueError as error:
                raise HTTPException(409,str(error)) from None
            return {'schema':'immortal.clone-cohort/v1','request_id':data.request_id,
                    'replayed_request':reused,'origin':origin,'clones':[columns(c) for c in clones]}

    @app.get('/api/specimens/{id}/lineage',dependencies=[Depends(authorized)])
    def specimen_lineage(id:str):
        from backend.cloning import lineage
        with database.session() as s:
            rat=require(s,Specimen,id)
            return {'schema':'immortal.lineage/v1','specimen_id':id,'ancestors':lineage(s,rat)}

    @app.get('/api/specimens/{id}/audit-bundle',dependencies=[Depends(authorized)])
    def specimen_audit_bundle(id:str):
        from backend.cloning import lineage
        from verification.branch import verify_bundle
        with database.session() as s:
            rat=require(s,Specimen,id)
            events=s.scalars(select(Event).where(Event.specimen_id==id).order_by(Event.sequence)).all()
            bits=s.scalars(select(QuantumBit).where(QuantumBit.specimen_id==id).order_by(QuantumBit.id)).all()
            records=[]
            for job_id in sorted({b.job_id for b in bits}):
                job=require(s,QuantumJob,job_id)
                raw=json.loads(file_in_storage(job.raw_path).read_text()) if job.raw_path else None
                records.append({'id':job.id,'remote_id':job.remote_id,'kind':job.kind,'source':job.source,
                                'status':job.status,'sha256':job.result_hash,'raw':raw})
            bundle={'schema':'immortal.branch-audit/v1','specimen_id':id,'head_hash':rat.head_hash,
                    'lineage':lineage(s,rat),'events':[columns(e) for e in events],
                    'measurements':[columns(b) for b in bits],'hardware_records':records}
            return {**bundle,'verification':verify_bundle(bundle)}

    @app.post('/api/specimens/{id}/mode',dependencies=[Depends(authorized)])
    def mode(id:str,data:ModeInput):
        with database.session() as s:
            rat=s.scalar(select(Specimen).where(Specimen.id==id).with_for_update())
            if not rat:raise HTTPException(404,'Specimen not found')
            model_id=data.model_id or rat.model_id
            if data.mode=='immortal' and not model_id:raise HTTPException(409,'Attach a trained behavioral model first')
            if model_id:require(s,LearnedModel,model_id)
            if data.mode=='immortal' and available_bits(s)<20:raise HTTPException(409,'Genuine buffered Hadamard hardware measurements are required')
            rat.model_id=model_id;rat.mode=data.mode;rat.pause_reason=None
            append_event(s,rat,'mode_changed',{'mode':data.mode,'model_id':model_id});return columns(rat)

    @app.post('/api/specimens/{id}/step',dependencies=[Depends(authorized)])
    def step_specimen(id:str):return step(database,id)

    @app.post('/api/specimens/{id}/independence',dependencies=[Depends(authorized)])
    def schedule_independence(id:str,data:EventInput):
        if data.at<=time.time():raise HTTPException(422,'Choose a future UTC timestamp')
        with database.session() as s:
            rat=s.scalar(select(Specimen).where(Specimen.id==id).with_for_update())
            if not rat:raise HTTPException(404,'Specimen not found')
            rat.independence_at=data.at;state=copy.deepcopy(rat.state);state.pop('independence_checked',None);rat.state=state
            append_event(s,rat,'independence_scheduled',{'at':data.at});return columns(rat)

    @app.get('/api/specimens/{id}/verification',dependencies=[Depends(authorized)])
    def specimen_verification(id:str):
        with database.session() as s:
            require(s,Specimen,id);events=s.scalars(select(Event).where(Event.specimen_id==id).order_by(Event.sequence)).all()
            report=verify_chain([columns(e) for e in events]);bit_ids=[]
            for e in events:
                if e.kind=='quantum_behavior_decision':bit_ids.extend(e.payload['bit_ids'])
            used=s.scalars(select(QuantumBit).where(QuantumBit.specimen_id==id)).all()
            report.update({'consumed_measurements':len(used),'no_reused_bits':len(bit_ids)==len(set(bit_ids)),
                           'consumption_matches_events':set(bit_ids)=={b.id for b in used},
                           'events':[columns(e) for e in events]})
            return report

    @app.get('/api/specimens/{id}/predict',dependencies=[Depends(authorized)])
    def predict_specimen(id:str,at:float=0):
        from behavior.temporal import features,load,predict
        with database.session() as s:
            rat=require(s,Specimen,id)
            if not rat.model_id:raise HTTPException(409,'No trained model attached')
            m=require(s,LearnedModel,rat.model_id);pose=s.scalar(select(Pose).where(Pose.video_id==rat.video_id).order_by(Pose.created_at.desc()).limit(1)) if rat.video_id else None
            history=rat.state.get('history',[])
            if pose:
                seq=json.loads(file_in_storage(pose.path).read_text());frames=[f for f in seq['frames'] if f['time']<=at]
                if frames:history=features(frames).tolist()
            model,checkpoint=load(m.path,m.sha256);return predict(model,checkpoint,history)

    def register_video(path,name,source,license):
        metadata=video_metadata(path)
        with database.session() as s:
            v=Video(name=name,path=str(path.resolve()),sha256=file_hash(path),fps=metadata['fps'],duration=metadata['duration'],width=metadata['width'],height=metadata['height'],authorized=True,source=source,license=license)
            s.add(v);s.flush();return {**columns(v,('path',)),'media_url':signed_media(v.id)}

    @app.post('/api/videos/reference',dependencies=[Depends(authorized)],status_code=201)
    def register_reference(recording:str='short'):
        references={
            'short':('rat-session.mp4','research-video-provenance.json','reference-rat.mp4','eLife laboratory rat - prerecorded','https://doi.org/10.7554/eLife.74929','CC BY 4.0; Martinez et al.; Video 1'),
            'rat7m':('rat7m-session.mp4','rat7m-video-provenance.json','reference-rat7m.mp4','Rat7M S5/D1+D2 Camera6','https://doi.org/10.6084/m9.figshare.13770565.v1','CC BY 4.0; Marshall et al.; Rat7M'),
        }
        if recording not in references:raise HTTPException(422,'Only the curated original reference recording is available')
        filename,manifest,stored,name,source_url,license=references[recording]
        root=project_root
        source=settings.storage/filename if recording=='rat7m' else root/'frontend/public/research'/filename
        if not source.exists():raise HTTPException(503,'Curated recording is unavailable; reproduce it into the configured storage directory')
        provenance=json.loads((root/'models'/manifest).read_text(encoding='utf-8'))
        if file_hash(source)!=provenance['sha256']:raise HTTPException(409,'Reference video hash mismatch')
        with database.session() as s:
            existing=s.scalar(select(Video).where(Video.sha256==provenance['sha256']))
            if existing:return {**columns(existing,('path',)),'media_url':signed_media(existing.id)}
        folder=settings.storage/'videos';folder.mkdir(parents=True,exist_ok=True);path=folder/stored
        if not path.exists() or file_hash(path)!=provenance['sha256']:path.write_bytes(source.read_bytes())
        return register_video(path,name,source_url,license)

    @app.get('/api/media/{id}')
    def media(id:str,expires:int,signature:str):
        expected=hmac.new(settings.api_token.get_secret_value().encode(),f'{id}:{expires}'.encode(),hashlib.sha256).hexdigest()
        if expires<time.time() or expires>time.time()+901 or not secure_equal(signature,expected):raise HTTPException(403,'Media link expired or invalid')
        with database.session() as s:v=require(s,Video,id);return FileResponse(file_in_storage(v.path),media_type='video/webm' if v.path.endswith('.webm') else 'video/mp4')

    @app.post('/api/videos/{id}/poses',dependencies=[Depends(authorized)],status_code=201)
    async def import_pose(id:str,request:Request):
        data=bytearray()
        async for chunk in request.stream():
            data.extend(chunk)
            if len(data)>settings.pose_limit_bytes:raise HTTPException(413,'Pose file exceeds configured size limit')
        sequence=PoseSequence.model_validate_json(data)
        with database.session() as s:
            video=require(s,Video,id)
            if sequence.frames[-1].time>video.duration+.1:raise HTTPException(422,'Pose timestamps extend beyond the video')
            if sequence.provenance.get('video_sha256')!=video.sha256:raise HTTPException(422,'Pose provenance must match this video SHA-256')
            folder=settings.storage/'poses';folder.mkdir(parents=True,exist_ok=True);path=folder/(str(uuid4())+'.json')
            path.write_bytes(canonical(sequence.model_dump(by_alias=True)))
            pose=Pose(video_id=id,path=str(path.resolve()),sha256=file_hash(path),frames=len(sequence.frames),provenance=sequence.provenance)
            s.add(pose);s.flush();return columns(pose,('path',))

    @app.get('/api/poses/{id}',dependencies=[Depends(authorized)])
    def get_pose(id:str):
        with database.session() as s:
            pose=require(s,Pose,id)
            if file_hash(file_in_storage(pose.path))!=pose.sha256:raise HTTPException(409,'Pose hash mismatch')
            return FileResponse(pose.path,media_type='application/json')

    @app.post('/api/specimens/{id}/video/{video_id}',dependencies=[Depends(authorized)])
    def attach_video(id:str,video_id:str):
        with database.session() as s:
            rat=s.scalar(select(Specimen).where(Specimen.id==id).with_for_update())
            if not rat:raise HTTPException(404,'Specimen not found')
            video=require(s,Video,video_id);rat.video_id=video.id
            append_event(s,rat,'video_attached',{'video_id':video_id,'sha256':video.sha256});return columns(rat)

    @app.put('/api/videos/{id}/annotations',dependencies=[Depends(authorized)])
    def annotations(id:str,data:AnnotationsInput):
        with database.session() as s:
            video=require(s,Video,id);intervals=sorted(data.intervals,key=lambda a:a.get('start',-1));end=-1
            for a in intervals:
                start,stop=float(a.get('start',-1)),float(a.get('end',-1))
                if not all(__import__('math').isfinite(x) for x in [start,stop]) or not 0<=start<stop<=video.duration or start<end or a.get('state') not in STATES:
                    raise HTTPException(422,'Annotations must be finite, non-overlapping, within video duration, and use a supported state')
                end=stop
            for old in s.scalars(select(Annotation).where(Annotation.video_id==id)):s.delete(old)
            for a in intervals:s.add(Annotation(video_id=id,start=a['start'],end=a['end'],state=a['state'],reviewed=a.get('reviewed') is True))
            return {'saved':len(intervals),'reviewed':sum(a.get('reviewed') is True for a in intervals)}

    @app.get('/api/videos/{id}/annotations',dependencies=[Depends(authorized)])
    def get_annotations(id:str):
        with database.session() as s:return [columns(a) for a in s.scalars(select(Annotation).where(Annotation.video_id==id).order_by(Annotation.start))]

    @app.post('/api/models/train',dependencies=[Depends(authorized)],status_code=202)
    def request_training(data:TrainingInput):
        with database.session() as s:
            for video_id in data.video_ids:
                require(s,Video,video_id)
                if not s.scalar(select(Pose.id).where(Pose.video_id==video_id).limit(1)):raise HTTPException(409,'Every training video requires pose data')
            if data.specimen_id:require(s,Specimen,data.specimen_id)
            if s.scalar(select(Task.id).where(Task.status.in_(['queued','running'])).limit(1)):raise HTTPException(409,'A training task is already queued/running')
            task=Task(kind='training',parameters=data.model_dump());s.add(task);s.flush();return columns(task)

    @app.get('/api/models/{id}/metrics',dependencies=[Depends(authorized)])
    def model_metrics(id:str):
        with database.session() as s:return require(s,LearnedModel,id).metrics

    @app.post('/api/quantum/jobs',dependencies=[Depends(authorized)],status_code=202)
    def quantum_request(data:QuantumInput):
        if not settings.ibm_api_key.get_secret_value() or not settings.ibm_instance:raise HTTPException(409,'Configure the server IBM API key and instance CRN; credentials never enter the browser')
        if data.kind=='bell' and data.qubits!=2:raise HTTPException(422,'Bell demonstrations require two qubits')
        with database.session() as s:
            if s.scalar(select(QuantumJob.id).where(QuantumJob.status.notin_(['completed','error','failed','cancelled','canceled'])).limit(1)):
                raise HTTPException(409,'A hardware job is already pending; do not submit duplicates')
            job=QuantumJob(kind=data.kind,qubits=data.qubits,shots=data.shots,backend=data.backend)
            s.add(job);s.flush();return columns(job,('raw_path',))

    @app.get('/api/quantum/jobs/{id}/raw',dependencies=[Depends(authorized)])
    def quantum_raw(id:str):
        with database.session() as s:
            job=require(s,QuantumJob,id)
            if job.status!='completed' or not job.raw_path:raise HTTPException(409,'Hardware results are not available')
            path=file_in_storage(job.raw_path)
            if file_hash(path)!=job.result_hash:raise HTTPException(409,'Quantum result hash mismatch')
            return FileResponse(path,media_type='application/json',filename=f'immortal-quantum-{job.remote_id}.json',headers={'X-Content-SHA256':job.result_hash})

    @app.get('/api/quantum/consumption',dependencies=[Depends(authorized)])
    def consumption():
        with database.session() as s:
            used=s.scalars(select(QuantumBit).where(QuantumBit.decision_id.is_not(None)).order_by(QuantumBit.id)).all()
            return {'remaining':available_bits(s),'consumed':len(used),'measurements':[columns(b) for b in used]}

    @app.websocket('/ws')
    async def websocket(ws:WebSocket):
        origin=ws.headers.get('origin')
        if origin and origin not in settings.allowed_origins:await ws.close(code=1008);return
        await ws.accept()
        try:
            first=await asyncio.wait_for(ws.receive_json(),timeout=5)
            if not isinstance(first,dict) or settings.api_token.get_secret_value() and not secure_equal(str(first.get('token','')),settings.api_token.get_secret_value()):
                await ws.close(code=1008);return
            # Poll the shared DB so worker/process events remain visible. Each
            # message is a current snapshot, not an invented timer animation.
            while True:
                await ws.send_json(await run_in_threadpool(snapshot));await asyncio.sleep(1)
        except (WebSocketDisconnect,asyncio.TimeoutError,RuntimeError):return

    dist=project_root/'dist'
    if dist.exists():app.mount('/',StaticFiles(directory=dist,html=True),name='frontend')
    return app


app=create_app()
