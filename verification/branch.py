"""Offline branch audit: integrity, raw-measurement mapping and exact sampler replay.

This is consistency verification, not independent IBM hardware attestation.
"""
from collections import Counter
from quantum.sampling import extract, categorical, uniform
from verification.hashing import digest, verify_chain


def verify_bundle(bundle):
    errors = []
    def check(condition, message):
        if not condition:
            errors.append(message)
    try:
        check(bundle['schema'] == 'immortal.branch-audit/v1', 'Unsupported audit schema')
        specimen_id = bundle['specimen_id']
        events = bundle['events']
        chain = verify_chain(events)
        check(chain['valid'], 'Invalid event hash chain')
        check(chain.get('head_hash') == bundle['head_hash'], 'Head hash mismatch')
        check(all(e['specimen_id'] == specimen_id for e in events), 'Mixed specimen event stream')
        if events and events[0]['kind'] == 'cloned':
            origin = events[0]['payload']
            check(digest(origin['inherited_state']) == origin['state_sha256'], 'Origin snapshot mismatch')
            check(origin['independent_stream_id'] == specimen_id, 'Wrong branch stream identity')
        records = {}
        for record in bundle['hardware_records']:
            raw = record['raw']
            check(record['id'] not in records, 'Duplicate hardware record')
            check(record['kind'] == 'hadamard' and record['source'] == 'ibm-hardware'
                  and record['status'] == 'completed', 'Ineligible entropy source')
            check(digest(raw) == record['sha256'], 'Hardware record hash mismatch')
            check(raw['source'] == 'ibm-hardware' and raw['kind'] == 'hadamard', 'Raw record source mismatch')
            check(raw['job_id'] == record['remote_id'], 'Remote job ID mismatch')
            memory = raw['memory_qn_to_q0']
            check(len(memory) == raw['shots'] and dict(Counter(memory)) == raw['counts'], 'Raw count/memory mismatch')
            records[record['id']] = (record, extract(memory))
        bits = {}
        offsets = set()
        for bit in bundle['measurements']:
            check(bit['id'] not in bits, 'Duplicate measurement ID')
            check(bit['specimen_id'] == specimen_id, 'Measurement assigned to another branch')
            offset = (bit['job_id'], bit['offset'])
            check(offset not in offsets, 'Reused extraction offset')
            offsets.add(offset)
            record, extracted = records[bit['job_id']]
            expected = extracted[bit['offset']] if 0 <= bit['offset'] < len(extracted) else None
            check(expected is not None and bit['value'] == expected['value']
                  and bit['provenance'] == expected['provenance'], 'Extracted measurement does not match raw shots')
            bits[bit['id']] = bit
        consumed = []
        replayed = 0
        for event in events:
            if event['kind'] != 'quantum_behavior_decision':
                continue
            p = event['payload']
            ids = p['bit_ids']
            consumed.extend(ids)
            draw = [bits[i] for i in ids]
            check(all(b['decision_id'] == p['decision_id'] for b in draw), 'Decision ownership mismatch')
            check(set(p['job_ids']) == {b['job_id'] for b in draw}, 'Decision job set mismatch')
            values = [b['value'] for b in draw]
            sampling = p['sampling']
            check(sampling['algorithm'] == 'integer-rejection-v1', 'Unsupported sampler')
            check(digest(values) == sampling['entropy_values_sha256'], 'Entropy value digest mismatch')
            cursor = 0
            def read():
                nonlocal cursor
                value = values[cursor]
                cursor += 1
                return value
            state_index = categorical(p['probabilities'], read)
            clip_index = uniform(sampling['candidate_count'], read)
            check(cursor == len(values), 'Undeclared or unconsumed decision bits')
            check(state_index == sampling['state_index'] and p['class_order'][state_index] == p['state'], 'Replayed behavior differs')
            check(clip_index == sampling['candidate_index'], 'Replayed clip index differs')
            for source in p['hardware_sources']:
                record = records[source['job_id']][0]
                check(source['record_sha256'] == record['sha256'] and source['remote_id'] == record['remote_id'], 'Decision source record mismatch')
            replayed += 1
        check(len(consumed) == len(set(consumed)), 'Measurement reused across decisions')
        check(set(consumed) == set(bits), 'Consumption does not match event history')
        return {'valid': not errors, 'errors': errors, 'replayed_decisions': replayed,
                'consumed_measurements': len(consumed),
                'scope': 'Internal consistency and exact classical sampler replay; not independent hardware attestation'}
    except (KeyError, TypeError, ValueError, IndexError, StopIteration) as error:
        return {'valid': False, 'errors': errors + ['Malformed or incomplete audit bundle: ' + type(error).__name__]}
