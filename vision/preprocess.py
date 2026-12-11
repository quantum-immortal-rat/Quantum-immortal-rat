"""Offline, trained-model-dependent DLC/SLEAP pose inference and conversion.
python -m vision.preprocess --help
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys
import cv2
import numpy as np
from scipy.signal import savgol_filter
from verification.hashing import file_hash,canonical
from vision.schema import LANDMARKS,PoseSequence


def video_metadata(path):
    cap=cv2.VideoCapture(str(path))
    if not cap.isOpened():raise ValueError('Video cannot be decoded')
    fps=cap.get(cv2.CAP_PROP_FPS);count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    readable,first=cap.read();cap.release()
    if not readable or not np.isfinite(fps) or fps<=0 or count<=0 or min(width,height)<2:
        raise ValueError('Video metadata or first frame is invalid')
    return {'fps':fps,'frames':count,'width':width,'height':height,'duration':count/fps}


def smooth_track(times,xy,confidence,threshold=.5,max_gap=.25,window=7):
    xy=np.asarray(xy,dtype=float).copy();confidence=np.asarray(confidence,dtype=float).copy()
    valid=np.isfinite(xy).all(axis=1)&(xy>=0).all(axis=1)&(xy<=1).all(axis=1)&np.isfinite(confidence)&(confidence>=threshold)&(confidence<=1)
    xy[~valid]=np.nan;confidence[~valid]=0
    interpolated=np.zeros(len(times),dtype=bool)
    ids=np.flatnonzero(valid)
    for left,right in zip(ids,ids[1:]):
        if right>left+1 and times[right]-times[left]<=max_gap:
            for index in range(left+1,right):
                ratio=(times[index]-times[left])/(times[right]-times[left])
                xy[index]=xy[left]*(1-ratio)+xy[right]*ratio
                confidence[index]=min(confidence[left],confidence[right])*.8
                interpolated[index]=True
    usable=np.isfinite(xy).all(axis=1)
    starts=np.flatnonzero(usable&np.r_[True,~usable[:-1]])
    ends=np.flatnonzero(usable&np.r_[~usable[1:],True])+1
    for start,end in zip(starts,ends):
        size=min(window,end-start);size-=1-size%2
        if size>=3:xy[start:end]=savgol_filter(xy[start:end],size,min(2,size-1),axis=0,mode='interp')
    return np.clip(xy,0,1),np.clip(confidence,0,1),interpolated


def dlc_tracks(csv_path,metadata,mapping):
    with Path(csv_path).open(newline='',encoding='utf-8-sig') as f:rows=list(csv.reader(f))
    if len(rows)<4 or rows[2][0].lower() not in ['coords','coord','']:
        raise ValueError('Expected a single-animal DeepLabCut CSV with scorer/bodyparts/coords headers')
    parts=rows[1];coords=rows[2];lookup={}
    for col in range(1,len(parts)):
        name=mapping.get(parts[col],parts[col])
        if name not in LANDMARKS:continue
        lookup.setdefault(name,{})[coords[col].lower()]=col
    tracks={}
    for name,cols in lookup.items():
        if not {'x','y','likelihood'}<=cols.keys():continue
        xy=np.full((metadata['frames'],2),np.nan);conf=np.zeros(metadata['frames'])
        for line in rows[3:]:
            try:
                index=int(line[0]);x=float(line[cols['x']]);y=float(line[cols['y']]);c=float(line[cols['likelihood']])
                if 0<=index<len(xy):xy[index]=[x/metadata['width'],y/metadata['height']];conf[index]=c
            except (ValueError,IndexError):continue
        tracks[name]=(xy,conf)
    if not tracks:raise ValueError('No requested landmarks in DLC output; supply a body-part mapping')
    return tracks


def sleap_tracks(path,metadata,mapping):
    try:import sleap_io as sio
    except ImportError as e:raise RuntimeError('Install sleap-io in the SLEAP environment to import .slp files') from e
    labels=sio.load_slp(str(path));tracks={}
    for frame in labels.labeled_frames:
        # This application tracks one identified specimen. Ambiguous multi-animal
        # frames must be separated by identity before import; never select randomly.
        if len(frame.instances)!=1:continue
        instance=frame.instances[0];points=instance.numpy()
        scores=getattr(instance,'point_scores',None)
        if scores is None:raise ValueError('SLEAP confidence scores are unavailable; do not invent inference confidence')
        for name,point,score in zip(instance.skeleton.node_names,points,scores):
            name=mapping.get(name,name)
            if name not in LANDMARKS:continue
            if name not in tracks:tracks[name]=(np.full((metadata['frames'],2),np.nan),np.zeros(metadata['frames']))
            if 0<=frame.frame_idx<metadata['frames']:
                tracks[name][0][frame.frame_idx]=point[:2]/[metadata['width'],metadata['height']]
                tracks[name][1][frame.frame_idx]=float(score)
    if not tracks:raise ValueError('No unambiguous single-rat SLEAP landmarks were available')
    return tracks


def export(video,tracks,method,output,threshold=.5,max_gap=.25,metadata=None,model_hash=None,configuration_hash=None,tracking_hash=None):
    metadata=metadata or video_metadata(video)
    times=np.arange(metadata['frames'])/metadata['fps'];processed={}
    for name,(xy,confidence) in tracks.items():
        if len(xy)!=len(times):raise ValueError('Track length does not match video')
        processed[name]=smooth_track(times,xy,confidence,threshold,max_gap)
    frames=[]
    for index,t in enumerate(times):
        points={name:None for name in LANDMARKS}
        for name,(xy,confidence,interpolated) in processed.items():
            if np.isfinite(xy[index]).all():
                points[name]={'x':float(xy[index,0]),'y':float(xy[index,1]),'confidence':float(confidence[index]),'interpolated':bool(interpolated[index])}
        available=[points[k] for k in ['spine_front','spine_mid','spine_rear'] if points[k]]
        if available and not points['body_center']:
            points['body_center']={'x':sum(p['x'] for p in available)/len(available),'y':sum(p['y'] for p in available)/len(available),'confidence':min(p['confidence'] for p in available),'derived':True}
        frames.append({'time':float(t),'landmarks':points})
    result=PoseSequence.model_validate({'schema':'immortal.pose/v1','coordinate_system':'normalized_image','depth_source':'not-measured',
        'provenance':{'method':method,'video_sha256':file_hash(video),'model_sha256':model_hash,'configuration_sha256':configuration_hash,'tracking_output_sha256':tracking_hash,'confidence_threshold':threshold,
                      'maximum_interpolation_gap_seconds':max_gap,'smoothing':'Savitzky-Golay, contiguous observed/short-interpolated spans',
                      'landmarks_present':list(processed),'measured_dimensions':2,'depth':'Not observed. Frontend ground-plane lifting is an estimate.'},'frames':frames})
    Path(output).write_bytes(canonical(result.model_dump(by_alias=True)))
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--video',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--dlc-csv',type=Path);group.add_argument('--dlc-config',type=Path)
    group.add_argument('--sleap-predictions',type=Path);group.add_argument('--sleap-model',type=Path)
    p.add_argument('--mapping',type=Path);p.add_argument('--confidence',type=float,default=.5);p.add_argument('--max-gap',type=float,default=.25)
    p.add_argument('--model-artifact',type=Path,help='Exact trained weights file used by the selected tracker; recorded by SHA-256')
    args=p.parse_args();metadata=video_metadata(args.video)
    mapping=json.loads(args.mapping.read_text()) if args.mapping else {}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    if args.dlc_config:
        import deeplabcut
        deeplabcut.analyze_videos(str(args.dlc_config),[str(args.video)],save_as_csv=True,destfolder=str(args.output.parent))
        candidates=list(args.output.parent.glob(args.video.stem+'*DLC*.csv'))
        if len(candidates)!=1:raise RuntimeError('Select the exact generated CSV with --dlc-csv; multiple/no outputs found')
        args.dlc_csv=candidates[0]
    if args.sleap_model:
        target=args.output.with_suffix('.slp')
        subprocess.run(['sleap-track',str(args.video),'--model',str(args.sleap_model),'--output',str(target)],check=True)
        args.sleap_predictions=target
    if args.dlc_csv:tracks=dlc_tracks(args.dlc_csv,metadata,mapping);method='DeepLabCut output import'
    else:tracks=sleap_tracks(args.sleap_predictions,metadata,mapping);method='SLEAP output import'
    export(args.video,tracks,method,args.output,args.confidence,args.max_gap,metadata,
           file_hash(args.model_artifact) if args.model_artifact else None,
           file_hash(args.dlc_config) if args.dlc_config else None,
           file_hash(args.dlc_csv or args.sleap_predictions))
    print(f'Exported {metadata["frames"]} timestamped frames to {args.output}. Depth was not measured.')


if __name__=='__main__':main()
