"""Persistent single worker: training tasks, hardware jobs, independent specimens.
Run separate from the HTTP service: python -m backend.worker
"""
import logging
import time
from sqlalchemy import select
from backend.settings import Settings
from backend.db import Database
from backend.models import Task,Pose,Annotation,LearnedModel,Specimen,QuantumJob
from backend.runtime import step,independence,append_event
from verification.hashing import file_hash

logger=logging.getLogger('immortal.worker')


def train_task(database,settings,task_id):
    from behavior.temporal import train
    with database.session() as session:
        task=session.get(Task,task_id);params=task.parameters;sources=[]
        for video_id in params['video_ids']:
            pose=session.scalar(select(Pose).where(Pose.video_id==video_id).order_by(Pose.created_at.desc()).limit(1))
            if not pose:raise ValueError('Each training video requires imported pose data')
            annotations=session.scalars(select(Annotation).where(Annotation.video_id==video_id)).all()
            sources.append({'video_id':video_id,'pose_path':pose.path,
                'annotations':[{'start':a.start,'end':a.end,'state':a.state,'reviewed':a.reviewed} for a in annotations]})
    output=settings.storage/'models'/f'{task_id}.pt'
    manifest,metrics=train(sources,output,epochs=params.get('epochs',25),window=params.get('window',12))
    with database.session() as session:
        model=LearnedModel(name=params.get('name','Temporal rat model'),path=str(output.resolve()),sha256=file_hash(output),manifest=manifest,metrics=metrics)
        session.add(model);session.flush();task=session.get(Task,task_id);task.status='completed';task.result={'model_id':model.id,'metrics':metrics}
        if params.get('specimen_id'):
            specimen=session.scalar(select(Specimen).where(Specimen.id==params['specimen_id']).with_for_update())
            if specimen:
                specimen.model_id=model.id;append_event(session,specimen,'model_attached',{'model_id':model.id,'sha256':model.sha256})


def cycle(database,settings):
    with database.session() as session:
        task=session.scalar(select(Task).where(Task.status=='queued').order_by(Task.created_at).limit(1).with_for_update(skip_locked=True))
        task_id=task.id if task else None
        if task:task.status='running'
    if task_id:
        try:train_task(database,settings,task_id)
        except Exception as e:
            with database.session() as session:
                task=session.get(Task,task_id);task.status='failed';task.error=str(e)[:1000]
    with database.session() as session:
        jobs=session.scalars(select(QuantumJob).where(QuantumJob.status.notin_(['completed','error','failed','cancelled','canceled'])).order_by(QuantumJob.created_at)).all()
        job_ids=[(j.id,j.remote_id) for j in jobs]
    from quantum.hardware import submit,collect
    for job_id,remote_id in job_ids:
        try:
            if remote_id:collect(database,settings,job_id)
            else:submit(database,settings,job_id)
        except Exception as e:
            # Never serialize SDK exception text: it may contain credentials.
            with database.session() as session:
                job=session.get(QuantumJob,job_id)
                job.status='error' if job.remote_id else 'failed'
                job.error='IBM request failed ('+type(e).__name__+'). Verify credentials/instance and inspect IBM Workloads before retrying.'
    independence(database)
    with database.session() as session:
        ids=session.scalars(select(Specimen.id).where(Specimen.mode=='immortal')).all()
    for specimen_id in ids:
        try:step(database,specimen_id)
        except Exception as e:
            with database.session() as session:
                specimen=session.get(Specimen,specimen_id);reason=type(e).__name__+': '+str(e)[:300]
                if specimen.pause_reason!=reason:
                    specimen.pause_reason=reason;append_event(session,specimen,'paused',{'reason':reason})


def main():
    logging.basicConfig(level=logging.INFO);settings=Settings();database=Database(settings.database_url)
    database.check_schema() if settings.env=='production' else database.initialize()
    # Training is not silently re-run after a process crash. Job requests have
    # reconciliation tags. Run one worker per deployment (Compose enforces one).
    with database.session() as session:
        for t in session.scalars(select(Task).where(Task.status=='running')):
            t.status='failed';t.error='Worker restarted during training; explicitly submit a new training task'
    while True:
        try:cycle(database,settings)
        except Exception as e:logger.error('Worker cycle failed: %s',type(e).__name__)
        time.sleep(1)


if __name__=='__main__':main()
