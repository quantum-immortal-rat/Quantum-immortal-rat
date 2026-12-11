import json
from collections import Counter
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from backend.settings import Settings
from backend.db import Database
from backend.models import QuantumJob,QuantumBit
from sqlalchemy import select
from quantum.hardware import collect,circuit
from verification.hashing import file_hash


def test_hardware_ingestion_is_idempotent_and_bell_is_not_entropy(tmp_path):
    settings=Settings(_env_file=None,storage=tmp_path/'data',database_url='sqlite:///'+str(tmp_path/'db'))
    db=Database(settings.database_url);db.initialize();memory=['00','11','10','01']*32
    with db.session() as s:
        j=QuantumJob(kind='hadamard',qubits=2,shots=128,status='submitted',remote_id='TEST_NOT_AN_IBM_JOB');s.add(j);s.flush();id=j.id
    result=SimpleNamespace(data=SimpleNamespace(meas=SimpleNamespace(get_bitstrings=lambda:memory,get_counts=lambda:dict(Counter(memory)))))
    class Result(list): metadata={}
    backend=SimpleNamespace(name='TEST_ONLY_FAKE_BACKEND',configuration=lambda:SimpleNamespace(simulator=False))
    remote=SimpleNamespace(status=lambda:'DONE',backend=lambda:backend,result=lambda:Result([result]),metrics=lambda:{'timestamps':{'TEST_ONLY':'synthetic SDK contract fixture'},'usage':{'quantum_seconds':.1}})
    with patch('quantum.hardware.service',return_value=SimpleNamespace(job=lambda _:remote)):
        collect(db,settings,id);collect(db,settings,id)
    with db.session() as s:
        j=s.get(QuantumJob,id);bits=s.scalars(select(QuantumBit)).all()
        assert j.status=='completed' and file_hash(j.raw_path)==j.result_hash and len(bits)==128
        assert json.loads(open(j.raw_path).read())['counts']==dict(Counter(memory))
    with db.session() as s:
        j=QuantumJob(kind='bell',qubits=2,shots=128,status='submitted',remote_id='TEST_BELL_ONLY');s.add(j);s.flush();bell_id=j.id
    with patch('quantum.hardware.service',return_value=SimpleNamespace(job=lambda _:remote)):collect(db,settings,bell_id)
    with db.session() as s:assert not s.scalars(select(QuantumBit).where(QuantumBit.job_id==bell_id)).all()


def test_simulator_rejected_and_no_fallback(tmp_path):
    settings=Settings(_env_file=None,storage=tmp_path/'data',database_url='sqlite:///'+str(tmp_path/'db'))
    db=Database(settings.database_url);db.initialize()
    with db.session() as s:
        j=QuantumJob(kind='hadamard',qubits=2,shots=128,status='submitted',remote_id='TEST');s.add(j);s.flush();id=j.id
    remote=SimpleNamespace(status=lambda:'DONE',backend=lambda:SimpleNamespace(configuration=lambda:SimpleNamespace(simulator=True)))
    with patch('quantum.hardware.service',return_value=SimpleNamespace(job=lambda _:remote)):
        with pytest.raises(RuntimeError,match='Hardware-only'):collect(db,settings,id)
    with pytest.raises(ValueError):circuit('bell',4)
