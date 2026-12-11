from collections import Counter
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from pydantic import SecretStr
from quantum import dashboard_sync as dashboard


def test_normalize_validates_all_six_recorded_settings():
    source=json.loads((Path(__file__).resolve().parents[1]/'tests/fixtures/telemetry.json').read_text())
    settings=[source['same_basis_z'],source['same_basis_x'],*source['chsh']['settings']]
    pubs=[]
    for setting in settings:
        memory=setting['memory_q1q0'];counts=setting['counts_q1q0']
        meas=SimpleNamespace(get_bitstrings=lambda m=memory:m,get_counts=lambda c=counts:c)
        pubs.append(SimpleNamespace(data=SimpleNamespace(meas=meas)))
    backend=SimpleNamespace(name='test-fixture-not-hardware',configuration=lambda:SimpleNamespace(simulator=False))
    remote=SimpleNamespace(backend=lambda:backend,result=lambda:pubs,job_id=lambda:'test-fixture',metrics=lambda:{'test_only':True})
    normalized=dashboard.normalize(remote)
    assert normalized['same_basis_z']['counts_q1q0']==dict(Counter(settings[0]['memory_q1q0']))
    pubs[-1].data.meas.get_counts=lambda:{'00':1024}
    with pytest.raises(ValueError,match='validation'):dashboard.normalize(remote)
    backend.configuration=lambda:SimpleNamespace(simulator=True)
    with pytest.raises(ValueError,match='Physical'):dashboard.normalize(remote)


def test_connection_failure_preserves_last_completed_result(tmp_path,monkeypatch):
    monkeypatch.setattr(dashboard,'ROOT',tmp_path)
    monkeypatch.setattr(dashboard,'Settings',lambda:SimpleNamespace(ibm_api_key=SecretStr('test-only'),ibm_instance='test-only'))
    folder=tmp_path/'.data';folder.mkdir();latest=folder/'dashboard-latest.json'
    previous='{"experiment":{"hardware_job_id":"last-good-test"}}';latest.write_text(previous)
    class Offline:
        def jobs(self,**kwargs):raise ConnectionError('test-only network failure')
    dashboard.cycle(Offline())
    assert latest.read_text()==previous
    status=json.loads((folder/'dashboard-status.json').read_text())
    assert status['connected'] is False and status['state']=='connection-error'
