"""PREPARED one-shot native-host operator; no staging or authorization surrogate.

Run only as a separately spawned reviewed Python process, never PID1/a Console
REPL. Root must approve transfer and pin this source before explicit dispatch.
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
TARGET={'RAILWAY_PROJECT_ID':'38facb49-4de9-4d66-85aa-2861e0306dcf',
        'RAILWAY_ENVIRONMENT_ID':'9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
        'RAILWAY_SERVICE_ID':'8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
        'RAILWAY_DEPLOYMENT_ID':'60748965-98e6-45c2-80b0-d87f3718b8ba'}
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
    writer(STAGING/'hosted-cleanup-original.json',cleanup)
    for name,value in records.items():writer(STAGING/name,value)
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


def run_once():
    whole_started=time.monotonic();whole_deadline=whole_started+WHOLE_SECONDS
    enter_owned_identity();identities=preflight();before=sample_cgroup()
    need(not _interrupted,'operator_interrupted')
    need(time.monotonic()+CHILD_SECONDS<=whole_deadline,'preparation_budget_exhausted')
    save(STAGING/'hosted-attempt-original.json',{'format':'paper18-hosted-one-attempt-v1',
        'code_sha256':PINS,'runtime_source_sha256':SOURCE,'input_manifest_sha256':INPUT_SEAL,
        'target':TARGET,'child_seconds':900,'whole_seconds':1050,'automatic_retry':False,
        'app_pid_cgroup_correlated':False,'readonly_root_claim':False,'readonly_mount_claim':False,
        'whole_current_cgroup':True,'peak_may_predate_attempt':True,'baseline_subtracted':False})
    child=None;stdout=bytearray();stderr=bytearray();samples=[before];reason=None;events=[]
    try:
        need(not _interrupted,'operator_interrupted')
        command="import sys;sys.path.insert(0,"+repr(str(CODE))+");import trial_hosted;trial_hosted.main()"
        launched=time.monotonic()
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
        try:cleanup=finish(child,records)
        finally:
            if child is not None:
                child.stdout.close();child.stderr.close()
    finals=[row for row in events if row['event']=='result']
    good=(not _interrupted and reason is None and cleanup.get('returncode')==0 and cleanup.get('forced_kill') is False
          and not stderr and len(finals)==1 and finals[0].get('ok') is True and finals[0]['stage']=='complete'
          and finals[0]['elapsed_seconds']<=900
          and finals[0].get('validated_counts')=={'verified_entries':423,'accounts':8,'held_positions':2})
    good=bool(good and all(sample['memory_peak']<=499998720 and sample['oom_kill']==before['oom_kill'] for sample in samples))
    need(all(file_metadata(INPUT/name,maximum)==identities[name] for name,maximum in INPUT_MAX.items()),'input_metadata_changed')
    print(json.dumps({'ok':good,'fixed_reason':reason,'events':len(events),'stdout_bytes':len(stdout),
        'stderr_bytes':len(stderr),'reaped':cleanup['reaped'],'automatic_retry':False,'production_changes':0}),flush=True)
    return 0 if good else 1


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--run-reviewed',action='store_true')
    args=parser.parse_args()
    result=1
    try:
        need(args.run_reviewed and os.getpid()>1,'explicit_separate_reviewed_dispatch_required')
        for signum in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(signum,mark_interrupted)
        result=run_once()
    except BaseException as error:
        reason=str(error) if type(error) is Refused else 'hosted_operator_failed'
        print(json.dumps({'ok':False,'fixed_reason':reason,'automatic_retry':False}))
    raise SystemExit(result)
