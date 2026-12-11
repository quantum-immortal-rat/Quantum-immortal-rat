import numpy as np
import pytest
from vision.preprocess import smooth_track
from vision.schema import PoseSequence


def test_occlusion_interpolation_is_bounded():
    t=np.arange(8)/10
    xy=np.array([[0,0],[.1,.1],[np.nan,np.nan],[.3,.3],[np.nan,np.nan],[np.nan,np.nan],[np.nan,np.nan],[.7,.7]])
    coordinates,confidence,interpolated=smooth_track(t,xy,[1,1,0,1,0,0,0,1],max_gap=.25,window=1)
    assert coordinates[2,0]==pytest.approx(.2)
    assert interpolated[2] and confidence[2]<1
    assert np.isnan(coordinates[4:7]).all() and not interpolated[4:7].any()


def test_schema_rejects_fabricated_depth_and_nonmonotonic_time():
    p={'schema':'immortal.pose/v1','coordinate_system':'normalized_image','depth_source':'exact-3d',
       'provenance':{'method':'test'},'frames':[{'time':0,'landmarks':{}},{'time':.1,'landmarks':{}}]}
    with pytest.raises(ValueError):PoseSequence.model_validate(p)
    p['depth_source']='not-measured';p['frames'][1]['time']=0
    with pytest.raises(ValueError):PoseSequence.model_validate(p)
