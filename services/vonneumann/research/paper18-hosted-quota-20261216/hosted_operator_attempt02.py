"""PREPARED separately authorized attempt02; never an automatic retry.

Derived from the frozen public operator4d21057e without changing that original.
Reuse only the reviewed fixed three code/five input copies; all NEW receipts go
to an exclusively created attempt02 subdirectory. No dispatch authorization is
implied. Preserve interruption handling and the original900/1050s deadlines.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import sys
import time

STAGING=Path('/tmp/dashboard-paper18-hosted-20261216-5f5a6a174ae74709a1c11f535e0105ab')
CODE,INPUT=STAGING/'code',STAGING/'input'
ATTEMPT=STAGING/'attempt-02'
FROZEN_OPERATOR_SHA256='4d21057ef27cea36521b41abbf3826c6f3dc1b46a4ea60cb9e3d078dfc110afd'
RECEIPT_MAX={
    'hosted-cleanup-original.json':1048576,'hosted-process-original.json':1048576,
    'hosted-attempt-original.json':1048576,'hosted-events-original.json':1048576,
    'hosted-samples-original.json':1048576,
    'hosted-stdout-private.bin':262144,'hosted-stderr-private.bin':262144}
PRIOR_CHILD_PID=111
PRIOR_INVENTORY_SHA256='468dd332b466b6f63d203ef95583713662e69518d5db2532e3bec0092cbe3828'
TARGET={'RAILWAY_PROJECT_ID':'38facb49-4de9-4d66-85aa-2861e0306dcf',
        'RAILWAY_ENVIRONMENT_ID':'9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
        'RAILWAY_SERVICE_ID':'8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
        'RAILWAY_DEPLOYMENT_ID':'6de5c84c-e346-4fd8-bbc4-9cb766cc166e'}
PINS={'trial_hosted.py':'7519dfb4226c5666b5a09e20bc3f66acb4abcb05e00768e2e5b2574ed11d39f5',
      'adapter.py':'905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
      'runtime-manifest.json':'8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8'}
INPUT_MAX={'originals.sqlite3':134217728,'descriptor.json':65536,'terminal.bin':1400000,
           'rescue.bin':524288,'INPUT-MANIFEST.json':16384}
INPUT_SEAL='e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293'
SOURCE='50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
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


def file_metadata(path,maximum):
    need(path.resolve(strict=True)==path,'staging_path')
    info=path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid==info.st_gid==10001 and info.st_nlink==1
         and stat.S_IMODE(info.st_mode)==0o444 and 0<info.st_size<=maximum,'staging_file')
    return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns


def public_bytes(path,maximum):
    before=file_metadata(path,maximum);fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as stream:raw=stream.read(maximum+1)
    need(len(raw)==before[2] and file_metadata(path,maximum)==before,'public_source_changed')
    return raw


def preflight():
    directory(STAGING,0o700);directory(CODE,0o555);directory(INPUT,0o555)
    need({path.name for path in CODE.iterdir()}==set(PINS)
         and {path.name for path in INPUT.iterdir()}==set(INPUT_MAX),'staging_inventory')
    source={name:public_bytes(CODE/name,131072) for name in PINS}
    need(all(hashlib.sha256(source[name]).hexdigest()==value for name,value in PINS.items()),'public_code_pin')
    need(Path('/usr/local/bin/python').resolve()==Path('/usr/local/bin/python3.12')
         and hashlib.sha256(Path('/usr/local/bin/python').read_bytes()).hexdigest()==PYTHON_SHA,'python_pin')
    manifest=json.loads(source['runtime-manifest.json'],object_pairs_hook=unique)
    need(manifest.get('runtime_sha256')==SOURCE and manifest.get('lock_sha256')==LOCK
         and len(manifest.get('records',[]))==142 and len(manifest.get('requirements',{}))==51,'runtime_manifest_pin')
    for row in manifest['records']:
        name=row['path'];need(type(name) is str and not name.startswith('/') and '..' not in Path(name).parts,'runtime_path')
        path=Path('/app')/name;need(path.resolve()==path,'runtime_path');raw=path.read_bytes()
        need(len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256'],'runtime_source_pin')
    # Parent never reads/hashes original bodies or the input manifest; child
    # verifies every staged input byte against e781 before canonical recovery.
    return {name:file_metadata(INPUT/name,maximum) for name,maximum in INPUT_MAX.items()}


def sample_cgroup():
    root=Path('/sys/fs/cgroup')
    def read(name):
        raw=(root/name).read_text();need(len(raw)<=16384,'cgroup_read_bound');return raw
    quota,period=map(int,read('cpu.max').split())
    memory,swap=int(read('memory.max')),int(read('memory.swap.max'))
    need(quota>0 and quota*2==period and memory==499998720 and swap==0,'actual_cgroup_profile')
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


def receipt_snapshot(root):
    result={}
    for name,maximum in RECEIPT_MAX.items():
        record,_raw=receipt_file(root/name,maximum);result[name]=record
    return result


def receipt_inventory_sha256(snapshot):
    metadata={name:{'bytes':record['bytes'],'sha256':record['sha256']}
              for name,record in snapshot.items()}
    return hashlib.sha256(canonical(metadata)).hexdigest()


def prior_cleanup_verified():
    """First attempt is settled/retained before any new attempt02 path exists."""
    before=receipt_snapshot(STAGING)
    need(receipt_inventory_sha256(before)==PRIOR_INVENTORY_SHA256,'prior_inventory_pin')
    def document(name):
        _record,raw=receipt_file(STAGING/name,RECEIPT_MAX[name])
        value=json.loads(raw,object_pairs_hook=unique)
        need(type(value) is dict,'prior_receipt_schema');return value
    cleanup=document('hosted-cleanup-original.json')
    need(set(cleanup)=={'child_created','child_pid','reaped','group_absent','forced_kill','returncode'}
         and cleanup['child_created'] is True and type(cleanup['child_pid']) is int
         and cleanup['child_pid']==PRIOR_CHILD_PID
         and cleanup['reaped'] is True and cleanup['group_absent'] is True
         and cleanup['forced_kill'] is True and type(cleanup['returncode']) is int
         and cleanup['returncode']==-signal.SIGKILL,'prior_cleanup_unverified')
    process=document('hosted-process-original.json')
    need(process.get('reason')=='operator_interrupted'
         and type(process.get('stdout_bytes')) is int and type(process.get('stderr_bytes')) is int
         and process['stdout_bytes']==before['hosted-stdout-private.bin']['bytes']
         and process['stderr_bytes']==before['hosted-stderr-private.bin']['bytes'],'prior_process_unverified')
    attempt=document('hosted-attempt-original.json')
    need(attempt.get('format')=='paper18-hosted-one-attempt-v1'
         and attempt.get('target')==TARGET and attempt.get('code_sha256')==PINS
         and attempt.get('runtime_source_sha256')==SOURCE
         and attempt.get('input_manifest_sha256')==INPUT_SEAL
         and type(attempt.get('child_seconds')) is int and attempt['child_seconds']==900
         and type(attempt.get('whole_seconds')) is int and attempt['whole_seconds']==1050
         and attempt.get('automatic_retry') is False,'prior_attempt_unverified')
    # Absence is checked without signalling a live process. Never kill/reap a
    # historic PID: only the new child returned by this dispatch is owned.
    try:os.killpg(PRIOR_CHILD_PID,0)
    except ProcessLookupError:pass
    else:raise Refused('prior_group_present')
    need(receipt_snapshot(STAGING)==before,'prior_originals_changed')
    return before


def create_attempt_directory():
    # mkdir is the exclusive latch. An existing directory/symlink refuses;
    # neither prior originals nor any attempt02 file is overwritten or moved.
    ATTEMPT.mkdir(mode=0o700,parents=False,exist_ok=False)
    directory(ATTEMPT,0o700)


def final_parent_verdict(child,records,*,identities,prior,samples,before,events,reason,whole_started,whole_deadline):
    cleanup=finish(child,records)
    need(cleanup.get('child_created') is True and cleanup.get('reaped') is True
         and cleanup.get('group_absent') is True,'owned_cleanup_unverified')
    finals=[row for row in events if row['event']=='result']
    good=(not _interrupted and reason is None and cleanup.get('returncode')==0
          and cleanup.get('forced_kill') is False and not records['hosted-stderr-private.bin']
          and len(finals)==1 and finals[0].get('ok') is True and finals[0]['stage']=='complete'
          and finals[0]['elapsed_seconds']<=900
          and finals[0].get('validated_counts')=={'verified_entries':423,'accounts':8,'held_positions':2})
    good=bool(good and all(sample['memory_peak']<=499998720
              and sample['oom_kill']==before['oom_kill'] for sample in samples))
    # The durable final file is deliberately later than ALL seven originals,
    # settled owned cleanup, unchanged staged inputs and unchanged prior files.
    current=receipt_snapshot(ATTEMPT)
    need(all(file_metadata(INPUT/name,maximum)==identities[name]
             for name,maximum in INPUT_MAX.items()),'input_metadata_changed')
    need(receipt_snapshot(STAGING)==prior,'prior_originals_changed')
    need(receipt_snapshot(ATTEMPT)==current,'attempt_originals_changed')
    now=time.monotonic();whole_seconds=now-whole_started
    final_reason=reason
    if _interrupted:good=False;final_reason=reason or 'operator_interrupted'
    if now>=whole_deadline or whole_seconds>=WHOLE_SECONDS:
        good=False;final_reason=reason or 'whole_deadline'
    verdict={'format':'paper18-hosted-parent-verdict-v1','attempt':2,'ok':good,
        'fixed_reason':final_reason,'monitor_reason':reason,'whole_seconds':whole_seconds,
        'prior_inventory_sha256':PRIOR_INVENTORY_SHA256,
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
    enter_owned_identity();identities=preflight();before=sample_cgroup()
    prior=prior_cleanup_verified()
    need(not _interrupted,'operator_interrupted')
    need(time.monotonic()+CHILD_SECONDS<=whole_deadline,'preparation_budget_exhausted')
    create_attempt_directory()
    save(ATTEMPT/'hosted-attempt-original.json',{'format':'paper18-hosted-attempt02-v1',
        'frozen_operator_sha256':FROZEN_OPERATOR_SHA256,
        'code_sha256':PINS,'runtime_source_sha256':SOURCE,'input_manifest_sha256':INPUT_SEAL,
        'target':TARGET,'child_seconds':900,'whole_seconds':1050,'automatic_retry':False,
        'app_pid_cgroup_correlated':False,'readonly_root_claim':False,'readonly_mount_claim':False,
        'whole_current_cgroup':True,'peak_may_predate_attempt':True,'baseline_subtracted':False,
        'prior_inventory_sha256':PRIOR_INVENTORY_SHA256})
    child=None;stdout=bytearray();stderr=bytearray();samples=[before];reason=None;events=[]
    try:
        need(not _interrupted,'operator_interrupted')
        command="import sys;sys.path.insert(0,"+repr(str(CODE))+");import trial_hosted;trial_hosted.main()"
        launched=time.monotonic()
        need(launched+CHILD_SECONDS<=whole_deadline,'preparation_budget_exhausted')
        child=subprocess.Popen(['/usr/local/bin/python','-I','-B','-c',command],cwd='/app',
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
                whole_started=whole_started,whole_deadline=whole_deadline)
        finally:
            if child is not None:
                child.stdout.close();child.stderr.close()
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run-reviewed-attempt-02',action='store_true')
    args=parser.parse_args()
    result=1
    try:
        need(args.run_reviewed_attempt_02 and os.getpid()>1,'separate_attempt02_authorization_required')
        for signum in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(signum,mark_interrupted)
        result=run_once()
    except BaseException as error:
        reason=str(error) if type(error) is Refused else 'hosted_operator_failed'
        print(json.dumps({'ok':False,'fixed_reason':reason,'automatic_retry':False}))
    raise SystemExit(result)
