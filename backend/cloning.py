"""Transactional classical state forks with explicit quantum sampling provenance."""
import copy
from sqlalchemy import select
from backend.models import Specimen, LearnedModel, Event, QuantumBit, QuantumJob
from backend.runtime import append_event
from verification.hashing import digest

INHERITED = ('history', 'position', 'behavior')


def fork_batch(session, parent, *, count, name_prefix, mode, request_id):
    """Caller holds the parent row lock. A retry returns the same committed forks."""
    previous = session.scalar(select(Event).where(
        Event.specimen_id == parent.id, Event.kind == 'clone_batch_created',
        Event.payload['request_id'].as_string() == request_id))
    if previous:
        expected = previous.payload['request']
        if expected != {'count': count, 'name_prefix': name_prefix, 'mode': mode}:
            raise ValueError('Idempotency key was already used for a different clone request')
        return [session.get(Specimen, i) for i in previous.payload['clone_ids']], previous.payload, True
    model = session.get(LearnedModel, parent.model_id) if parent.model_id else None
    if mode == 'immortal':
        if model is None:
            raise ValueError('A trained model is required for independent quantum branches')
        from sqlalchemy import func
        eligible = session.scalar(select(func.count()).select_from(QuantumBit).join(QuantumJob).where(
            QuantumBit.decision_id.is_(None), QuantumJob.status == 'completed',
            QuantumJob.kind == 'hadamard', QuantumJob.source == 'ibm-hardware')) or 0
        if eligible < 20 * count:
            raise ValueError('Insufficient unconsumed Hadamard measurements for this cohort')
    state = {k: copy.deepcopy(v) for k, v in parent.state.items() if k in INHERITED}
    parent_head = parent.head_hash
    state_hash = digest(state)
    snapshots = {'parent_id': parent.id, 'parent_head_hash': parent_head,
                 'parent_sequence': parent.sequence, 'state_sha256': state_hash,
                 'model_id': parent.model_id, 'model_sha256': model.sha256 if model else None,
                 'video_id': parent.video_id, 'inherited_state': state}
    clones = []
    for index in range(count):
        clone = Specimen(name=f'{name_prefix} {index+1:02d}', parent_id=parent.id,
                         model_id=parent.model_id, video_id=parent.video_id,
                         mode=mode, state=copy.deepcopy(state))
        session.add(clone)
        session.flush()
        append_event(session, clone, 'cloned', {**copy.deepcopy(snapshots),
                     'batch_request_id': request_id, 'branch_index': index,
                     'independent_stream_id': clone.id, 'inherited_active_motion': False,
                     'entropy_policy': 'disjoint Hadamard bit rows consumed at decision commit'})
        clones.append(clone)
    payload = {**snapshots, 'request_id': request_id,
               'request': {'count': count, 'name_prefix': name_prefix, 'mode': mode},
               'clone_ids': [clone.id for clone in clones]}
    append_event(session, parent, 'clone_batch_created', payload)
    return clones, payload, False


def lineage(session, specimen):
    chain, seen = [], set()
    node = specimen
    while node:
        if node.id in seen or len(chain) >= 128:
            raise ValueError('Invalid or excessive specimen ancestry')
        seen.add(node.id)
        origin = session.scalar(select(Event).where(Event.specimen_id == node.id).order_by(Event.sequence).limit(1))
        chain.append({'id': node.id, 'name': node.name, 'parent_id': node.parent_id,
                      'head_hash': node.head_hash, 'sequence': node.sequence,
                      'origin': origin.payload if origin else None})
        node = session.get(Specimen, node.parent_id) if node.parent_id else None
    return list(reversed(chain))
