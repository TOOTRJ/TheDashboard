"""Prepared cooperative143-runtime stopped-prefix trial; never launch on import.

Forward derivative of frozen7519 driver; old harness and sealed inputs remain
unchanged. The app stays50f/142 onclosed6de while this owned child imports only
the separately pinned candidate143 tree. Separate explicit trial approval and
reviewed parent source/package pins are prerequisites to one900/1050s attempt.
"""
from __future__ import annotations

import asyncio
from collections import deque
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import resource
import socket
import stat
import sys
import time

from adapter import Refused, canonical, digest, fields, integer, need, open_inputs, sha256, strict_json

RUNTIME_SHA = 'a40ff2fefc4e46ba775c675c891df341687ef17f9c26238de024ddfd1707807e'
APP_SOURCE_SHA = '50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
RUNTIME_FILES, RUNTIME_BYTES = 143, 2162536
LOCK_SHA = '35ff125f03568ce2f940890110ef6eafa88c76d20f964fac552d773e01bf066b'
PYTHON_SHA = '4dbf3143240288fb2170257ffaa7bd030cdda5d2703d1f5f30b627042267e2e3'
PARENT_HOSTED_TRIAL_SHA = '7519dfb4226c5666b5a09e20bc3f66acb4abcb05e00768e2e5b2574ed11d39f5'
PARENT_FRESH_TRIAL_SHA = '9e69d0924ed3b543e9d19f1c31a7592784a5978d9ee1ef7443d0f578d3b54a9e'
PARENT_OBSERVED_TRIAL_SHA = 'b291d4bebf3ed712bc0ea9c383c54d6a0f1c316753de49746793952d6cc52c32'
PARENT_TRIAL_SHA = 'c52c11fb005591610a5d8d1f651ebfcf4bc8f43d6462f8da22914476a7bc86cb'
CODE_NAMES = {'adapter.py', 'trial_cooperative.py', 'runtime-manifest.json'}
LEGACY_STAGING = Path('/tmp/dashboard-paper18-hosted-20261216-5f5a6a174ae74709a1c11f535e0105ab')
STAGING = LEGACY_STAGING/'cooperative-a40ff2fefc4e-20261219'
CODE_DIR, RUNTIME_DIR, INPUT_DIR = STAGING/'code', STAGING/'runtime', LEGACY_STAGING/'input'
INPUT_SEAL = 'e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293'
CODE_PINS = {'adapter.py': '905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0'}
_VERIFIED_RUNTIME_MANIFEST = None
INPUT_NAMES = {'originals.sqlite3','descriptor.json','terminal.bin','rescue.bin','INPUT-MANIFEST.json'}
INPUT_MAX = {'originals.sqlite3':134217728,'descriptor.json':65536,'terminal.bin':1400000,
             'rescue.bin':524288,'INPUT-MANIFEST.json':16384}
PROBE_PORT = 8081
# Native Console metadata observed this value; each child must recheck it.
# That observation alone does not correlate the Console with application PID1.
EXPECTED_MEMORY_MAX = 499998720
_STAGING_BEFORE = None

OUTPUT_BYTES, OUTPUT_EVENTS = 262144, 512
_emitted_bytes = _emitted_events = 0
_result_emitted = False
PUBLIC_BASENAMES = {'trial_cooperative.py','adapter.py'}
SAFE_SERVICE_FAILURES = frozenset({'recovery_closing_intent_unresolved','recovery_budget_exhausted',
    'original_recovery_readback_unresolved','paper_recovery_failed','original_transition_unresolved',
    'paper_stop_reconciliation_failed','paper_shutdown_interrupted','paper_operation_failed',
    'stop_control_unresolved'})


def failure_sites(error):
    sites=[];trace=error.__traceback__;visited=0
    while trace is not None and visited<128:
        code=trace.tb_frame.f_code;name=Path(code.co_filename).name
        function=code.co_name
        if name in PUBLIC_BASENAMES and function.isidentifier() and len(function)<=96:
            sites.append({'file':name,'function':function,'line':trace.tb_lineno})
        trace=trace.tb_next;visited+=1
    return sites[-8:]


def event(kind, stage, started, counts=None, **extra):
    global _emitted_bytes, _emitted_events, _result_emitted
    need(kind in ('progress', 'result'), 'event_kind')
    need(not _result_emitted, 'result_already_emitted')
    value = {'event':kind,'stage':stage,'elapsed_seconds':max(0,time.monotonic()-started),
             'validated_counts':{} if counts is None else counts,**extra}
    raw = canonical(value)+b'\n'
    need(len(raw)<=65536, 'event_bound')
    if kind != 'result' and (_emitted_events>=OUTPUT_EVENTS-1 or _emitted_bytes+len(raw)>OUTPUT_BYTES-65536):
        return
    need(_emitted_events<OUTPUT_EVENTS and _emitted_bytes+len(raw)<=OUTPUT_BYTES, 'output_bound')
    _emitted_events+=1;_emitted_bytes+=len(raw)
    if kind=='result':_result_emitted=True
    sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()


def _file_identity(info):
    return (info.st_dev,info.st_ino,info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode),
            info.st_nlink,info.st_size,info.st_mtime_ns,info.st_ctime_ns)


def _readonly_file(path, maximum, *, minimum=1):
    need(path.resolve(strict=True)==path, 'code_path')
    descriptor=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(descriptor,'rb') as stream:
        before=os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode)==0o444
             and before.st_uid==before.st_gid==10001 and before.st_nlink==1
             and minimum<=before.st_size<=maximum, 'code_metadata')
        raw=stream.read(maximum+1);after=os.fstat(stream.fileno())
    need(len(raw)==before.st_size and _file_identity(before)==_file_identity(after)
         ==_file_identity(path.stat(follow_symlinks=False)), 'code_changed')
    return raw


def _directory(path,mode):
    need(path.resolve(strict=True)==path,'staging_path')
    info=path.stat(follow_symlinks=False)
    need(stat.S_ISDIR(info.st_mode) and info.st_uid==info.st_gid==10001
         and stat.S_IMODE(info.st_mode)==mode,'staging_directory')
    return (info.st_dev,info.st_ino,info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode))


def _runtime_snapshot(value):
    fields(value, {'records','runtime_sha256','lock_sha256','requirements','python_executable_sha256'},'runtime_manifest')
    need((value['runtime_sha256'],value['lock_sha256'],value['python_executable_sha256'])
         ==(RUNTIME_SHA,LOCK_SHA,PYTHON_SHA),'runtime_pins')
    need(type(value['records']) is list and len(value['records'])==RUNTIME_FILES,'runtime_file_count')
    records=[];names=[];total=0;identities={}
    for row in value['records']:
        fields(row, {'path','bytes','sha256'},'runtime_record')
        name=row['path']
        need(type(name) is str and name.isascii() and name==Path(name).as_posix()
             and not name.startswith('/') and '..' not in Path(name).parts and '\\' not in name,'runtime_path')
        integer(row['bytes'],0,2*1024*1024);digest(row['sha256'])
        path=RUNTIME_DIR/name
        raw=_readonly_file(path,2*1024*1024,minimum=0)
        need(len(raw)==row['bytes'] and sha256(raw)==row['sha256'],'runtime_bytes')
        names.append(name);records.append(row);total+=len(raw)
        identities[name]=_file_identity(path.stat(follow_symlinks=False))
    need(names==sorted(set(names)) and sha256(canonical(records))==RUNTIME_SHA
         and total==RUNTIME_BYTES,'runtime_source_identity')
    actual=[];entries=0
    for path in RUNTIME_DIR.rglob('*'):
        entries+=1;need(entries<=512,'runtime_inventory_bound')
        need(path.resolve(strict=True)==path,'runtime_path')
        info=path.lstat()
        if stat.S_ISDIR(info.st_mode):
            _directory(path,0o555)
        else:
            need(stat.S_ISREG(info.st_mode),'runtime_extra_source')
            actual.append(path.relative_to(RUNTIME_DIR).as_posix())
    need(sorted(actual)==names,'runtime_extra_source')
    return identities


def verify_runtime():
    global _VERIFIED_RUNTIME_MANIFEST
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,12,14), 'interpreter_profile')
    need(os.getuid()==10001 and os.getgid()==10001 and sys.platform=='linux', 'runtime_user')
    expected_env={'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':str(STAGING),'TMPDIR':str(STAGING),
        'LANG':'C.UTF-8','PYTHON_DOTENV_DISABLED':'1','VN_DOTENV_DISABLED':'1',
        'PYTHONDONTWRITEBYTECODE':'1','VN_SERVICE_MODE':'closed','TRIAL_INPUT_MANIFEST_SHA256':INPUT_SEAL}
    need(frozenset(os.environ)==frozenset(expected_env),'minimal_environment')
    need(all(os.environ[name]==value for name,value in expected_env.items()),'minimal_environment')
    _directory(LEGACY_STAGING,0o700);_directory(STAGING,0o700)
    _directory(CODE_DIR,0o555);_directory(RUNTIME_DIR,0o555);_directory(INPUT_DIR,0o555)
    need({p.name for p in CODE_DIR.iterdir()}==CODE_NAMES,'code_inventory')
    for name in CODE_NAMES:
        raw=_readonly_file(CODE_DIR/name,131072)
        if name in CODE_PINS:need(sha256(raw)==CODE_PINS[name],'hosted_code_pin')
    value=strict_json(_readonly_file(CODE_DIR/'runtime-manifest.json',65536),65536)
    _runtime_snapshot(value)
    need(sha256(Path(sys.executable).read_bytes())==PYTHON_SHA,'python_bytes')
    lock=_readonly_file(RUNTIME_DIR/'requirements.txt',2097152)
    need(sha256(lock)==LOCK_SHA,'lock_bytes')
    normalize=lambda name:re.sub(r'[-_.]+','-',name).lower()
    parsed={normalize(name):version for name,version in re.findall(r'^([A-Za-z0-9_.-]+)==([^\s;\\]+)',lock.decode(),re.M)}
    need(value['requirements']==parsed and len(parsed)==51,'locked_requirements')
    installed={normalize(item.metadata['Name']):item.version for item in importlib.metadata.distributions()}
    need(all(installed.get(name)==version for name,version in parsed.items())
         and set(installed)-set(parsed)<={'pip','setuptools','wheel'},'installed_dependencies')
    from packaging.requirements import Requirement
    for name in parsed:
        for text in importlib.metadata.requires(name) or ():
            requirement=Requirement(text)
            if requirement.marker is None or requirement.marker.evaluate({'extra':''}):
                key=normalize(requirement.name)
                need(key in installed and requirement.specifier.contains(installed[key],prereleases=True),'dependency_edge')
    need(not any(name=='vonneumann' or name.startswith('vonneumann.') for name in sys.modules),'foreign_runtime')
    need('/app' not in sys.path,'deployed_runtime_on_path')
    _VERIFIED_RUNTIME_MANIFEST=value
    PUBLIC_BASENAMES.update(Path(row['path']).name for row in value['records'] if row['path'].endswith('.py'))
    sys.path.insert(0,str(RUNTIME_DIR))
    return {'source_sha256':RUNTIME_SHA,'files':RUNTIME_FILES,'lock_sha256':LOCK_SHA,'dependencies':51,
        'python':platform.python_version(),'machine':platform.machine(),'uid':os.getuid()}


def verify_loaded_runtime():
    need(_VERIFIED_RUNTIME_MANIFEST is not None,'runtime_not_verified')
    names={row['path'] for row in _VERIFIED_RUNTIME_MANIFEST['records']}
    for name,module in tuple(sys.modules.items()):
        if name=='vonneumann' or name.startswith('vonneumann.'):
            path=Path(getattr(module,'__file__',''))
            need(path.is_absolute() and path.resolve(strict=True)==path
                 and path.is_relative_to(RUNTIME_DIR)
                 and path.relative_to(RUNTIME_DIR).as_posix() in names,'mixed_runtime_module')
    _runtime_snapshot(_VERIFIED_RUNTIME_MANIFEST)


def _numbers(path):
    raw=path.read_text();need(len(raw)<=16384,'resource_bound')
    output={}
    for row in raw.splitlines():
        key,value=row.split();integer(int(value));output[key]=int(value)
    return output


def cgroup_snapshot():
    root=Path('/sys/fs/cgroup')
    quota,period=map(int,(root/'cpu.max').read_text().split())
    memory=int((root/'memory.max').read_text());swap=int((root/'memory.swap.max').read_text())
    page=os.sysconf('SC_PAGE_SIZE')
    need(type(EXPECTED_MEMORY_MAX) is int and 0<EXPECTED_MEMORY_MAX<=500000000,
         'native_cgroup_pin_required')
    need(quota>0 and quota*2==period and page==4096 and memory==EXPECTED_MEMORY_MAX
         and memory<=500000000 and swap==0,'cgroup_profile')
    stats=_numbers(root/'memory.stat')
    return {'cpu_quota_us':quota,'cpu_period_us':period,'memory_requested':500000000,'memory_max':memory,
        'memory_rounding_delta':memory-500000000,'swap_max':swap,'memory_peak':int((root/'memory.peak').read_text()),
        'memory_current':int((root/'memory.current').read_text()),'memory_stat':{k:stats.get(k,0) for k in
            ('anon','file','shmem','kernel','slab','file_mapped','inactive_file','active_file')},
        'memory_events':_numbers(root/'memory.events'),'cpu_stat':_numbers(root/'cpu.stat'),
        'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}


def _staging_snapshot():
    outer=_directory(STAGING,0o700)
    directories={'code':_directory(CODE_DIR,0o555),'runtime':_directory(RUNTIME_DIR,0o555),
                 'legacy':_directory(LEGACY_STAGING,0o700),'input':_directory(INPUT_DIR,0o555)}
    need({p.name for p in CODE_DIR.iterdir()}==CODE_NAMES
         and {p.name for p in INPUT_DIR.iterdir()}==INPUT_NAMES,'staging_inventory')
    files={}
    for leaf,names,maxima in ((CODE_DIR,CODE_NAMES,{name:131072 for name in CODE_NAMES}),
                              (INPUT_DIR,INPUT_NAMES,INPUT_MAX)):
        for name in sorted(names):
            path=leaf/name;need(path.resolve(strict=True)==path,'staging_path')
            info=path.stat(follow_symlinks=False)
            need(stat.S_ISREG(info.st_mode) and info.st_uid==info.st_gid==10001
                 and stat.S_IMODE(info.st_mode)==0o444 and info.st_nlink==1
                 and 0<info.st_size<=maxima[name],'staging_file_metadata')
            files[(leaf.name,name)]=_file_identity(info)
    code_hashes={name:sha256(_readonly_file(CODE_DIR/name,131072)) for name in CODE_NAMES}
    manifest_raw=_readonly_file(INPUT_DIR/'INPUT-MANIFEST.json',16384)
    need(sha256(manifest_raw)==INPUT_SEAL,'staging_manifest_seal')
    manifest=strict_json(manifest_raw,16384)
    fields(manifest,{'format','files'},'staging_manifest_schema')
    need(manifest['format']=='dashboard-paper18-recovery-input-manifest-v1','staging_manifest_format')
    fields(manifest['files'],INPUT_NAMES-{'INPUT-MANIFEST.json'},'staging_manifest_files')
    for name,record in manifest['files'].items():
        fields(record,{'bytes','sha256'},'staging_manifest_record')
        integer(record['bytes'],1,INPUT_MAX[name]);digest(record['sha256'])
        need(record['bytes']==files[('input',name)][6],'staging_payload_size')
    return {'outer':outer,'directories':directories,'files':files,'code_hashes':code_hashes,
        'runtime_files':_runtime_snapshot(_VERIFIED_RUNTIME_MANIFEST),'manifest':manifest}


def staging_begin():
    global _STAGING_BEFORE
    need(_STAGING_BEFORE is None,'staging_already_started')
    _STAGING_BEFORE=_staging_snapshot()
    return {'contract':'owned-cooperative-host-copies-v1','code_files':3,'runtime_files':143,'input_files':5,
        'candidate_runtime_sha256':RUNTIME_SHA,'expected_deployed_app_source_sha256':APP_SOURCE_SHA,
        'outer_mode':448,'leaf_mode':365,'file_mode':292,'probe_port':PROBE_PORT,
        'root_readonly_claim':False,'readonly_mount_claim':False,'whole_cgroup_measurement':True,
        'app_pid_cgroup_correlated':False,'other_same_cgroup_processes_excluded':False,
        'baseline_subtracted':False}


def staging_end(started):
    need(_STAGING_BEFORE is not None,'staging_not_started')
    need(_staging_snapshot()==_STAGING_BEFORE,'staging_identity_changed')
    # Same-owner chmod-readonly copies are not immutable mounts. Rehash all
    # copied input payloads after replay without parsing/publishing their bodies.
    checked=0
    for name,record in sorted(_STAGING_BEFORE['manifest']['files'].items()):
        path=INPUT_DIR/name;digest_value=hashlib.sha256();count=0
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
        with os.fdopen(fd,'rb') as stream:
            before=os.fstat(stream.fileno())
            while True:
                need(time.monotonic()-started<=900,'read_deadline')
                chunk=stream.read(1048576)
                if not chunk:break
                count+=len(chunk);need(count<=INPUT_MAX[name],'staging_integrity_bound')
                digest_value.update(chunk)
            after=os.fstat(stream.fileno())
        need(_file_identity(before)==_file_identity(after)==_STAGING_BEFORE['files'][('input',name)]
             and count==record['bytes'] and digest_value.hexdigest()==record['sha256'],
             'staging_integrity_changed')
        checked+=count
    need(_staging_snapshot()==_STAGING_BEFORE,'staging_identity_changed')
    return checked


def guard_network():
    def audit(name,args):
        if name in ('socket.connect','socket.connect_ex','socket.bind'):
            address=args[1] if len(args)>1 else None
            need(type(address) is tuple and address[:2]==('127.0.0.1',PROBE_PORT),'network_forbidden')
        elif name=='socket.getaddrinfo':
            need(args and args[0]=='127.0.0.1','dns_forbidden')
        elif name in ('socket.gethostbyname','socket.gethostbyaddr'):
            raise Refused('dns_forbidden')
    sys.addaudithook(audit)


def safe_exception_chain(error):
    """Types/errno/public sites only: no message, argument, source line or local."""
    result=[];seen=set()
    while error is not None and id(error) not in seen and len(result)<8:
        seen.add(id(error));name=type(error).__name__
        item={'type':name if name.isidentifier() and len(name)<=80 else 'Exception'}
        number=getattr(error,'errno',None)
        if type(number) is int and -4096<=number<=4096:item['errno']=number
        sites=[];trace=error.__traceback__;visited=0
        while trace is not None and visited<128:
            code=trace.tb_frame.f_code;file=code.co_filename;base=Path(file).name
            allowed=((file.startswith(str(CODE_DIR)+'/') and base in PUBLIC_BASENAMES)
                or file.startswith('/app/vonneumann/')
                or any(file.startswith('/usr/local/lib/python3.12/site-packages/'+prefix)
                    for prefix in ('httpx/','httpcore/','anyio/','uvicorn/','starlette/','fastapi/')))
            if allowed and code.co_name.isidentifier() and len(code.co_name)<=96:
                sites.append({'file':base,'function':code.co_name,'line':trace.tb_lineno})
            trace=trace.tb_next;visited+=1
        item['sites']=sites[-8:];result.append(item)
        error=error.__cause__ if error.__cause__ is not None else error.__context__
    return result


class ArtifactReadObservation:
    """Exact original await/query, without an inserted yield or worker thread."""
    def __init__(self,archive):
        self.archive=archive;self.attempts=self.completed=self.failed=self.rows=self.wire_bytes=0
        self.wall_seconds=self.cpu_seconds=self.max_wall_seconds=self.max_cpu_seconds=0.0
        self.records=deque(maxlen=8);self.active=None

    async def artifact_inventory(self,after_sequence=0,limit=100):
        self.attempts+=1;started=time.monotonic();cpu=time.process_time()
        record={'ordinal':self.attempts,'after_sequence':after_sequence,'limit':limit,
                'outcome':'awaiting','rows':None,'wire_bytes':None}
        self.active=record;self.records.append(record)
        try:
            rows=await self.archive.artifact_inventory(after_sequence=after_sequence,limit=limit)
            record.update(outcome='returned',rows=len(rows),wire_bytes=sum(len(row['wire']) for row in rows))
            self.completed+=1;self.rows+=record['rows'];self.wire_bytes+=record['wire_bytes']
            return rows
        except BaseException as error:
            self.failed+=1;name=type(error).__name__
            record.update(outcome='error',exception_type=name if name.isidentifier() and len(name)<=80 else 'Exception')
            raise
        finally:
            wall=time.monotonic()-started;cpu=time.process_time()-cpu
            record.update(wall_seconds=wall,cpu_seconds=cpu)
            self.wall_seconds+=wall;self.cpu_seconds+=cpu
            self.max_wall_seconds=max(self.max_wall_seconds,wall);self.max_cpu_seconds=max(self.max_cpu_seconds,cpu)
            self.active=None

    async def get_artifact(self,kind,digest_value):
        return await self.archive.get_artifact(kind,digest_value)

    async def put_artifact(self,kind,digest_value,wire):
        return await self.archive.put_artifact(kind,digest_value,wire)

    def snapshot(self,*,records=False):
        value={'attempts':self.attempts,'completed':self.completed,'failed':self.failed,
            'rows':self.rows,'wire_bytes':self.wire_bytes,'wall_seconds':self.wall_seconds,
            'cpu_seconds':self.cpu_seconds,'max_page_wall_seconds':self.max_wall_seconds,
            'max_page_cpu_seconds':self.max_cpu_seconds,'active':None if self.active is None else dict(self.active),
            'query_changed':False,'inserted_yields':0,'worker_threads':0}
        if records:value['last_eight_pages']=[dict(record) for record in self.records]
        return value


async def observe_loop_lag(stop,stats):
    stats.update(interval_seconds=.25,samples=0,max_lag_seconds=0.0,sum_lag_seconds=0.0,
                 over_one_second=0,over_five_seconds=0)
    while not stop.is_set():
        expected=time.monotonic()+.25;await asyncio.sleep(.25)
        lag=max(0.0,time.monotonic()-expected)
        stats['samples']+=1;stats['max_lag_seconds']=max(stats['max_lag_seconds'],lag)
        stats['sum_lag_seconds']+=lag;stats['over_one_second']+=int(lag>1);stats['over_five_seconds']+=int(lag>5)


def recovery_context(service,store,feed,proxy,lag_stats):
    allowed={'idle','recovering','warming_up','waiting_data','running','risk_halted','stopping',
             'stopped','pending','failed'}
    phase=None if service is None else service._phase
    if phase is not None and (type(phase) is not str or phase not in allowed):phase='unavailable'
    return {'service_phase':phase,'initialized':None if service is None else service._initialized,
        'verified_entries':0 if service is None else service.runtime.sequence,
        'recipe_originals':0 if store is None else len(store._wires),
        'retained_rolling_marks':0 if feed is None else len(feed._marks),
        'artifact_reads':None if proxy is None else proxy.snapshot(),
        'loop_lag':dict(lag_stats)}


class HealthObservation:
    """Bounded last-eight health attempts; updated even when progress is capped."""
    def __init__(self):
        self.attempts=self.validated_successes=self.responses=0
        self.records=deque(maxlen=8);self.active=None;self.last_success=None
        self.anonymous_status_started=False;self.anonymous_status_observed=None

    def begin(self,started,kind,scheduled_elapsed,context):
        need(self.active is None,'health_observer_active')
        self.attempts+=1
        record={'ordinal':self.attempts,'kind':kind,'outcome':'awaiting',
            'successes_before_request':self.validated_successes,
            'scheduled_pre_request_elapsed_seconds':scheduled_elapsed,
            'observed_begin_elapsed_seconds':time.monotonic()-started,
            'last_success':None if self.last_success is None else dict(self.last_success),
            'context_before':context,'response_status':None,'response_bytes':None}
        self.active=record;self.records.append(record)
        return record

    def returned(self,response,duration):
        need(self.active is not None,'health_observer_missing')
        self.responses+=1;self.active.update(response_status=response.status_code,
            response_bytes=len(response.content),request_seconds=duration,outcome='response_unvalidated')

    def success(self,started,context):
        need(self.active is not None,'health_observer_missing')
        self.validated_successes+=1
        self.active.update(outcome='validated_success',observed_end_elapsed_seconds=time.monotonic()-started,
                           context_after=context)
        self.last_success={'ordinal':self.active['ordinal'],
            'observed_end_elapsed_seconds':self.active['observed_end_elapsed_seconds']}
        self.active=None

    def failure(self,error,started,context):
        if self.active is not None:
            name=type(error).__name__
            self.active.update(outcome='error',exception_type=name if name.isidentifier() and len(name)<=80 else 'Exception',
                observed_failure_elapsed_seconds=time.monotonic()-started,context_after=context)
            self.active=None

    def snapshot(self):
        return {'attempts':self.attempts,'responses':self.responses,'validated_successes':self.validated_successes,
            'last_success':None if self.last_success is None else dict(self.last_success),
            'active_ordinal':None if self.active is None else self.active['ordinal'],
            'last_eight_health_attempts':[dict(record) for record in self.records],
            'anonymous_status_started':self.anonymous_status_started,
            'anonymous_status_observed':self.anonymous_status_observed}


def observations(health,proxy,lag_stats,service,store,feed):
    value={'health':health.snapshot(),'artifact_reads':None if proxy is None else proxy.snapshot(records=True),
        'context':recovery_context(service,store,feed,proxy,lag_stats),
        'parent_trial_sha256':PARENT_TRIAL_SHA,'parent_observed_trial_sha256':PARENT_OBSERVED_TRIAL_SHA,
        'parent_fresh_trial_sha256':PARENT_FRESH_TRIAL_SHA,
        'health_connection_policy':{'max_connections':100,'max_keepalive_connections':0,'keepalive_expiry':5.0},
        'scope':'native-host fresh-connection probe; unchanged model/query/yield/retry policy'}
    need(len(canonical(value))<=32768,'observation_bound')
    return value


def health_progress(health):
    # Emit only this one attempt during polling. The final result retains both
    # full last-eight rings, avoiding repeated large progress serialization.
    return {'attempts':health.attempts,'validated_successes':health.validated_successes,
            'health_attempt':None if not health.records else dict(health.records[-1])}


async def run_recovery(started,seal,identity_info,resource_before,staging_info):
    archive=service=server=server_task=store=feed=proxy=lag_task=None
    lag_stats={};lag_stop=asyncio.Event();health=HealthObservation()
    phase='input_validation'; health_samples=0;max_health=0.0
    try:
        async with asyncio.timeout(900):
            archive=open_inputs(INPUT_DIR,seal,started_at=started)
            phase='canonical_construction';event('progress',phase,started,{'input_metadata_rows':4808})
            config,binding=archive.config_and_binding()
            from vonneumann.core.prospective_artifacts import SourceRecipeStore
            from vonneumann.core.prospective_recovery import RecoveryPolicy
            from vonneumann.server.prospective_source_feed import ProspectiveSourceFeed
            from vonneumann.server.prospective_service import ProspectivePaperService
            from vonneumann.server.paper_v6_api import create_app
            from vonneumann.research import numeric_wire
            import httpx
            import uvicorn
            proxy=ArtifactReadObservation(archive)
            store=SourceRecipeStore(proxy,archive.owner_id,archive.run_id)
            feed=ProspectiveSourceFeed(binding,config.initial_binding.recorder_package_sha256,archive,store,
                archive.provider_forbidden,interval_seconds=30)
            service=ProspectivePaperService(archive,feed,config,interval=5,artifacts=store,
                recovery_policy=RecoveryPolicy(),require_capacity_protocol=True)
            app=create_app(service)
            # Leave the existing app8080 alone; require only our private probe port free.
            probe=socket.socket();probe.bind(('127.0.0.1',PROBE_PORT));probe.close()
            server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=PROBE_PORT,workers=1,
                loop='uvloop',lifespan='on',access_log=False,log_config=None,log_level='critical',
                timeout_graceful_shutdown=20,limit_concurrency=32))
            server_task=asyncio.create_task(server.serve())
            lag_task=asyncio.create_task(observe_loop_lag(lag_stop,lag_stats))
            phase='service_recovery';last_health=last_progress=0.0
            async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=60,
                    limits=httpx.Limits(max_connections=100,max_keepalive_connections=0,keepalive_expiry=5.0)) as client:
                while True:
                    archive.check();elapsed=time.monotonic()-started
                    if server_task.done():
                        await server_task;raise Refused('http_server_stopped')
                    if server.started and elapsed-last_health>=5:
                        health.begin(started,'periodic_health',elapsed,
                            recovery_context(service,store,feed,proxy,lag_stats))
                        event('progress','health_request_begin',started,
                            {'health_attempt_ordinal':health.attempts,'health_samples':health_samples,
                             'validated_health_successes':health.validated_successes},
                            observation=health_progress(health))
                        before=time.monotonic();response=await client.get('http://127.0.0.1:8081/health')
                        duration=time.monotonic()-before
                        health.returned(response,duration)
                        max_health=max(max_health,duration);health_samples+=1
                        need(response.status_code==200 and len(response.content)<=4096
                             and response.headers.get('cache-control')=='no-store'
                             and response.json().get('runtime',{}).get('sha256')==RUNTIME_SHA,'health_probe')
                        health.success(started,recovery_context(service,store,feed,proxy,lag_stats))
                        event('progress','health_request_complete',started,
                            {'health_attempt_ordinal':health.attempts,'health_samples':health_samples,
                             'validated_health_successes':health.validated_successes},
                            observation=health_progress(health))
                        last_health=elapsed
                    if elapsed-last_progress>=20:
                        visible=await service.status(archive.owner_id)
                        if not service._initialized:
                            need(visible['projection'] is None and visible['revision'] is None
                                 and visible['sequence']==0,'partial_publication')
                        event('progress',phase,started,{'verified_entries':service.runtime.sequence,
                            'recipe_originals':len(store._wires),'retained_rolling_marks':len(feed._marks)})
                        last_progress=elapsed
                    recovery=service._recovery_task
                    task=service._task
                    if recovery is not None and recovery.done() and (task is None or task.done()):
                        await service.wait_ready()
                        if task is not None:await task
                        break
                    need(not service._initialized or service.runtime.sequence==423,'partial_publication')
                    await asyncio.sleep(.25)
                need(server.started,'http_not_started')
                health.begin(started,'final_health',time.monotonic()-started,
                    recovery_context(service,store,feed,proxy,lag_stats))
                event('progress','health_request_begin',started,
                    {'health_attempt_ordinal':health.attempts,'health_samples':health_samples,
                     'validated_health_successes':health.validated_successes},
                    observation=health_progress(health))
                before=time.monotonic();response=await client.get('http://127.0.0.1:8081/health')
                duration=time.monotonic()-before
                health.returned(response,duration)
                max_health=max(max_health,duration);health_samples+=1
                need(response.status_code==200 and len(response.content)<=4096
                     and response.headers.get('cache-control')=='no-store'
                     and response.json().get('runtime',{}).get('sha256')==RUNTIME_SHA,'health_probe')
                health.success(started,recovery_context(service,store,feed,proxy,lag_stats))
                event('progress','health_request_complete',started,
                    {'health_attempt_ordinal':health.attempts,'health_samples':health_samples,
                     'validated_health_successes':health.validated_successes},
                    observation=health_progress(health))
                health.anonymous_status_started=True
                response=await client.get('http://127.0.0.1:8081/v6/status')
                health.anonymous_status_observed=response.status_code
                need(response.status_code==401 and response.headers.get('cache-control')=='no-store','anonymous_probe')
                need(health_samples>=1,'health_sample_missing')
            phase='final_verification';status=await service.status(archive.owner_id)
            need(status['phase']=='stopped' and status['busy'] is False
                 and status['requires_reconciliation'] is False and status['last_failure'] is None
                 and status['sequence']==423 and status['revision']==424
                 and status['operational']['terminal'] is True and status['operational']['can_start'] is False
                 and status['operational']['credential_seconds_remaining']==0
                 and status['last_request_id']==archive.descriptor['closing']['request_id'],'final_status')
            state=service.runtime.state.to_dict()
            need(state['status']=='stopped' and state['engine']['generation']==1
                 and len(state['accounts'])==8 and len(state['positions'])==2
                 and all(position['closed'] is False for position in state['positions']),'retained_economics')
            original=await archive.get(archive._terminal_id)
            after=numeric_wire.decode(original.to_dict()['candidate_wire'].encode())['transition']['after']
            need(numeric_wire.encode(state)==numeric_wire.encode(after),'state_original_equality')
            need(service.runtime.head_sha256==archive.descriptor['native_head']['sha256']
                 and len(service.runtime.history)==423 and archive.terminal_gets>=3,'final_originals')
            terminal_history=numeric_wire.decode(service.runtime._ledger._history[-1])
            assessments=terminal_history['assessments']
            need(len(assessments)==8 and all(row['status']=='aborted' and row['reason']=='stopped'
                 and row['generation']==1 and row['selection_eligible'] is False
                 and row['cohort_complete'] is False and row['fitness_float64'] is None
                 and row['roi_float64'] is None for row in assessments),'terminal_assessments')
            need(service._recovery_budget.policy.to_dict()==RecoveryPolicy().to_dict()
                 and service._recovery_budget.reason is None,'recovery_policy')
            need(archive.mutation_attempts==archive.provider_attempts==0,'forbidden_operation')
            archive.verify_input_identities();archive.check()
            staging_info['post_replay_integrity_bytes']=staging_end(started)
            staging_info['before_after_identity_hash_verified']=True
            verify_loaded_runtime()
            before_close=archive.audit_snapshot()
            server.should_exit=True;await asyncio.wait_for(server_task,25)
            server_task=None
            need(time.monotonic()-started<=900,'read_deadline')
            resource_after=cgroup_snapshot()
            need(resource_after['memory_peak']<=resource_after['memory_max']
                 and resource_after['memory_events'].get('oom_kill',0)==resource_before['memory_events'].get('oom_kill',0),'memory_result')
            event('result','complete',started,{'verified_entries':423,'accounts':8,'held_positions':2},ok=True,
                runtime=identity_info,recovery=service._recovery_budget.to_dict(),reads=before_close,
                resource_before=resource_before,resource_after=resource_after,staging=staging_info,
                http={'health_samples':health_samples,'max_health_seconds':max_health,'anonymous_status':401},
                observation=observations(health,proxy,lag_stats,service,store,feed),
                scope={'forensic_adapter':True,'fresh_native_authorization':False,'cloud_provider_calls':0,
                    'native_writes':False,'checkpoint_import':False,'hosted_acceptance':False,
                    'open_run_restart_acceptance':False,'cold_input_cache_proven':False,
                    'service_interval_seconds':5,'source_interval_seconds':30,'terminal_unscored_assessments':8,
                    'external_cgroup_sampler_included':True,'baseline_subtracted':False,
                    'whole_current_execution_cgroup':True,'app_pid_cgroup_correlated':False,
                    'isolated_docker_claim':False})
            return 0
    except BaseException as error:
        health.failure(error,started,recovery_context(service,store,feed,proxy,lag_stats))
        reason=error.reason if type(error) is Refused else 'whole_recovery_deadline' if type(error) is TimeoutError else 'trial_failed'
        exception_type=type(error).__name__
        if not exception_type.isidentifier() or len(exception_type)>80:exception_type='Exception'
        service_failure=None if service is None else service._last_failure
        if service_failure not in SAFE_SERVICE_FAILURES and service_failure is not None:
            service_failure='fixed_failure_unavailable'
        try:resources=cgroup_snapshot()
        except Exception:resources=None
        event('result',phase,started,{} if service is None else {'verified_entries':service.runtime.sequence},
              ok=False,failure_reason=reason,resource_after=resources,
              exception_type=exception_type,service_last_failure=service_failure,
              traceback_sites=failure_sites(error),
              safe_exception_chain=safe_exception_chain(error),
              http={'health_samples':health_samples,'max_health_seconds':max_health},
              observation=observations(health,proxy,lag_stats,service,store,feed),
              reads=None if archive is None else archive.audit_snapshot())
        return 1
    finally:
        lag_stop.set()
        if lag_task is not None and not lag_task.done():
            lag_task.cancel();await asyncio.wait({lag_task},timeout=2)
        if lag_task is not None and lag_task.done() and not lag_task.cancelled():
            lag_task.exception()
        if server is not None:server.should_exit=True
        if server_task is not None and not server_task.done():
            try:await asyncio.wait_for(server_task,25)
            except BaseException:server_task.cancel();await asyncio.gather(server_task,return_exceptions=True)
        elif service is not None:
            await service.close()
        elif archive is not None:
            await archive.close()


def main():
    started=time.monotonic()
    try:
        runtime=verify_runtime();resources=cgroup_snapshot()
        seal=os.environ.get('TRIAL_INPUT_MANIFEST_SHA256');digest(seal)
        guard_network()
        import uvloop
        # Stopwatch precedes the first input stat/open/hash and all engine imports.
        started=time.monotonic()
        staging_info=staging_begin()
        result=uvloop.run(run_recovery(started,seal,runtime,resources,staging_info))
    except BaseException as error:
        if not _result_emitted:
            reason=error.reason if type(error) is Refused else 'trial_setup_failed'
            name=type(error).__name__
            event('result','setup',started,ok=False,failure_reason=reason,
                  exception_type=name if name.isidentifier() and len(name)<=80 else 'Exception',
                  traceback_sites=failure_sites(error))
        result=1
    raise SystemExit(result)
