"""Pin a completed QRAT experiment; never snapshot a pending job or test fixture."""
from pathlib import Path
import json
from quantum.telemetry_record import validate_record

ROOT=Path(__file__).resolve().parents[1]


def main():
    source=ROOT/'.data/dashboard-latest.json'
    record=validate_record(json.loads(source.read_text(encoding='utf-8')))
    job=record['experiment']['hardware_job_id']
    if not job.startswith('d') or 'test' in job.lower():
        raise ValueError('A retrieved production IBM job is required')
    folder=ROOT/'frontend/public/quantum';folder.mkdir(exist_ok=True)
    (folder/'latest.json').write_text(json.dumps(record,separators=(',',':')),encoding='utf-8')
    print('Pinned completed QRAT experiment:',job,record['hash'])


if __name__=='__main__':main()
