"""Read genuine IBM telemetry and publish only completed, validated records.

Run persistently: python -m quantum.dashboard_sync
Submit one Open Plan demonstration: python -m quantum.dashboard_sync --submit-once
No automatic submissions, simulator fallback or random chart values.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import time
import requests
from backend.settings import Settings
from quantum.hardware import service
from quantum.telemetry_record import normalize,FILES
from verification.hashing import canonical

ROOT=Path(__file__).resolve().parents[1]
TAG='IMMORTAL-RAT-TELEMETRY-v1'


def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix('.tmp')
    temp.write_bytes(canonical(data));temp.replace(path)


def publish(payload):
    path=ROOT/'.data/dashboard-publisher.json'
    if not path.exists():return
    config=json.loads(path.read_text());headers={'Authorization':'Bearer '+config['token']}
    if config.get('site_access'):headers['OAI-Sites-Authorization']='Bearer '+config['site_access']
    response=requests.post(config['url']+'/api/update',json=payload,headers=headers,timeout=25)
    response.raise_for_status()


def submit_once():
    from qiskit import qasm3
    from qiskit.transpiler import generate_preset_pass_manager
    from qiskit_ibm_runtime.executor_sampler import Sampler
    settings=Settings();client=service(settings)
    pending=client.jobs(limit=5,instance=settings.ibm_instance,job_tags=[TAG],pending=True)
    if pending:raise RuntimeError('A telemetry job already exists; no duplicate submitted')
    circuits=[qasm3.load(str(ROOT/'quantum/circuits'/f)) for f in FILES]
    backend=client.least_busy(instance=settings.ibm_instance,simulator=False,operational=True,min_num_qubits=2)
    if backend.configuration().simulator:raise RuntimeError('Physical hardware required')
    isa=generate_preset_pass_manager(backend=backend,optimization_level=1).run(circuits)
    job=Sampler(mode=backend,options={'max_execution_time':60,'environment':{'job_tags':[TAG,'IMMORTAL-RAT']}}).run(isa,shots=1024)
    atomic(ROOT/'.data/dashboard-submission.json',{'job_id':job.job_id(),'backend':backend.name,'shots_per_setting':1024,'maximum_execution_seconds':60})
    print('Submitted telemetry job',job.job_id(),'on',backend.name)


def cycle(client=None):
    settings=Settings();status={'connected':False,'state':'credentials-required','checked_at':datetime.now(timezone.utc).isoformat(),'message':'Enter the IBM key in the local masked setup window.'}
    payload={}
    if settings.ibm_api_key.get_secret_value() and settings.ibm_instance:
        try:
            client=client or service(settings)
            jobs=client.jobs(limit=10,instance=settings.ibm_instance,job_tags=[TAG],descending=True)
            status.update(connected=True,state='connected',message='IBM connected. Keeping the last completed result until a newer telemetry job completes.')
            current_path=ROOT/'.data/dashboard-latest.json'
            current=json.loads(current_path.read_text()) if current_path.exists() else None
            for remote in jobs:
                raw_state=remote.status();state=str(getattr(raw_state,'name',raw_state)).lower()
                if remote is jobs[0]:status.update(state=state,job_id=remote.job_id())
                if state not in ['done','completed']:continue
                if current and current['experiment']['hardware_job_id']==remote.job_id():break
                experiment=normalize(remote);raw=canonical(experiment).decode();payload={'experiment':experiment,'raw':raw,'hash':hashlib.sha256(raw.encode()).hexdigest()}
                # This happens only after all six settings validate. A failure leaves the prior file intact.
                atomic(current_path,payload);break
            if not payload and current_path.exists():payload=json.loads(current_path.read_text())
        except Exception as error:
            client=None;status.update(connected=False,state='connection-error',message='IBM refresh failed ('+type(error).__name__+'). Last completed data retained.')
    atomic(ROOT/'.data/dashboard-status.json',status)
    try:publish({**payload,'status':status})
    except Exception:pass  # A network failure cannot erase either local or hosted last-good data.
    return client


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--submit-once',action='store_true');parser.add_argument('--once',action='store_true');args=parser.parse_args()
    if args.submit_once:submit_once();return
    client=None
    while True:
        client=cycle(client)
        if args.once:return
        time.sleep(60)


if __name__=='__main__':main()
