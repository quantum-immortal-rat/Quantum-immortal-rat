"""Validate a six-setting hardware experiment before displaying its results."""
from collections import Counter
from datetime import datetime, timezone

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
    return {'mode': 'ibm_quantum_hardware', 'project': 'IMMORTAL RAT',
            'hardware_job_id': remote.job_id(), 'backend': backend.name,
            'retrieved_at': datetime.now(timezone.utc).isoformat(),
            'shots_per_setting': settings[0]['shots'],
            'same_basis_z': settings[0], 'same_basis_x': settings[1],
            'chsh': {'settings': settings[2:]}, 'metrics': remote.metrics(),
            'scope': 'Real two-qubit quantum telemetry, separate from measured rat motion and independent-behavior entropy.'}
