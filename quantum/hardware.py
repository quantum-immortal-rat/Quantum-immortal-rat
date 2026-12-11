"""Server-side IBM hardware adapter. Never loads saved accounts or a simulator."""
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
import time
from sqlalchemy import select
from backend.models import QuantumJob,QuantumBit
from quantum.sampling import extract
from verification.hashing import canonical,file_hash


def service(settings):
    if not settings.ibm_api_key.get_secret_value() or not settings.ibm_instance:
        raise RuntimeError('IBM credentials and an explicit instance CRN are required')
    from qiskit_ibm_runtime import QiskitRuntimeService
    client=QiskitRuntimeService(channel='ibm_quantum_platform',token=settings.ibm_api_key.get_secret_value(),
                               instance=settings.ibm_instance,plans_preference=[settings.ibm_plan])
    matches=[i for i in client.instances() if i['crn']==settings.ibm_instance]
    if len(matches)!=1 or matches[0]['plan']!=settings.ibm_plan:
        raise RuntimeError('Instance plan does not match configured plan; no fallback instance is permitted')
    return client


def circuit(kind,qubits):
    from qiskit import QuantumCircuit
    qc=QuantumCircuit(qubits)
    if kind=='hadamard':
        for index in range(qubits):qc.h(index)
    elif kind=='bell' and qubits==2:qc.h(0);qc.cx(0,1)
    else:raise ValueError('Bell demonstrations require exactly two qubits')
    qc.measure_all();return qc


def submit(database,settings,job_id):
    from qiskit import qasm3
    from qiskit.transpiler import generate_preset_pass_manager
    from qiskit_ibm_runtime.executor_sampler import Sampler
    client=service(settings)
    with database.session() as session:
        job=session.get(QuantumJob,job_id)
        kind,qubits,shots,requested=job.kind,job.qubits,job.shots,job.backend
    tag='immortal:'+job_id
    # Reconcile a previous request if a network failure occurred after submission.
    previous=client.jobs(limit=10,job_tags=[tag])
    if previous:
        if len(previous)>1:raise RuntimeError('Multiple IBM jobs share this request tag; manual reconciliation required')
        remote=previous[0];backend=remote.backend()
    else:
        backend=client.backend(requested,instance=settings.ibm_instance) if requested else client.least_busy(simulator=False,operational=True,min_num_qubits=qubits,instance=settings.ibm_instance)
        if backend.configuration().simulator:raise RuntimeError('A simulator cannot supply production measurements')
        qc=circuit(kind,qubits)
        isa=generate_preset_pass_manager(backend=backend,optimization_level=1).run(qc)
        sampler=Sampler(mode=backend,options={'max_execution_time':60,'environment':{'job_tags':[tag,'IMMORTAL-RAT']}})
        remote=sampler.run([isa],shots=shots)
    with database.session() as session:
        job=session.get(QuantumJob,job_id);job.remote_id=remote.job_id();job.backend=backend.name;job.status='submitted'
        job.metadata_json={'requested_at':job.created_at,'submitted_at':time.time(),'instance_plan':settings.ibm_plan,
                           'circuit_qasm':qasm3.dumps(circuit(kind,qubits)),
                           'circuit_text':str(circuit(kind,qubits).draw(output='text')),
                           'measurement_source':'new IBM hardware job','max_execution_time_seconds':60}


def collect(database,settings,job_id):
    from qiskit import qasm3
    client=service(settings)
    with database.session() as session:
        job=session.get(QuantumJob,job_id)
        if not job.remote_id or job.status=='completed':return
        remote_id,kind,qubits,shots=job.remote_id,job.kind,job.qubits,job.shots
    remote=client.job(remote_id);raw_status=remote.status();status=getattr(raw_status,'name',str(raw_status)).lower()
    if status not in ['done','completed']:
        with database.session() as session:
            job=session.get(QuantumJob,job_id);job.status=status
            if status in ['error','cancelled','canceled']:job.error='IBM job ended with '+status
        return
    backend=remote.backend()
    if backend.configuration().simulator:raise RuntimeError('Hardware-only source invariant failed')
    result=remote.result();memory=result[0].data.meas.get_bitstrings();counts=result[0].data.meas.get_counts()
    if len(memory)!=shots or dict(Counter(memory))!=counts or any(len(s)!=qubits for s in memory):
        raise RuntimeError('IBM measurement shape/count consistency check failed')
    metrics=remote.metrics()
    payload={'schema':'immortal.quantum/v1','source':'ibm-hardware','job_id':remote_id,'backend':backend.name,
             'kind':kind,'qubits':qubits,'shots':shots,'memory_qn_to_q0':memory,'counts':counts,
             'retrieved_at':datetime.now(timezone.utc).isoformat(),'timestamps':metrics.get('timestamps',{}),
             'usage':metrics.get('usage',{}),'circuit_qasm':qasm3.dumps(circuit(kind,qubits)),
             'note':'Result hash verifies this stored record. It is not an independent IBM cryptographic attestation.'}
    path=settings.storage/'quantum'/f'{job_id}.json';path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(canonical(payload));result_hash=file_hash(path)
    extracted=extract(memory) if kind=='hadamard' else []
    mean=sum(int(b) for s in memory for b in s)/(shots*qubits)
    with database.session() as session:
        job=session.scalar(select(QuantumJob).where(QuantumJob.id==job_id).with_for_update())
        if job.status=='completed':return
        job.status='completed';job.backend=backend.name;job.raw_path=str(path.resolve());job.result_hash=result_hash
        job.metadata_json={**job.metadata_json,'counts':counts,'raw_one_fraction':mean,'raw_bits':shots*qubits,
                           'extracted_bits':len(extracted),'extractor':'von-neumann-v1' if kind=='hadamard' else 'not used; correlated Bell demo',
                           'timestamps':payload['timestamps'],'hardware_usage':payload['usage'],'retrieved_at':payload['retrieved_at'],
                           'bias_note':'Von Neumann extraction reduces stationary independent bias; correlated hardware noise can remain.'}
        for offset,item in enumerate(extracted):session.add(QuantumBit(job_id=job.id,offset=offset,**item))
