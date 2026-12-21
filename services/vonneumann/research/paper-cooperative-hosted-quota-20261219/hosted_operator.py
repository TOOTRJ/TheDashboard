"""Prepared ONE cooperative143-runtime trial; no import-time action or retry.

Forward derivative of reviewed fa3d parent. The old app, five input files and
all15 old receipts remain in place. Only a separately approved new child/session
and8new receipts belong to this operator. Pending package/CI pins refuse launch.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import sys
import time

OLD=Path('/tmp/dashboard-paper18-hosted-20261216-5f5a6a174ae74709a1c11f535e0105ab')
STAGING=OLD/'cooperative-a40ff2fefc4e-20261219'
CODE,RUNTIME,INPUT=STAGING/'code',STAGING/'runtime',OLD/'input'
PACKAGE=STAGING/'incoming'/'candidate-public-package.json'
ATTEMPT=STAGING/'attempt-01'
PACKAGE_SHA256='280991be94f37cd8ae1136a9471bafae3137c50449b6ee2189518018b4d0474e'
REVIEWED_HEAD='54c5cbdfd8e1b8dcda7f6f711067911bbda0625c'
REVIEWED_CI_RUN='50576934260'
MAX_PACKAGE_BYTES,MAX_PUBLIC_BYTES=24*1024*1024,2*1024*1024
APP_SOURCE='50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
IDENTITY_MODULE='4484cc8f3f1c779b7fa23f70473b3d291db9a4d6f011b3802f98826a978b139d'
_PUBLIC_RECORDS=None
_PUBLIC_BEFORE=None
_CODE_MEMBER_SHA256=None
_PACKAGE_MANIFEST_SHA256=None
PARENT_OPERATOR_SHA256='fa3d8972dcdb80a5980baf3d3ec31b30ab978e02a91623fbc5832ec9a4ace670'
RECEIPT_MAX={
    'hosted-cleanup-original.json':1048576,'hosted-process-original.json':1048576,
    'hosted-attempt-original.json':1048576,'hosted-events-original.json':1048576,
    'hosted-samples-original.json':1048576,
    'hosted-stdout-private.bin':262144,'hosted-stderr-private.bin':262144}
PRIOR_INVENTORIES={'first':'468dd332b466b6f63d203ef95583713662e69518d5db2532e3bec0092cbe3828',
    'attempt02':'23c1e0d40d13e6f8898b3b368071338baa222fad3e44c433aa34f73b5fa46f00'}
TARGET={'RAILWAY_PROJECT_ID':'38facb49-4de9-4d66-85aa-2861e0306dcf',
        'RAILWAY_ENVIRONMENT_ID':'9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
        'RAILWAY_SERVICE_ID':'8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
        'RAILWAY_DEPLOYMENT_ID':'6de5c84c-e346-4fd8-bbc4-9cb766cc166e'}
PINS={'adapter.py':'905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
      'trial_cooperative.py':'2762b6a2b576fa2b4a04b592bd3be3c93e561563220a27c57f0ee7215e7dbf26',
      'runtime-manifest.json':'6191a6cc905018c534708d48b1abfe81c99af5bd6eed4b2d03abd596d8e7bd7a'}

INPUT_MAX={'originals.sqlite3':134217728,'descriptor.json':65536,'terminal.bin':1400000,
           'rescue.bin':524288,'INPUT-MANIFEST.json':16384}
INPUT_SEAL='e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293'
SOURCE='a40ff2fefc4e46ba775c675c891df341687ef17f9c26238de024ddfd1707807e'
RUNTIME_FILES,RUNTIME_BYTES=143,2162536
LOCK='35ff125f03568ce2f940890110ef6eafa88c76d20f964fac552d773e01bf066b'
PYTHON_SHA='4dbf3143240288fb2170257ffaa7bd030cdda5d2703d1f5f30b627042267e2e3'
STAGES={'setup','input_validation','canonical_construction','service_recovery','final_verification','complete',
        'health_request_begin','health_request_complete'}
CAP,MAX_EVENTS,CHILD_SECONDS,WHOLE_SECONDS=262144,512,900,1050
_interrupted=False


class Refused(RuntimeError):pass


def need(value,reason):
    if not value:raise Refused(reason)


def mark_interrupted(_number,_frame):
    # Do not raise inside Popen before its owned PID has been returned.
    global _interrupted
    _interrupted=True


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')


def unique(items):
    value={}
    for key,item in items:
        need(key not in value,'duplicate_event_key');value[key]=item
    return value


def save(path,value):
    raw=value if type(value) is bytes else canonical(value)+b'\n'
    need(len(raw)<=1048576,'receipt_size')
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())


def child_environment():
    return {'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':str(STAGING),'TMPDIR':str(STAGING),
        'LANG':'C.UTF-8','PYTHON_DOTENV_DISABLED':'1','VN_DOTENV_DISABLED':'1',
        'PYTHONDONTWRITEBYTECODE':'1','VN_SERVICE_MODE':'closed','TRIAL_INPUT_MANIFEST_SHA256':INPUT_SEAL}


def enter_owned_identity():
    need(os.getpid()>1 and os.getuid()==os.geteuid()==0,'separate_console_root_process_required')
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,12,14),'parent_interpreter_profile')
    names=frozenset(os.environ)
    need(set(TARGET)<=names and all(os.environ[name]==value for name,value in TARGET.items()),'exact_target_required')
    # __delitem__ removes names without retrieving/copying credential values.
    for name in tuple(os.environ):del os.environ[name]
    os.setgroups([]);os.setgid(10001);os.setuid(10001)
    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==10001
         and os.getgroups()==[],'identity_drop_unverified')


def directory(path,mode):
    need(path.resolve(strict=True)==path,'staging_path')
    info=path.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid==info.st_gid==10001
         and stat.S_IMODE(info.st_mode)==mode,'staging_directory')


def file_metadata(path,maximum,*,minimum=1):
    need(path.resolve(strict=True)==path,'staging_path')
    info=path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid==info.st_gid==10001 and info.st_nlink==1
         and stat.S_IMODE(info.st_mode)==0o444 and minimum<=info.st_size<=maximum,'staging_file')
    return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns


def public_bytes(path,maximum,*,minimum=1):
    before=file_metadata(path,maximum,minimum=minimum);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as stream:raw=stream.read(maximum+1)
    need(len(raw)==before[2] and file_metadata(path,maximum,minimum=minimum)==before,'public_source_changed')
    return raw


def ready_pins():
    need(re.fullmatch('[a-f0-9]{64}',PACKAGE_SHA256) is not None and PACKAGE_SHA256!='0'*64
         and re.fullmatch('[a-f0-9]{40}',REVIEWED_HEAD) is not None and REVIEWED_HEAD!='0'*40
         and REVIEWED_CI_RUN.isascii() and REVIEWED_CI_RUN.isdecimal()
         and all(pin!='0'*64 for pin in PINS.values()),'pending_package_or_ci_pins')


def deployed_source():
    # Public deployed code only; never import the old canonical type graph.
    path=Path('/app/vonneumann/server/runtime_identity.py')
    need(path.resolve(strict=True)==path,'app_public_path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        info=os.fstat(stream.fileno())
        need(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_size<=8192,'app_identity_file')
        raw=stream.read(8193)
        need(len(raw)==info.st_size and (info.st_ino,info.st_mtime_ns,info.st_ctime_ns)==
             (os.fstat(stream.fileno()).st_ino,os.fstat(stream.fileno()).st_mtime_ns,os.fstat(stream.fileno()).st_ctime_ns),'app_identity_changed')
    need(hashlib.sha256(raw).hexdigest()==IDENTITY_MODULE,'app_identity_pin')
    namespace={'__name__':'verified_deployed_public_identity'}
    exec(compile(raw,'verified_deployed_public_identity','exec'),namespace)
    need(namespace['source_identity'](Path('/app'))=={'format':'dashboard-runtime-public-source-v1',
        'files':142,'bytes':2113754,'sha256':APP_SOURCE},'closed_app_source_pin')


def public_snapshot(records):
    directories=(STAGING,CODE,RUNTIME,STAGING/'incoming')
    for path in directories:directory(path,0o700 if path==STAGING else 0o555)
    expected=set();snapshot={}
    for record in records:
        need(type(record) is dict and set(record)=={'path','bytes','sha256'},'public_record')
        name=record['path']
        need(type(name) is str and name.isascii() and name==Path(name).as_posix()
             and not name.startswith('/') and '..' not in Path(name).parts and '\\' not in name,'public_member_path')
        need(type(record['bytes']) is int and 0<=record['bytes']<=MAX_PUBLIC_BYTES
             and re.fullmatch('[a-f0-9]{64}',record['sha256']) is not None,'public_member_bound')
        need(name not in expected,'public_member_duplicate');expected.add(name)
        body=public_bytes(STAGING/name,MAX_PUBLIC_BYTES,minimum=0)
        need(len(body)==record['bytes'] and hashlib.sha256(body).hexdigest()==record['sha256'],'public_member_pin')
        snapshot[name]=file_metadata(STAGING/name,MAX_PUBLIC_BYTES,minimum=0)
    actual=set();entries=0
    for leaf in (CODE,RUNTIME):
        for path in leaf.rglob('*'):
            entries+=1;need(entries<=512 and path.resolve(strict=True)==path,'public_tree_bound')
            info=path.lstat()
            if stat.S_ISDIR(info.st_mode):directory(path,0o555)
            else:
                need(stat.S_ISREG(info.st_mode),'public_tree_type')
                actual.add(path.relative_to(STAGING).as_posix())
    need(actual==expected,'public_tree_inventory')
    need({path.name for path in (STAGING/'incoming').iterdir()}=={PACKAGE.name},'package_inventory')
    package=public_bytes(PACKAGE,MAX_PACKAGE_BYTES)
    need(hashlib.sha256(package).hexdigest()==PACKAGE_SHA256,'package_pin')
    snapshot['incoming/candidate-public-package.json']=file_metadata(PACKAGE,MAX_PACKAGE_BYTES)
    return snapshot


def preflight():
    global _PUBLIC_RECORDS,_PUBLIC_BEFORE,_CODE_MEMBER_SHA256,_PACKAGE_MANIFEST_SHA256
    ready_pins();directory(OLD,0o700);directory(INPUT,0o555)
    need({path.name for path in INPUT.iterdir()}==set(INPUT_MAX),'reused_input_inventory')
    need({path.name for path in STAGING.iterdir()}=={'code','runtime','incoming'},'new_candidate_inventory')
    package=public_bytes(PACKAGE,MAX_PACKAGE_BYTES)
    need(hashlib.sha256(package).hexdigest()==PACKAGE_SHA256,'package_pin')
    envelope=json.loads(package,object_pairs_hook=unique)
    need(type(envelope) is dict and set(envelope)=={'format','manifest_sha256','manifest','contents_base64'}
         and envelope['format']=='dashboard-cooperative-public-package-v1'
         and canonical(envelope)==package,'package_schema')
    manifest=envelope['manifest']
    need(type(manifest) is dict and set(manifest)=={'format','records'}
         and manifest['format']=='dashboard-cooperative-public-package-manifest-v1'
         and hashlib.sha256(canonical(manifest)).hexdigest()==envelope['manifest_sha256'],'package_manifest_pin')
    records=manifest['records'];need(type(records) is list and len(records)==146,'package_count')
    _PACKAGE_MANIFEST_SHA256=envelope['manifest_sha256']
    _PUBLIC_BEFORE=public_snapshot(records);_PUBLIC_RECORDS=records
    runtime_records=[{**record,'path':record['path'][8:]} for record in records if record['path'].startswith('runtime/')]
    code_records={record['path'][5:]:record for record in records if record['path'].startswith('code/')}
    need(len(runtime_records)==RUNTIME_FILES and sum(row['bytes'] for row in runtime_records)==RUNTIME_BYTES
         and hashlib.sha256(canonical(runtime_records)).hexdigest()==SOURCE,'candidate_runtime_identity')
    need(set(code_records)=={'adapter.py','trial_cooperative.py','runtime-manifest.json'}
         and all(code_records[name]['sha256']==pin for name,pin in PINS.items()),'candidate_code_pin')
    _CODE_MEMBER_SHA256={name:record['sha256'] for name,record in code_records.items()}
    inner=json.loads(public_bytes(CODE/'runtime-manifest.json',65536),object_pairs_hook=unique)
    need(type(inner) is dict and set(inner)=={'records','runtime_sha256','lock_sha256','requirements','python_executable_sha256'}
         and canonical(inner['records'])==canonical(runtime_records)
         and inner['runtime_sha256']==SOURCE and inner['lock_sha256']==LOCK
         and inner['python_executable_sha256']==PYTHON_SHA and len(inner['requirements'])==51,'runtime_manifest_pin')
    need(Path('/usr/local/bin/python').resolve()==Path('/usr/local/bin/python3.12')
         and hashlib.sha256(Path('/usr/local/bin/python').read_bytes()).hexdigest()==PYTHON_SHA,'python_pin')
    deployed_source()
    # Parent never opens input bodies or the input manifest. The child does all
    # five-file/seal/original integrity work under its original wall stopwatch.
    return {name:file_metadata(INPUT/name,maximum) for name,maximum in INPUT_MAX.items()}


def sample_cgroup():
    root=Path('/sys/fs/cgroup')
    def read(name):
        raw=(root/name).read_text();need(len(raw)<=16384,'cgroup_read_bound');return raw
    quota,period=map(int,read('cpu.max').split())
    memory,swap=int(read('memory.max')),int(read('memory.swap.max'))
    need(quota==50000 and period==100000 and memory==499998720 and swap==0,'actual_cgroup_profile')
    events={key:int(value) for key,value in (row.split() for row in read('memory.events').splitlines())}
    return {'cpu_quota_us':quota,'cpu_period_us':period,'memory_max':memory,'swap_max':swap,
        'memory_current':int(read('memory.current')),'memory_peak':int(read('memory.peak')),
        'oom_kill':events.get('oom_kill',0)}


def parse_events(raw,*,settled):
    need(len(raw)<=CAP,'stdout_bound')
    lines=raw.splitlines(keepends=True)
    if lines and not lines[-1].endswith(b'\n'):
        need(not settled,'unterminated_final_event');lines.pop()
    need(len(lines)<=MAX_EVENTS,'event_count')
    events=[];finished=False
    for line in lines:
        need(len(line)<=65536 and not finished,'event_line_or_lifecycle')
        value=json.loads(line,object_pairs_hook=unique)
        need(type(value) is dict and value.get('event') in ('progress','result')
             and value.get('stage') in STAGES,'event_schema')
        elapsed=value.get('elapsed_seconds')
        need(type(elapsed) in (int,float) and math.isfinite(elapsed) and elapsed>=0,'event_elapsed')
        finished=value['event']=='result';events.append(value)
    return events


def deadline_reason(now,child_deadline,whole_deadline):
    return 'whole_deadline' if now>=whole_deadline else 'child_deadline' if now>=child_deadline else None


def capture(buffer,chunk):
    remaining=CAP-len(buffer);buffer.extend(chunk[:remaining])
    need(len(chunk)<=remaining,'stream_bound')


def settle_child(child):
    if child is None:return {'child_created':False,'reaped':True,'group_absent':True}
    need(type(child.pid) is int and child.pid>1 and child.pid!=os.getpid(),'owned_child_pid')
    killed=False
    if child.poll() is None:
        need(os.getpgid(child.pid)==child.pid,'owned_session_required')
        try:os.killpg(child.pid,signal.SIGKILL);killed=True
        except ProcessLookupError:pass
    code=child.wait(timeout=5)
    try:os.killpg(child.pid,0);absent=False
    except ProcessLookupError:absent=True
    need(absent,'owned_group_still_present')
    return {'child_created':True,'child_pid':child.pid,'reaped':True,'group_absent':True,
            'forced_kill':killed,'returncode':code}


def finish(child,records,writer=save,settler=settle_child):
    # The owned process is killed/reaped before ANY final receipt write, even
    # when output parsing, sampling or later persistence fails.
    cleanup=settler(child)
    writer(ATTEMPT/'hosted-cleanup-original.json',cleanup)
    for name,value in records.items():writer(ATTEMPT/name,value)
    return cleanup


def monitor(child,whole_deadline,stdout,stderr,samples,*,launched):
    child_deadline=launched+CHILD_SECONDS
    next_sample=launched+20;next_notice=launched+55
    with selectors.DefaultSelector() as selector:
        for stream,label in ((child.stdout,'stdout'),(child.stderr,'stderr')):
            os.set_blocking(stream.fileno(),False);selector.register(stream,selectors.EVENT_READ,label)
        while selector.get_map() or child.poll() is None:
            need(not _interrupted,'operator_interrupted')
            now=time.monotonic();reason=deadline_reason(now,child_deadline,whole_deadline)
            need(reason is None,reason)
            for key,_ in selector.select(min(.25,child_deadline-now,whole_deadline-now)):
                chunk=os.read(key.fileobj.fileno(),min(65536,CAP+1-len(stdout if key.data=='stdout' else stderr)))
                if not chunk:selector.unregister(key.fileobj);continue
                buffer=stdout if key.data=='stdout' else stderr
                capture(buffer,chunk)
            if now>=next_sample:
                samples.append({'parent_elapsed_seconds':now-launched,**sample_cgroup()});next_sample=now+20
            if now>=next_notice:
                events=parse_events(bytes(stdout),settled=False);last=events[-1] if events else {}
                count=last.get('validated_counts',{}).get('verified_entries',0)
                need(type(count) is int and 0<=count<=423,'progress_count')
                print(json.dumps({'event':'hosted_progress','elapsed_seconds':round(now-launched),
                    'phase':last.get('stage','setup'),'verified_entries':count,'events':len(events)}),flush=True)
                next_notice=now+55
    need(deadline_reason(time.monotonic(),child_deadline,whole_deadline) is None,'deadline_at_exit')


def receipt_file(path,maximum):
    """Bounded stable read of one private receipt; never return/log body text."""
    need(path.resolve(strict=True)==path,'receipt_path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_uid==before.st_gid==10001
             and before.st_nlink==1 and stat.S_IMODE(before.st_mode)==0o600
             and 0<=before.st_size<=maximum,'receipt_metadata')
        raw=stream.read(maximum+1);after=os.fstat(stream.fileno())
    def identity(info):
        return (info.st_dev,info.st_ino,info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode),
                info.st_nlink,info.st_size,info.st_mtime_ns,info.st_ctime_ns)
    need(len(raw)==before.st_size and identity(before)==identity(after)
         ==identity(path.lstat()),'receipt_changed')
    return {'identity':identity(before),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},raw


def receipt_snapshot(root,*,with_verdict=False):
    result={}
    maxima={**RECEIPT_MAX,**({'hosted-parent-verdict-original.json':1048576} if with_verdict else {})}
    for name,maximum in maxima.items():
        record,_raw=receipt_file(root/name,maximum);result[name]=record
    return result


def receipt_inventory_sha256(snapshot):
    metadata={name:{'bytes':record['bytes'],'sha256':record['sha256']}
              for name,record in snapshot.items()}
    return hashlib.sha256(canonical(metadata)).hexdigest()


def prior_cleanup_verified():
    """Preserve the15 already-settled old outputs; never signal historic PIDs."""
    first=receipt_snapshot(OLD)
    second=receipt_snapshot(OLD/'attempt-02',with_verdict=True)
    need(receipt_inventory_sha256(first)==PRIOR_INVENTORIES['first']
         and receipt_inventory_sha256(second)==PRIOR_INVENTORIES['attempt02'],'prior_inventory_pin')
    for root,expected_pid in ((OLD,111),(OLD/'attempt-02',208)):
        _metadata,raw=receipt_file(root/'hosted-cleanup-original.json',1048576)
        value=json.loads(raw,object_pairs_hook=unique)
        need(type(value) is dict and value.get('child_created') is True
             and type(value.get('child_pid')) is int and value['child_pid']==expected_pid
             and value.get('reaped') is True and value.get('group_absent') is True
             and value.get('forced_kill') is True and type(value.get('returncode')) is int
             and value['returncode']==-signal.SIGKILL,'prior_cleanup_unverified')
    need(receipt_snapshot(OLD)==first and receipt_snapshot(OLD/'attempt-02',with_verdict=True)==second,
         'prior_originals_changed')
    return {'first':first,'attempt02':second}


def prior_snapshot():
    return {'first':receipt_snapshot(OLD),'attempt02':receipt_snapshot(OLD/'attempt-02',with_verdict=True)}


def create_attempt_directory():
    # mkdir is the exclusive latch. An existing directory/symlink refuses;
    # neither prior originals nor any attempt02 file is overwritten or moved.
    ATTEMPT.mkdir(mode=0o700,parents=False,exist_ok=False)
    directory(ATTEMPT,0o700)


def final_parent_verdict(child,records,*,identities,prior,samples,before,events,reason,whole_started,whole_deadline,launched):
    cleanup=finish(child,records)
    need(cleanup.get('child_created') is True and cleanup.get('reaped') is True
         and cleanup.get('group_absent') is True,'owned_cleanup_unverified')
    finals=[row for row in events if row['event']=='result']
    good=(not _interrupted and reason is None and cleanup.get('returncode')==0
          and cleanup.get('forced_kill') is False and not records['hosted-stderr-private.bin']
          and len(finals)==1 and finals[0].get('ok') is True and finals[0]['stage']=='complete'
          and finals[0]['elapsed_seconds']<=900
          and finals[0].get('validated_counts')=={'verified_entries':423,'accounts':8,'held_positions':2}
          and finals[0].get('runtime')=={'source_sha256':SOURCE,'files':143,'lock_sha256':LOCK,
              'dependencies':51,'python':'3.12.14','machine':'x86_64','uid':10001})
    good=bool(good and all(sample['memory_peak']<=499998720
              and sample['oom_kill']==before['oom_kill'] for sample in samples))
    # The durable final file is deliberately later than ALL seven originals,
    # settled owned cleanup, unchanged staged inputs and unchanged prior files.
    current=receipt_snapshot(ATTEMPT)
    need(all(file_metadata(INPUT/name,maximum)==identities[name]
             for name,maximum in INPUT_MAX.items()),'input_metadata_changed')
    need(prior_snapshot()==prior,'prior_originals_changed')
    need(public_snapshot(_PUBLIC_RECORDS)==_PUBLIC_BEFORE,'candidate_public_changed')
    deployed_source()
    need(receipt_snapshot(ATTEMPT)==current,'attempt_originals_changed')
    post_cleanup=sample_cgroup()
    sample_keys={'cpu_quota_us','cpu_period_us','memory_max','swap_max','memory_current','memory_peak','oom_kill'}
    need(type(post_cleanup) is dict and set(post_cleanup)==sample_keys
         and all(type(value) is int and 0<=value<=2**63-1 for value in post_cleanup.values()),
         'post_cleanup_resource_schema')
    need(type(launched) in (int,float) and math.isfinite(launched),'launch_clock')
    post_elapsed=time.monotonic()-launched
    need(math.isfinite(post_elapsed) and post_elapsed>=0,'post_cleanup_clock')
    last_elapsed=max((sample.get('parent_elapsed_seconds',0) for sample in samples),default=0)
    prior_peak=max([before['memory_peak']]+[sample['memory_peak'] for sample in samples])
    post_cleanup_ok=(all(post_cleanup[key]==before[key]
        for key in ('cpu_quota_us','cpu_period_us','memory_max','swap_max','oom_kill'))
        and before['oom_kill']==0 and post_cleanup['memory_current']<=499998720
        and prior_peak<=post_cleanup['memory_peak']<=499998720 and post_elapsed>=last_elapsed)
    post_cleanup['parent_elapsed_seconds']=post_elapsed
    good=bool(good and post_cleanup_ok)
    now=time.monotonic();whole_seconds=now-whole_started
    final_reason=reason
    if not post_cleanup_ok:final_reason=reason or 'post_cleanup_resource_mismatch'
    if _interrupted:good=False;final_reason=reason or 'operator_interrupted'
    if now>=whole_deadline or whole_seconds>=WHOLE_SECONDS:
        good=False;final_reason=reason or 'whole_deadline'
    if not good and final_reason is None:final_reason='child_acceptance_incomplete'
    verdict={'format':'paper18-cooperative-hosted-parent-verdict-v1','attempt':1,'ok':good,
        'fixed_reason':final_reason,'monitor_reason':reason,'whole_seconds':whole_seconds,
        'prior_inventory_sha256':PRIOR_INVENTORIES,
        'candidate_source_sha256':SOURCE,'public_package_sha256':PACKAGE_SHA256,
        'public_package_manifest_sha256':_PACKAGE_MANIFEST_SHA256,
        'parent_post_cleanup_sample':post_cleanup,
        'reviewed_head':REVIEWED_HEAD,'reviewed_ci_run':REVIEWED_CI_RUN,
        'events':len(events),'stdout_bytes':len(records['hosted-stdout-private.bin']),
        'stderr_bytes':len(records['hosted-stderr-private.bin']),'reaped':True,'group_absent':True,
        'all_seven_originals_verified':True,'input_metadata_unchanged':True,
        'prior_originals_unchanged':True,'automatic_retry':False,'production_changes':0,
        'receipt_sha256':{name:record['sha256'] for name,record in current.items()}}
    save(ATTEMPT/'hosted-parent-verdict-original.json',verdict)
    print(json.dumps({key:verdict[key] for key in ('ok','fixed_reason','events','stdout_bytes',
          'stderr_bytes','reaped','group_absent','automatic_retry','production_changes')}),flush=True)
    return 0 if good else 1


def run_once():
    whole_started=time.monotonic();whole_deadline=whole_started+WHOLE_SECONDS
    ready_pins();enter_owned_identity();identities=preflight();before=sample_cgroup()
    prior=prior_cleanup_verified()
    need(not _interrupted,'operator_interrupted')
    need(time.monotonic()+CHILD_SECONDS<=whole_deadline,'preparation_budget_exhausted')
    create_attempt_directory()
    save(ATTEMPT/'hosted-attempt-original.json',{'format':'paper18-cooperative-hosted-attempt-v1',
        'parent_operator_sha256':PARENT_OPERATOR_SHA256,
        'candidate_files':143,'candidate_bytes':2162536,'deployed_app_source_sha256':APP_SOURCE,
        'code_sha256':_CODE_MEMBER_SHA256,'runtime_source_sha256':SOURCE,'input_manifest_sha256':INPUT_SEAL,
        'target':TARGET,'child_seconds':900,'whole_seconds':1050,'automatic_retry':False,
        'app_pid_cgroup_correlated':False,'readonly_root_claim':False,'readonly_mount_claim':False,
        'whole_current_cgroup':True,'peak_may_predate_attempt':True,'baseline_subtracted':False,
        'prior_inventory_sha256':PRIOR_INVENTORIES,
        'public_package_sha256':PACKAGE_SHA256,'public_package_manifest_sha256':_PACKAGE_MANIFEST_SHA256,
        'reviewed_head':REVIEWED_HEAD,'reviewed_ci_run':REVIEWED_CI_RUN})
    child=None;launched=None;stdout=bytearray();stderr=bytearray();samples=[before];reason=None;events=[]
    try:
        need(not _interrupted,'operator_interrupted')
        command="import sys;sys.path.insert(0,"+repr(str(CODE))+");import trial_cooperative;trial_cooperative.main()"
        launched=time.monotonic()
        need(launched+CHILD_SECONDS<=whole_deadline,'preparation_budget_exhausted')
        child=subprocess.Popen(['/usr/local/bin/python','-I','-B','-c',command],cwd=str(STAGING),
            env=child_environment(),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            close_fds=True,start_new_session=True)
        monitor(child,whole_deadline,stdout,stderr,samples,launched=launched)
        events=parse_events(bytes(stdout),settled=True)
    except BaseException as error:
        reason=str(error) if type(error) is Refused else 'hosted_operator_failed'
        try:events=parse_events(bytes(stdout),settled=False)
        except BaseException:events=[]
    finally:
        records={'hosted-stdout-private.bin':bytes(stdout),'hosted-stderr-private.bin':bytes(stderr),
            'hosted-events-original.json':events,'hosted-samples-original.json':samples,
            'hosted-process-original.json':{'reason':reason,'stdout_bytes':len(stdout),'stderr_bytes':len(stderr),
                'whole_seconds':time.monotonic()-whole_started}}
        try:
            result=final_parent_verdict(child,records,identities=identities,prior=prior,
                samples=samples,before=before,events=events,reason=reason,
                whole_started=whole_started,whole_deadline=whole_deadline,launched=launched)
        finally:
            if child is not None:
                child.stdout.close();child.stderr.close()
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run-reviewed-cooperative-attempt',action='store_true')
    args=parser.parse_args()
    result=1
    try:
        need(args.run_reviewed_cooperative_attempt and os.getpid()>1,'separate_cooperative_trial_authorization_required')
        for signum in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(signum,mark_interrupted)
        result=run_once()
    except BaseException as error:
        reason=str(error) if type(error) is Refused else 'hosted_operator_failed'
        print(json.dumps({'ok':False,'fixed_reason':reason,'automatic_retry':False}))
    raise SystemExit(result)
