"""Validate a six-setting hardware experiment before displaying its results."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json

FILES = ['bell-z.qasm', 'bell-x.qasm', 'chsh-a0-b0.qasm',
         'chsh-a0-b1.qasm', 'chsh-a1-b0.qasm', 'chsh-a1-b1.qasm']


def normalize(remote):
    backend = remote.backend()
    if backend.configuration().simulator:
        raise ValueError('Physical hardware required')
    result = remote.result()
    if len(result) != 6:
        raise ValueError('Expected six telemetry settings')
    settings = []
    for name, pub in zip(FILES, result):
        memory = pub.data.meas.get_bitstrings()
        counts = pub.data.meas.get_counts()
        if (not 128 <= len(memory) <= 8192
                or any(len(s) != 2 or set(s) - {'0', '1'} for s in memory)
                or dict(Counter(memory)) != counts):
            raise ValueError('Shot/count validation failed')
        settings.append({'circuit': name, 'memory_q1q0': memory,
                         'counts_q1q0': counts, 'shots': len(memory)})
    if len({s['shots'] for s in settings}) != 1:
        raise ValueError('Inconsistent shot count')
    metrics=remote.metrics()
    public_metrics={key:metrics[key] for key in ['timestamps','usage','circuits_execution_time_ns','qiskit_version'] if key in metrics}
    return {'mode': 'ibm_quantum_hardware', 'project': 'Quantum Immortal Rat ($QRAT)',
            'project_id': 'quantum-immortal-rat',
            'hardware_job_id': remote.job_id(), 'backend': backend.name,
            'retrieved_at': datetime.now(timezone.utc).isoformat(),
            'shots_per_setting': settings[0]['shots'],
            'same_basis_z': settings[0], 'same_basis_x': settings[1],
            'chsh': {'settings': settings[2:]}, 'metrics': public_metrics,
            'scope': 'Real two-qubit quantum telemetry, separate from measured rat motion and independent-behavior entropy.'}


def validate_record(record):
    """Reject corrupted/ineligible saved data before using it as a durable fallback."""
    raw=record['raw']
    if not isinstance(raw,str) or hashlib.sha256(raw.encode()).hexdigest()!=record['hash']:
        raise ValueError('Telemetry record hash mismatch')
    experiment=json.loads(raw)
    if (experiment.get('mode')!='ibm_quantum_hardware'
            or experiment.get('project_id')!='quantum-immortal-rat'
            or not experiment.get('hardware_job_id') or not experiment.get('backend')):
        raise ValueError('QRAT hardware provenance required')
    settings=[experiment['same_basis_z'],experiment['same_basis_x'],*experiment['chsh']['settings']]
    if len(settings)!=6:
        raise ValueError('Six settings required')
    for name,setting in zip(FILES,settings):
        memory=setting['memory_q1q0']
        if (setting['circuit']!=name or not 128<=len(memory)<=8192
                or any(not isinstance(bit,str) or len(bit)!=2 or set(bit)-{'0','1'} for bit in memory)
                or dict(Counter(memory))!=setting['counts_q1q0']):
            raise ValueError('Saved count/memory validation failed')
    if len({len(s['memory_q1q0']) for s in settings})!=1:
        raise ValueError('Inconsistent shot counts')
    return {'experiment':experiment,'raw':raw,'hash':record['hash']}
