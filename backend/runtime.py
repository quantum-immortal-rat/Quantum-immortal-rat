import copy
import json
import math
import time
from uuid import uuid4
from sqlalchemy import select
from backend.models import Specimen,LearnedModel,QuantumBit,QuantumJob,Event
from quantum.sampling import NeedEntropy,categorical,uniform
from verification.hashing import event_hash,digest


def append_event(session,specimen,kind,payload):
    recorded_at=time.time();payload={**payload,'recorded_at':recorded_at}
    specimen.sequence+=1
    h=event_hash(specimen.id,specimen.sequence,kind,payload,specimen.head_hash)
    event=Event(specimen_id=specimen.id,sequence=specimen.sequence,kind=kind,payload=payload,
                previous_hash=specimen.head_hash,hash=h,created_at=recorded_at)
    session.add(event);specimen.head_hash=h
    return event


def available_bits(session):
    from sqlalchemy import func
    return session.scalar(select(func.count()).select_from(QuantumBit).where(QuantumBit.decision_id.is_(None))) or 0


def step(database,specimen_id):
    """Atomic specimen decision + irreversible, disjoint hardware-bit consumption."""
    from behavior.temporal import load,predict,body,STATES
    try:
        with database.session() as session:
            specimen=session.scalar(select(Specimen).where(Specimen.id==specimen_id).with_for_update())
            if not specimen:raise ValueError('Specimen not found')
            if specimen.mode!='immortal':raise ValueError('Only Immortal Mode generates independent behavior')
            if specimen.state.get('next_decision_at',0)>time.time():return specimen.state
            learned=session.get(LearnedModel,specimen.model_id) if specimen.model_id else None
            if not learned:raise NeedEntropy('A trained behavioral model is required')
            model,checkpoint=load(learned.path,learned.sha256)
            prediction=predict(model,checkpoint,specimen.state.get('history',[]))
            bits=session.scalars(select(QuantumBit).join(QuantumJob).where(
                QuantumBit.decision_id.is_(None),QuantumJob.status=='completed',
                QuantumJob.source=='ibm-hardware',QuantumJob.kind=='hadamard').order_by(QuantumBit.id)
                .limit(4096).with_for_update(skip_locked=True,of=QuantumBit)).all()
            used=[];position=0
            def read():
                nonlocal position
                if position>=len(bits):raise NeedEntropy('Hardware measurement buffer exhausted; behavior is paused')
                bit=bits[position];position+=1;used.append(bit);return bit.value
            state_index=categorical(prediction['probabilities'],read);state_name=STATES[state_index]
            candidates=[c for c in checkpoint['clips'] if c['state']==state_name]
            if not candidates:raise ValueError('Model has no observed motion for the sampled state')
            clip_index=uniform(len(candidates),read);clip=candidates[clip_index]
            decision_id=str(uuid4())
            for bit in used:bit.decision_id=decision_id;bit.specimen_id=specimen.id
            old=specimen.state;origin=old.get('position',{'x':.5,'y':.5})
            first=next((body(f) for f in clip['frames'] if body(f) is not None),None)
            last=next((body(f) for f in reversed(clip['frames']) if body(f) is not None),first)
            if first is None:raise ValueError('Selected observed clip has no body coordinates')
            offset=[origin['x']-float(first[0]),origin['y']-float(first[1])]
            frames=[]
            for f in clip['frames']:
                points={}
                for name,p in f['landmarks'].items():
                    points[name]={**p,'x':max(0,min(1,p['x']+offset[0])),'y':max(0,min(1,p['y']+offset[1]))} if p else None
                frames.append({'time':f['time'],'landmarks':points})
            now=time.time();duration=max(.1,clip['duration'])
            history=(old.get('history',checkpoint['seed_history'])+clip['features'])[-checkpoint['manifest']['window']:]
            specimen.state={'behavior':state_name,'history':history,'position':{
                'x':max(.12,min(.88,float(last[0])+offset[0])), 'y':max(.12,min(.88,float(last[1])+offset[1]))},
                'motion':{'frames':frames,'started_at':now,'duration':duration,'source_video_id':clip['source_video_id'],
                          'source_start':clip['source_start'],'generated_placement':True},
                'next_decision_at':now+duration,'last_decision_id':decision_id,'probabilities':prediction,
                'generation_method':'trained conditional behavior + quantum-sampled observed motion segment'}
            specimen.pause_reason=None
            jobs={b.job_id for b in used}
            payload={'decision_id':decision_id,'state':state_name,'probabilities':prediction['probabilities'],
                     'class_order':STATES,'model_sha256':learned.sha256,'input_history_sha256':digest(old.get('history',[])),
                     'bit_ids':[b.id for b in used],'job_ids':sorted(jobs),
                     'sampling':{'algorithm':'integer-rejection-v1','state_index':state_index,
                                 'candidate_count':len(candidates),'candidate_index':clip_index,
                                 'entropy_values_sha256':digest([b.value for b in used])},
                     'hardware_sources':[{'job_id':job_id,'remote_id':session.get(QuantumJob,job_id).remote_id,
                                          'record_sha256':session.get(QuantumJob,job_id).result_hash} for job_id in sorted(jobs)],
                     'source_clip':{'video_id':clip['source_video_id'],'start':clip['source_start'],'duration':duration},
                     'generated_state':copy.deepcopy(specimen.state)}
            append_event(session,specimen,'quantum_behavior_decision',payload)
            return specimen.state
    except NeedEntropy as e:
        # The decision transaction rolls back ALL partial bit consumption.
        with database.session() as session:
            specimen=session.scalar(select(Specimen).where(Specimen.id==specimen_id).with_for_update())
            if specimen and specimen.pause_reason!=str(e):
                specimen.pause_reason=str(e);append_event(session,specimen,'paused',{'reason':str(e)})
        return {'paused':True,'reason':str(e)}


def independence(database):
    with database.session() as session:
        due=session.scalars(select(Specimen).where(Specimen.mode=='mirror',Specimen.independence_at<=time.time()).with_for_update(skip_locked=True)).all()
        for specimen in due:
            state=copy.deepcopy(specimen.state)
            if state.get('independence_checked'):continue
            state['independence_checked']=True;specimen.state=state
            if not specimen.model_id or available_bits(session)<20:
                specimen.pause_reason='Independence event blocked: trained model and buffered hardware measurements are required'
                append_event(session,specimen,'independence_blocked',{'scheduled_at':specimen.independence_at,'reason':specimen.pause_reason})
            else:
                specimen.mode='immortal';specimen.pause_reason=None
                append_event(session,specimen,'independence',{'scheduled_at':specimen.independence_at,'preserved_state_sha256':digest(state)})
