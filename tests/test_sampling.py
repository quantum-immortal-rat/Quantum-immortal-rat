import pytest
from quantum.sampling import extract,uniform,categorical,NeedEntropy
from verification.hashing import event_hash,verify_chain


def test_extraction_and_rejected_pairs():
    assert extract(['00','11'])==[
      {'value':0,'provenance':{'shots':[0,1],'qubit':0,'extractor':'von-neumann-v1'}},
      {'value':0,'provenance':{'shots':[0,1],'qubit':1,'extractor':'von-neumann-v1'}}]
    assert extract(['00','00','11','11'])==[]
    assert [b['value'] for b in extract(['1','0'])]==[1]


def test_exact_uniform_rejects_out_of_range():
    bits=iter([1,1,0,1])
    assert uniform(3,lambda:next(bits))==1  # reject 3, accept 1
    assert categorical([0,1],lambda:0)==1
    with pytest.raises(ValueError):categorical([float('nan')],lambda:0)
    with pytest.raises(NeedEntropy):uniform(3,lambda:1)


def test_event_tampering():
    payload={'state':'exploring'}
    e={'specimen_id':'s','sequence':1,'kind':'decision','payload':payload,'previous_hash':'0'*64}
    e['hash']=event_hash('s',1,'decision',payload,'0'*64)
    assert verify_chain([e])['valid']
    e['payload']={'state':'sleeping'}
    assert not verify_chain([e])['valid']
