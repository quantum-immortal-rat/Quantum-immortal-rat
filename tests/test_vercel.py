import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace


def adapter():
    path = Path(__file__).resolve().parents[1] / 'deploy/vercel/api/index.py'
    spec = importlib.util.spec_from_file_location('vercel_adapter_test', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_missing_credentials_do_not_claim_connected(monkeypatch):
    monkeypatch.delenv('IMMORTAL_IBM_API_KEY', raising=False)
    monkeypatch.delenv('IMMORTAL_IBM_INSTANCE', raising=False)
    data = adapter().telemetry()
    assert data['status']['connected'] is False
    assert data['status']['state'] == 'credentials-required'
    assert data['latest'] is None


def test_sdk_failure_preserves_last_record_and_hides_secrets(monkeypatch):
    import qiskit_ibm_runtime
    monkeypatch.setenv('IMMORTAL_IBM_API_KEY', 'test-secret-must-not-leak')
    monkeypatch.setenv('IMMORTAL_IBM_INSTANCE', 'test-instance')
    def fail(**kwargs):
        raise RuntimeError('test-secret-must-not-leak')
    monkeypatch.setattr(qiskit_ibm_runtime, 'QiskitRuntimeService', fail)
    module = adapter()
    previous = {'experiment': {'hardware_job_id': 'last-good-test'}}
    module._cached = {'latest': previous}
    data = module.telemetry()
    assert data['latest'] == previous
    assert data['status']['connected'] is False
    assert 'test-secret-must-not-leak' not in json.dumps(data)


def test_connected_reader_filters_rat_jobs_without_submitting(monkeypatch):
    import qiskit_ibm_runtime
    monkeypatch.setenv('IMMORTAL_IBM_API_KEY', 'test-key')
    monkeypatch.setenv('IMMORTAL_IBM_INSTANCE', 'test-instance')
    monkeypatch.setenv('IMMORTAL_IBM_PLAN', 'open')
    calls = []
    def jobs(**kwargs):
        calls.append(kwargs)
        return []
    client = SimpleNamespace(instances=lambda: [{'crn': 'test-instance', 'plan': 'open'}], jobs=jobs)
    monkeypatch.setattr(qiskit_ibm_runtime, 'QiskitRuntimeService', lambda **kwargs: client)
    module = adapter()
    data = module.telemetry()
    assert data['status']['connected'] is True
    assert data['latest'] is None
    assert calls[0]['job_tags'] == ['IMMORTAL-RAT-TELEMETRY-v1']
    module.telemetry()
    assert len(calls) == 1  # Repeated visitors share a bounded read cache.
