import json
import numpy as np
from behavior.temporal import train,load,predict,STATES
from verification.hashing import file_hash


def test_training_has_real_heldout_metrics_and_safe_checkpoint(tmp_path):
    frames=[]
    for i in range(220):
        frames.append({'time':i/10,'landmarks':{'body_center':{'x':.4+.05*np.sin(i/10),'y':.5,'confidence':1},'nose':{'x':.4+.05*np.sin(i/10),'y':.45,'confidence':1}}})
    path=tmp_path/'pose.json';path.write_text(json.dumps({'schema':'immortal.pose/v1','coordinate_system':'normalized_image','depth_source':'not-measured','provenance':{'method':'synthetic unit-test fixture, not research data'},'frames':frames}))
    source={'video_id':'test-only','pose_path':str(path),'annotations':[{'start':0,'end':22,'state':'walking','reviewed':True}]}
    checkpoint=tmp_path/'test.pt';manifest,report=train([source],checkpoint,epochs=1,window=4)
    assert report['partitions']['test']>=4 and not report['evaluated_on_training_data']
    assert sum(report['confusion_matrix'][0])==report['samples']
    model,data=load(checkpoint,file_hash(checkpoint));prediction=predict(model,data,[])
    assert sum(prediction['probabilities'])==1 and manifest['supported_states']==['walking']
    assert prediction['probabilities'][STATES.index('walking')]==1
