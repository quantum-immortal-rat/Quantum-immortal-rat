"""Read-only Vercel telemetry. Credentials are runtime environment variables."""
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler
import hashlib
import json
import os
import threading
import time
from urllib.parse import parse_qs, urlsplit
from pathlib import Path

from quantum.telemetry_record import normalize, validate_record

TAG = 'IMMORTAL-RAT-TELEMETRY-v1'
_lock = threading.Lock()
_cached = None
_expires = 0
SNAPSHOT=Path(__file__).resolve().parents[1]/'config/telemetry-latest.json'


def saved_record():
    try:
        return validate_record(json.loads(SNAPSHOT.read_text(encoding='utf-8')))
    except (OSError,ValueError,KeyError,TypeError):
        return None


def telemetry():
    global _cached, _expires
    with _lock:
        if _cached is not None and time.time() < _expires:
            return _cached
        status = {'connected': False, 'state': 'credentials-required',
                  'checked_at': datetime.now(timezone.utc).isoformat(),
                  'message': 'Server-side IBM credentials are required.'}
        latest = (_cached.get('latest') if _cached else None) or saved_record()
        key = os.environ.get('IMMORTAL_IBM_API_KEY', '')
        instance = os.environ.get('IMMORTAL_IBM_INSTANCE', '')
        if key and instance:
            try:
                from qiskit_ibm_runtime import QiskitRuntimeService
                plan = os.environ.get('IMMORTAL_IBM_PLAN', 'open')
                client = QiskitRuntimeService(channel='ibm_quantum_platform',
                                             token=key, instance=instance,
                                             plans_preference=[plan])
                instances = [i for i in client.instances() if i['crn'] == instance]
                if len(instances) != 1 or instances[0]['plan'] != plan:
                    raise ValueError('Instance plan mismatch')
                jobs = client.jobs(limit=10, instance=instance,
                                   job_tags=[TAG], descending=True)
                status.update(connected=True, state='connected',
                              message='IBM connected. Awaiting a completed IMMORTAL RAT experiment.' if not latest else 'IBM connected. Project measurements verified.')
                for remote in jobs:
                    state = remote.status()
                    state = str(getattr(state, 'name', state)).lower()
                    if remote is jobs[0]:
                        status.update(state=state, job_id=remote.job_id())
                    if state not in ['done', 'completed']:
                        continue
                    if not latest or latest['experiment']['hardware_job_id'] != remote.job_id():
                        experiment = normalize(remote)
                        raw = json.dumps(experiment, sort_keys=True, separators=(',', ':'), allow_nan=False)
                        latest = {'experiment': experiment, 'raw': raw,
                                  'hash': hashlib.sha256(raw.encode()).hexdigest()}
                    break
            except Exception:
                # SDK exceptions can contain credentials or private account data.
                status.update(connected=False, state='connection-error',
                              message='IBM refresh unavailable. Last verified record retained.')
        _cached = {'latest': latest, 'status': status}
        _expires = time.time() + 30
        return _cached


class handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        query = parse_qs(urlsplit(self.path).query)
        route = query.get('route', ['telemetry'])[0]
        code = 200
        extra = {}
        if route == 'observatory':
            config = Path(__file__).resolve().parents[1] / 'config/observatory.json'
            data = {**json.loads(config.read_text()), 'server_time': time.time()}
        elif route == 'health':
            data = {'status': 'ok', 'service': 'immortal-rat',
                    'deployment': 'vercel',
                    'capabilities': {'video': True, 'reference_pose': True,
                                     'ibm_telemetry': True,
                                     'specimen_runtime': False},
                    'hardware_credentials_configured': bool(os.environ.get('IMMORTAL_IBM_API_KEY') and os.environ.get('IMMORTAL_IBM_INSTANCE'))}
        elif route in ['telemetry', 'raw']:
            data = telemetry()
            if route == 'raw':
                latest = data.get('latest')
                if latest:
                    data = latest['raw']
                    extra['X-Content-SHA256'] = latest['hash']
                else:
                    code, data = 404, {'error': 'No completed rat telemetry experiment yet'}
        else:
            code, data = 503, {'detail': 'Specimen persistence, learning and independent behavior require the separate FastAPI/PostgreSQL worker deployment. Connect its HTTPS URL in Operator connection.'}
        body = (data if isinstance(data, str) else json.dumps(data, separators=(',', ':'))).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        for name, value in extra.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        body = b'{"detail":"This Vercel deployment provides read-only IBM telemetry. Connect the persistent specimen backend for operator actions."}'
        self.send_response(503)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
