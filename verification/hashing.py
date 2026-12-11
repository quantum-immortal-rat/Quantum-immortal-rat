import hashlib
import json
from pathlib import Path


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode('utf-8')


def digest(value): return hashlib.sha256(canonical(value)).hexdigest()


def file_hash(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024), b''): h.update(block)
    return h.hexdigest()


def event_hash(specimen_id, sequence, kind, payload, previous_hash):
    return digest({'specimen_id':specimen_id,'sequence':sequence,'kind':kind,'payload':payload,'previous_hash':previous_hash})


def verify_chain(events):
    previous='0'*64
    for sequence,e in enumerate(events,1):
        if 'created_at' in e and e['payload'].get('recorded_at')!=e['created_at']:
            return {'valid':False,'failed_sequence':sequence,'reason':'event timestamp mismatch'}
        if e['sequence']!=sequence or e['previous_hash']!=previous:
            return {'valid':False,'failed_sequence':sequence,'reason':'sequence or previous hash mismatch'}
        if event_hash(e['specimen_id'],sequence,e['kind'],e['payload'],previous)!=e['hash']:
            return {'valid':False,'failed_sequence':sequence,'reason':'event hash mismatch'}
        previous=e['hash']
    return {'valid':True,'events':len(events),'head_hash':previous}
