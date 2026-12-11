"""Temporal GRU training with chronological/group holdout and actual metrics."""
import json
import math
from pathlib import Path
import numpy as np
import torch
from torch import nn
from verification.hashing import file_hash,canonical
from vision.schema import LANDMARKS,PoseSequence

STATES=['walking','running','turning','grooming','sleeping','eating','exploring','resting']
BODY=['body_center','spine_mid','spine','tail_base']


def body(frame):
    for name in BODY:
        p=frame['landmarks'].get(name)
        if p and p['confidence']>=.5:return np.array([p['x'],p['y']],dtype=np.float32)
    return None


def features(frames):
    output=[];previous=None;previous_time=None;last_heading=0.
    for frame in frames:
        center=body(frame);valid=center is not None
        dt=max(.001,frame['time']-(previous_time if previous_time is not None else frame['time']-.033))
        delta=(center-previous)/dt if valid and previous is not None else np.zeros(2)
        nose=frame['landmarks'].get('nose')
        if valid and nose and nose['confidence']>=.5:last_heading=math.atan2(nose['x']-center[0],nose['y']-center[1])
        row=[float(delta[0]),float(delta[1]),math.sin(last_heading),math.cos(last_heading),float(np.linalg.norm(delta)),float(valid)]
        for name in LANDMARKS:
            p=frame['landmarks'].get(name)
            row.extend([p['x']-float(center[0]),p['y']-float(center[1]),p['confidence']] if p and valid else [0.,0.,0.])
        output.append(row)
        if valid:previous=center
        previous_time=frame['time']
    return np.array(output,dtype=np.float32)


class TemporalRat(nn.Module):
    def __init__(self,inputs,hidden=48):
        super().__init__();self.rnn=nn.GRU(inputs,hidden,batch_first=True)
        self.state=nn.Linear(hidden,len(STATES));self.motion=nn.Linear(hidden,2);self.duration=nn.Linear(hidden,1)
    def forward(self,x):
        h=self.rnn(x)[0][:,-1]
        return self.state(h),self.motion(h),self.duration(h).squeeze(-1)


def metrics(logits,target,motion,pred_motion,duration,pred_duration):
    prediction=logits.argmax(1);confusion=np.zeros((len(STATES),len(STATES)),dtype=int)
    for actual,pred in zip(target,prediction):confusion[int(actual),int(pred)]+=1
    f1=[]
    for i in np.flatnonzero(confusion.sum(1)>0):
        tp=confusion[i,i];denom=2*tp+confusion[:,i].sum()-tp+confusion[i,:].sum()-tp
        f1.append(2*tp/denom if denom else 0)
    return {'accuracy':float(np.mean(prediction==target)),'macro_f1':float(np.mean(f1)),
            'motion_delta_rmse_normalized_image':float(np.sqrt(np.mean((motion-pred_motion)**2))),
            'remaining_duration_mae_seconds':float(np.mean(np.abs(duration-pred_duration))),
            'samples':len(target),'confusion_matrix':confusion.tolist(),'class_order':STATES}


def build_samples(sources,window):
    samples=[];data=[]
    for source_index,source in enumerate(sources):
        sequence=PoseSequence.model_validate(json.loads(Path(source['pose_path']).read_text())).model_dump(by_alias=True)
        frames=sequence['frames'];x=features(frames);data.append((frames,x))
        annotations=[a for a in source['annotations'] if a.get('reviewed')]
        if not annotations:raise ValueError('Human-reviewed behavior annotations are required')
        for i in range(window,len(frames)):
            at=frames[i]['time'];matching=[a for a in annotations if a['start']<=at<a['end']]
            if len(matching)!=1 or matching[0]['state'] not in STATES:continue
            if np.mean(x[i-window:i,5])<.8 or body(frames[i]) is None or body(frames[i-1]) is None:continue
            annotation=matching[0]
            samples.append({'source':source_index,'index':i,'x':x[i-window:i],
                            'y':STATES.index(annotation['state']),
                            'motion':body(frames[i])-body(frames[i-1]),'duration':annotation['end']-at})
    return samples,data


def train(sources,output,epochs=25,window=12,seed=1729):
    if not 1<=epochs<=200 or not 4<=window<=120:raise ValueError('Training configuration out of range')
    torch.set_num_threads(2);torch.manual_seed(seed)
    samples,data=build_samples(sources,window)
    if len(samples)<40:raise ValueError('Need at least 40 valid annotated windows, including held-out windows')
    # Whole-video holdout where possible. Otherwise chronological split with a
    # full context-window purge between train/validation/test sets.
    if len(sources)>=3:
        split=lambda s: 'test' if s['source']==len(sources)-1 else 'validation' if s['source']==len(sources)-2 else 'train'
        split_method='whole-video holdout; final video=test, penultimate=validation'
    else:
        limits={k:(int(len(f)*.7),int(len(f)*.85)) for k,(f,_) in enumerate(data)}
        def split(s):
            a,b=limits[s['source']];i=s['index']
            if i<a:return 'train'
            if a+window<=i<b:return 'validation'
            if i>=b+window:return 'test'
            return 'purged'
        split_method='chronological 70/15/15 within each video; context-window purge at split boundaries'
    groups={name:[s for s in samples if split(s)==name] for name in ['train','validation','test']}
    if len(groups['train'])<16 or min(len(groups['validation']),len(groups['test']))<4:
        raise ValueError('Insufficient valid windows in each holdout partition; add footage or reduce context window')
    train_x=np.stack([s['x'] for s in groups['train']]);mean=train_x.mean((0,1));std=train_x.std((0,1));std[std<1e-5]=1
    def tensors(items):
        return (torch.tensor((np.stack([s['x'] for s in items])-mean)/std),torch.tensor([s['y'] for s in items]),
                torch.tensor(np.stack([s['motion'] for s in items])),torch.tensor([s['duration'] for s in items],dtype=torch.float32))
    tx,ty,tm,td=tensors(groups['train']);vx,vy,vm,vd=tensors(groups['validation'])
    model=TemporalRat(tx.shape[-1]);optimizer=torch.optim.AdamW(model.parameters(),lr=.002)
    best=None;best_loss=float('inf');history=[]
    for epoch in range(epochs):
        model.train();optimizer.zero_grad();logits,motion,duration=model(tx)
        loss=nn.functional.cross_entropy(logits,ty)+10*nn.functional.mse_loss(motion,tm)+.1*nn.functional.mse_loss(duration,torch.log1p(td))
        loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1);optimizer.step()
        model.eval()
        with torch.no_grad():vl,_,_=model(vx);validation=float(nn.functional.cross_entropy(vl,vy))
        history.append({'epoch':epoch+1,'training_loss':float(loss.detach()),'validation_cross_entropy':validation})
        if validation<best_loss:
            best_loss=validation;best={k:v.detach().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(best);model.eval();xx,yy,mm,dd=tensors(groups['test'])
    with torch.no_grad():logits,pm,pd=model(xx)
    report=metrics(logits.numpy(),yy.numpy(),mm.numpy(),pm.numpy(),dd.numpy(),np.expm1(np.clip(pd.numpy(),0,12)))
    report.update({'split_method':split_method,'partitions':{k:len(v) for k,v in groups.items()},
                   'label_source':'human-reviewed annotation intervals','units':'normalized 2D image coordinates; not 3D accuracy',
                   'seed':seed,'training_history':history,'evaluated_on_training_data':False})
    clips=[]
    for source_index,source in enumerate(sources):
        frames,x=data[source_index]
        allowed={s['index'] for s in groups['train'] if s['source']==source_index}
        for a in source['annotations']:
            if not a.get('reviewed') or a['state'] not in STATES:continue
            ids=[i for i,f in enumerate(frames) if a['start']<=f['time']<a['end'] and i in allowed]
            if len(ids)<4:continue
            # Keep bounded observed motion segments; no generic looping clips.
            for start in range(0,len(ids)-3,90):
                selected=ids[start:start+90]
                if len(selected)<4 or any(b-a!=1 for a,b in zip(selected,selected[1:])):continue
                part=[frames[i] for i in selected];t0=part[0]['time']
                part=[{'time':f['time']-t0,'landmarks':f['landmarks']} for f in part]
                if sum(body(f) is not None for f in part)/len(part)<.8:continue
                clips.append({'state':a['state'],'source_video_id':source['video_id'],'source_start':t0,'frames':part,
                              'duration':part[-1]['time'],'features':x[selected].tolist()})
    if not clips:raise ValueError('No usable observed motion segments in the training partition')
    supported=[s for s in STATES if any(c['state']==s for c in clips)]
    manifest={'schema':'immortal.behavior/v1','architecture':'GRU-48, classification + next 2D displacement + remaining duration',
              'window':window,'inputs':tx.shape[-1],'hidden':48,'states':STATES,'supported_states':supported,
              'sources':[{'video_id':s['video_id'],'pose_sha256':file_hash(s['pose_path'])} for s in sources],
              'split_method':split_method,'clip_count':len(clips),'seed':seed,'measured_dimensions':2}
    checkpoint={'weights':best,'mean':mean.tolist(),'std':std.tolist(),'manifest':manifest,'clips':clips,
                'seed_history':groups['train'][0]['x'].tolist()}
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True);torch.save(checkpoint,output)
    output.with_suffix('.metrics.json').write_bytes(canonical(report))
    return manifest,report


def load(path,expected_hash):
    if file_hash(path)!=expected_hash:raise ValueError('Behavior checkpoint hash mismatch')
    checkpoint=torch.load(path,map_location='cpu',weights_only=True)
    m=checkpoint['manifest'];model=TemporalRat(m['inputs'],m['hidden']);model.load_state_dict(checkpoint['weights']);model.eval()
    return model,checkpoint


def predict(model,checkpoint,history):
    m=checkpoint['manifest'];history=history[-m['window']:]
    if len(history)<m['window']:history=checkpoint['seed_history'][:m['window']-len(history)]+history
    x=(np.array(history,dtype=np.float32)-np.array(checkpoint['mean']))/np.array(checkpoint['std'])
    with torch.no_grad():logits,motion,duration=model(torch.tensor(x,dtype=torch.float32)[None])
    scores=logits[0].numpy();scores[[s not in m['supported_states'] for s in STATES]]=-1e9
    scores-=scores.max();p=np.exp(scores);p/=p.sum()
    return {'probabilities':p.tolist(),'states':STATES,'expected_next_delta':motion[0].tolist(),
            'expected_remaining_seconds':float(np.expm1(np.clip(duration[0].item(),0,12)))}
