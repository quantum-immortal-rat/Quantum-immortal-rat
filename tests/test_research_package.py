"""The standalone release checker must reject edited public measurement records."""
import hashlib
import importlib.util
import json
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('research_verify', ROOT/'scripts/research_verify.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


@pytest.mark.parametrize('repair_hash', [False, True])
def test_research_checker_rejects_tampered_counts(tmp_path, repair_hash):
    envelope = json.loads((ROOT/'frontend/public/quantum/latest.json').read_text('utf-8'))
    experiment = json.loads(envelope['raw'])
    experiment['same_basis_z']['counts_q1q0']['00'] += 1
    envelope['raw'] = json.dumps(experiment, separators=(',', ':'), sort_keys=True)
    if repair_hash:
        envelope['hash'] = hashlib.sha256(envelope['raw'].encode()).hexdigest()
    target = tmp_path/'frontend/public/quantum/latest.json'
    target.parent.mkdir(parents=True)
    target.write_text(json.dumps(envelope), encoding='utf-8')
    with pytest.raises(ValueError, match='Count/shot mismatch' if repair_hash else 'Raw record hash mismatch'):
        checker.verify(tmp_path)
