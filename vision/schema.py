from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

LANDMARKS=['nose','ear_left','ear_right','head','spine_front','spine_mid','spine_rear',
           'front_left_paw','front_right_paw','hind_left_paw','hind_right_paw',
           'tail_base',*[f'tail_{i}' for i in range(1,7)],'body_center']


class Point(BaseModel):
    model_config=ConfigDict(allow_inf_nan=False,extra='forbid')
    x:float=Field(ge=0,le=1)
    y:float=Field(ge=0,le=1)
    confidence:float=Field(ge=0,le=1)
    interpolated:bool=False
    derived:bool=False


class Frame(BaseModel):
    model_config=ConfigDict(allow_inf_nan=False,extra='forbid')
    time:float=Field(ge=0)
    landmarks:dict[str,Point|None]


class PoseSequence(BaseModel):
    model_config=ConfigDict(allow_inf_nan=False,extra='forbid')
    schema_version:Literal['immortal.pose/v1']=Field(default='immortal.pose/v1',alias='schema')
    coordinate_system:Literal['normalized_image']='normalized_image'
    depth_source:Literal['not-measured','estimated-ground-plane']='not-measured'
    provenance:dict
    frames:list[Frame]=Field(min_length=2,max_length=2_000_000)

    @model_validator(mode='after')
    def timestamps(self):
        if any(b.time<=a.time for a,b in zip(self.frames,self.frames[1:])):
            raise ValueError('Pose timestamps must be strictly increasing')
        if not self.provenance.get('method'):
            raise ValueError('Pose provenance must identify the measurement method')
        return self
