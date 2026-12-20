"""One bounded public bootstrap composition, never hosted/resource qualification.

Reuse the reviewed old supervisor's pure save/reap helpers without modifying it.
Only the owned child imports/builds the915-minute fixture. The measured stages
run actual source-store/feed restoration and one economic bootstrap with the
SAME SourceRecipeReader. Zero held positions are covered by this small probe.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import selectors
import signal
import stat
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
WORKER=HERE.parents[1]
PYTHON=Path('/private/tmp/dashboard-fresh-test-runtime-20261219-xsc3pkx1/venv/bin/python')
LEGACY=HERE.parent/'paper18-source-profile-20261216/profile.py'
PARENT_SECONDS,CHILD_SECONDS,CLEANUP_RESERVE_SECONDS=180,175,3
PERIOD_SECONDS=.01
MAX_EVENTS,MAX_EVENT_BYTES,MAX_CHILD_BYTES=8,16384,65536
FORMAT='dashboard-cooperative-bootstrap-profile-event-v1'
PHASES=('setup_reference','source_restore','bootstrap_replay')
CLAIMS={'public_synthetic_only':True,'bootstrap_only':True,'held_positions_covered':False,
        'full_service_recovery':False,'native_authentication':False,'hosted_acceptance':False,
        'target_quota_acceptance':False,'profitability':False,'production_writes':False,
        'provider_requests':False,'cold_filesystem_cache':False}
FIXTURES=('tests/__init__.py','tests/security_support.py','tests/test_prospective_artifacts.py',
          'tests/test_prospective_source_v3.py','tests/test_prospective_source_feed.py',
          'tests/test_prospective_ga_v3_model.py','tests/test_prospective_runtime.py',
          'tests/test_provider_recorded_transport_v3.py','tests/test_provider_contract.py',
          'tests/test_exact_rehearsal.py')
COUNT_KEYS={'marks','recipes','packets_and_seals','economic_entries','accounts','held_positions','reader_cached'}
PROOFS={'entry_wire','head','state_wire','history_wire','source_history','source_series','shared_reader','bounded_cache'}
_interrupted=False


class Refused(RuntimeError):pass


def need(value):
    if not value:raise Refused('public_bootstrap_profile_refused')


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def load_public(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def sources():
    identity=load_public(WORKER/'vonneumann/server/runtime_identity.py','_bootstrap_profile_identity')
    files={name:hashlib.sha256((WORKER/name).read_bytes()).hexdigest() for name in FIXTURES}
    files['profile.py']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    files['test_profile.py']=hashlib.sha256((HERE/'test_profile.py').read_bytes()).hexdigest()
    files['legacy_supervisor.py']=hashlib.sha256(LEGACY.read_bytes()).hexdigest()
    files['README.md']=hashlib.sha256((HERE/'README.md').read_bytes()).hexdigest()
    files['requirements-dev.txt']=hashlib.sha256((WORKER/'requirements-dev.txt').read_bytes()).hexdigest()
    return {'runtime':identity.source_identity(WORKER),'public_support_sha256':files}


def child_guard(event,args):
    if event in ('subprocess.Popen','os.system','os.fork','os.posix_spawn'):
        raise Refused('public_bootstrap_profile_refused')
    if event=='open' and isinstance(args[0],(str,bytes)):
        path=Path(os.fsdecode(args[0]))
        need('ssl' not in path.parts and not any(part.startswith('.env') for part in path.parts))


def number(value):
    need(type(value) in (int,float) and math.isfinite(value) and 0<=value<=1_000_000)


def validate_event(value):
    need(type(value) is dict and value.get('format')==FORMAT)
    kind=value.get('kind')
    if kind=='phase_begin':
        need(set(value)=={'format','kind','phase'} and value['phase'] in PHASES)
    elif kind=='phase_complete':
        need(set(value)=={'format','kind','phase','wall_seconds','cpu_seconds','counts','heartbeat'})
        need(value['phase'] in PHASES);number(value['wall_seconds']);number(value['cpu_seconds'])
        need(type(value['counts']) is dict and set(value['counts'])==COUNT_KEYS)
        need(all(type(v) is int and 0<=v<=1_000_000 for v in value['counts'].values()))
        pulse=value['heartbeat']
        if value['phase']=='setup_reference':need(pulse is None)
        else:
            need(type(pulse) is dict and set(pulse)=={'ticks','period_seconds','max_gap_seconds','max_lag_seconds'})
            need(type(pulse['ticks']) is int and 0<=pulse['ticks']<=100000)
            for name in ('period_seconds','max_gap_seconds','max_lag_seconds'):number(pulse[name])
            need(pulse['period_seconds']==PERIOD_SECONDS and pulse['max_lag_seconds']<=pulse['max_gap_seconds'])
    elif kind=='result':
        need(set(value)=={'format','kind','outcome','completed_phases','proofs','budget','claims','process_peak_rss_bytes'})
        need(value['outcome'] in ('complete','failed','time_budget'))
        need(type(value['completed_phases']) is list and value['completed_phases']==list(PHASES[:len(value['completed_phases'])]))
        need(type(value['claims']) is dict and value['claims']==CLAIMS
             and all(type(v) is bool for v in value['claims'].values()))
        rss=value['process_peak_rss_bytes']
        need(rss is None or (type(rss) is int and 0<rss<=2**40))
        need(type(value['proofs']) is dict and set(value['proofs'])==PROOFS
             and all(type(v) is bool for v in value['proofs'].values()))
        budget=value['budget']
        need(type(budget) is dict and set(budget)=={'method','checkpoint_import','max_seconds','max_bytes','max_pages',
            'max_entries','elapsed_seconds','fetched_wire_bytes','pages','replayed_entries','limit_reason'})
        need(budget['method']=='full_original_verification_and_replay' and budget['checkpoint_import'] is False)
        policy_keys=('max_seconds','max_bytes','max_pages','max_entries')
        need(all(type(budget[k]) is int for k in policy_keys))
        need(tuple(budget[k] for k in policy_keys)==(900,134217728,4096,1024))
        number(budget['elapsed_seconds'])
        need(all(type(budget[k]) is int and budget[k]>=0 for k in ('fetched_wire_bytes','pages','replayed_entries')))
        need(budget['limit_reason'] in (None,'recovery_time_limit','recovery_byte_limit','recovery_page_limit','recovery_entry_limit'))
        if value['outcome']=='complete':
            need(value['completed_phases']==list(PHASES) and all(value['proofs'].values())
                 and budget['limit_reason'] is None and rss is not None)
            need(budget['elapsed_seconds']<=budget['max_seconds']
                 and budget['fetched_wire_bytes']<=budget['max_bytes']
                 and budget['pages']<=budget['max_pages']
                 and budget['replayed_entries']<=budget['max_entries'])
    else:raise Refused('public_bootstrap_profile_refused')
    return value


class Events:
    def __init__(self):self.events=[];self.total=0;self.active=None;self.completed=[];self.finished=False
    def add_line(self,raw):
        need(type(raw) is bytes and raw.endswith(b'\n') and len(raw)<=MAX_EVENT_BYTES)
        def pairs(items):
            result={}
            for key,value in items:need(key not in result);result[key]=value
            return result
        value=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(Refused()))
        validate_event(value)
        need(raw==canonical(value)+b'\n' and not self.finished and len(self.events)<MAX_EVENTS
             and self.total+len(raw)<=MAX_CHILD_BYTES)
        if value['kind']=='phase_begin':
            need(self.active is None and len(self.completed)<len(PHASES) and value['phase']==PHASES[len(self.completed)])
            self.active=value['phase']
        elif value['kind']=='phase_complete':
            need(self.active==value['phase']);self.completed.append(self.active);self.active=None
        else:
            need(value['completed_phases']==self.completed)
            if value['outcome']=='complete':need(self.active is None and self.completed==list(PHASES))
            self.finished=True
        self.events.append(value);self.total+=len(raw)


class Heartbeat:
    """Observe elapsed scheduler gaps, including the initial and final tails."""
    def __init__(self,clock=time.perf_counter):
        self.clock=clock;self.active=False;self.last=0.;self.ticks=0;self.maximum=0.
    def begin(self):
        self.last=self.clock();self.ticks=0;self.maximum=0.;self.active=True
    def sample(self):
        if self.active:
            now=self.clock();self.maximum=max(self.maximum,now-self.last);self.last=now;self.ticks+=1
    def end(self):
        self.sample();self.active=False
        return {'ticks':self.ticks,'period_seconds':PERIOD_SECONDS,'max_gap_seconds':self.maximum,
                'max_lag_seconds':max(0.,self.maximum-PERIOD_SECONDS)}
    async def run(self,stop):
        import asyncio
        while not stop.is_set():
            await asyncio.sleep(PERIOD_SECONDS);self.sample()


def emit(value):
    validate_event(value);raw=canonical(value)+b'\n';need(len(raw)<=MAX_EVENT_BYTES)
    sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()


def child(started):
    sys.addaudithook(child_guard);sys.path.insert(0,str(WORKER))
    from tests.security_support import deny_network
    with deny_network():
        import asyncio
        import resource
        from types import SimpleNamespace
        from uuid import UUID
        from tests.test_prospective_artifacts import literal_recipe
        from tests.test_prospective_source_v3 import OWNER,RUN,MARKET,PROCESS,PRINCIPAL,PACKAGE,START,END
        from tests.test_prospective_source_feed import SourceJournal
        from tests.test_prospective_runtime import MemoryJournal
        from tests.test_prospective_ga_v3_model import fill_policy,new_inputs
        from vonneumann.core.prospective_artifacts import SourceRecipeStore,history_recipe,series_recipe
        from vonneumann.core.prospective_recovery import RecoveryBudget,RecoveryPolicy
        from vonneumann.core.prospective_runtime import ProspectiveRuntime,JournalEntry,_decoded
        from vonneumann.market import provider_acquisition_v3 as a,prospective_source_v3 as source
        from vonneumann.market.provider_recorded_transport_v3 import PreparedPacket
        from vonneumann.research.prospective_ga_v3_policy import V3Config,SourceBinding
        from vonneumann.research import numeric_wire
        from vonneumann.server.prospective_source_feed import ProspectiveSourceFeed,encode_packet
        budget=RecoveryBudget(RecoveryPolicy());completed=[];proofs=dict.fromkeys(PROOFS,False)
        counts=dict.fromkeys(COUNT_KEYS,0)
        def check_setup():need(time.monotonic()-started<CHILD_SECONDS)
        def check():budget.check();check_setup()
        def begin(phase):emit({'format':FORMAT,'kind':'phase_begin','phase':phase});return time.perf_counter(),time.process_time()
        def end(phase,timing,pulse=None):
            emit({'format':FORMAT,'kind':'phase_complete','phase':phase,'wall_seconds':time.perf_counter()-timing[0],
                'cpu_seconds':time.process_time()-timing[1],'counts':dict(counts),'heartbeat':pulse})
            completed.append(phase)
        async def operation():
            nonlocal budget
            timing=begin('setup_reference');journal=SourceJournal();pairs=[]
            for index in range(915):check_setup();pairs.append(literal_recipe(index))
            marks=tuple(mark for mark,_ in pairs)
            reference=source.SealReference(OWNER,RUN,MARKET,str(UUID(int=700001)),source.record_set_digest(marks),
                915,START,END,END*1000000+source.COMPLETION_MARGIN_US,PACKAGE)
            history,hrecipe=history_recipe(marks,reference);series,srecipe=series_recipe(history)
            need(history.sha256=='e61da51f99f67952da5308a1aafcbf513df2240cd906b4afe1db87b36ab342ff')
            need(series.sha256=='ec03e8d9058b6c0e4a9980cc144fe252f5be7aea385fb9a3e7d6d478b188ab85')
            proofs['source_history']=proofs['source_series']=True
            for mark,recipe in pairs:
                check_setup();inputs=recipe.to_dict()['inputs'];data=dict(inputs['binding'])
                data['endpoint_bindings']=tuple(tuple(pair) for pair in data['endpoint_bindings'])
                binding=a.IssuerBinding(**data)
                capsules=tuple(a.decode_capsule(raw.encode(),binding) for raw in inputs['capsules'])
                ref=mark.to_dict()['reference'];prepared=PreparedPacket(binding,
                    *(item.to_dict()['record_id'] for item in capsules),ref['observation_id'],1,2)
                packet=SimpleNamespace(prepared=prepared,capsules=capsules,completed=True,failure_code=None,diagnostics=())
                wire=encode_packet(packet,a.ClockBound(**_decoded(inputs['clock'])))
                journal.sources[ref['record_admission_id']]={'packet_id':ref['record_admission_id'],'wire':wire,
                    'sha256':hashlib.sha256(wire).hexdigest(),'sequence':int(ref['ingest_sequence']),
                    'accepted_at_us':int(ref['accepted_at_us']),'receipt_sha256':ref['native_record_receipt_sha256']}
                await journal.put_artifact('mark',mark.sha256,recipe.wire)
            seal_wire=a.canonical({'kind':'seal','start_second':START,'end_second':END,
                'records_sha256':reference.records_sha256,'through_ingest_sequence':915})
            journal.sources[reference.seal_id]={'packet_id':reference.seal_id,'wire':seal_wire,
                'sha256':hashlib.sha256(seal_wire).hexdigest(),'sequence':916,
                'accepted_at_us':reference.sealed_at_us,'receipt_sha256':'b'*64}
            await journal.put_artifact('history',history.sha256,hrecipe.wire)
            await journal.put_artifact('series',series.sha256,srecipe.wire)
            config=V3Config(OWNER,RUN,MARKET,SourceBinding(OWNER,RUN,MARKET,PROCESS,PRINCIPAL,PACKAGE),fill_policy())
            expected_journal=MemoryJournal();artifact_map={('history',history.sha256):history,('series',series.sha256):series}
            expected=ProspectiveRuntime(OWNER,RUN,expected_journal,lambda kind,digest:artifact_map[kind,digest])
            candidate=expected.prepare_bootstrap(config,history,series,inputs=new_inputs((END+5)*1000000,54905000000))
            await expected.submit(candidate,command_id=str(UUID(int=990000)))
            entry_wire=expected_journal.rows[0].wire
            expected_state=numeric_wire.encode(expected.state.to_dict())
            expected_history=numeric_wire.encode(expected.history)
            counts.update(marks=915,recipes=917,packets_and_seals=916,economic_entries=1,accounts=8,held_positions=0)
            end('setup_reference',timing)
            # Release setup-only engines/capsules before the measured cold reader.
            del pairs,marks,capsules,packet,candidate,expected,expected_journal,artifact_map
            store=SourceRecipeStore(journal,OWNER,RUN)
            feed=ProspectiveSourceFeed(binding,PACKAGE,journal,store,lambda:(_ for _ in ()).throw(Refused()))
            following=ProspectiveRuntime(OWNER,RUN,MemoryJournal(),store.reader)
            budget=RecoveryBudget(RecoveryPolicy());store.set_recovery_budget(budget);feed.set_recovery_budget(budget)
            pulse=Heartbeat();stop=asyncio.Event();task=asyncio.create_task(pulse.run(stop));await asyncio.sleep(0)
            try:
                timing=begin('source_restore');pulse.begin()
                await store.restore();await feed.restore();check()
                counts['reader_cached']=store.reader.cached_count
                proofs['shared_reader']=following._artifacts is store.reader and feed.store.reader is store.reader
                need(feed._history.wire==history.wire and feed._series.wire==series.wire and journal.admits==0)
                end('source_restore',timing,pulse.end())
                timing=begin('bootstrap_replay');pulse.begin()
                budget.check(pages=1,bytes=len(entry_wire));parsed=await JournalEntry.from_wire_async(entry_wire,check=check)
                following.begin_restore();budget.check(entries=1)
                await following.restore_page_async((parsed,),check=check);following.finish_restore();check()
                state=following.state.to_dict();history_value=await following.history_async(check=check)
                proofs['entry_wire']=parsed.wire==entry_wire
                proofs['head']=following.sequence==1 and following.head_sha256==hashlib.sha256(entry_wire).hexdigest()
                proofs['state_wire']=numeric_wire.encode(state)==expected_state
                proofs['history_wire']=numeric_wire.encode(history_value)==expected_history
                proofs['bounded_cache']=store.reader.cached_count<=3 and len(following._ledger._accepted)==1
                need(len(state['accounts'])==8 and state['positions']==[] and all(proofs.values()))
                counts['reader_cached']=store.reader.cached_count
                end('bootstrap_replay',timing,pulse.end())
            finally:
                pulse.end();stop.set();await task;await feed.close()
            check();return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        outcome='failed';rss=None
        try:rss=asyncio.run(operation());outcome='complete'
        except BaseException:outcome='time_budget' if time.monotonic()-started>=CHILD_SECONDS else 'failed'
        emit({'format':FORMAT,'kind':'result','outcome':outcome,'completed_phases':completed,
              'proofs':proofs,'budget':budget.to_dict(),'claims':CLAIMS,'process_peak_rss_bytes':rss})
        return 0 if outcome=='complete' else 1


def run_once(directory):
    global _interrupted
    started=time.monotonic();deadline=started+PARENT_SECONDS
    need(sys.version_info[:3]==(3,12,14) and sys.platform=='darwin' and platform.machine()=='arm64')
    need(Path(sys.executable).resolve()==PYTHON.resolve())
    need(directory.parent==Path('/private/tmp') and directory.name.startswith('dashboard-cooperative-bootstrap-profile-20261219-'))
    directory.mkdir(mode=0o700);need(stat.S_IMODE(directory.stat().st_mode)==0o700)
    legacy=load_public(LEGACY,'_reviewed_profile_supervisor');pins=sources()
    legacy.save_new(directory/'attempt.json',{'format':'dashboard-cooperative-bootstrap-attempt-v1','source_pins':pins,
        'parent_seconds':PARENT_SECONDS,'child_seconds':CHILD_SECONDS,'automatic_retry':False})
    events=Events();pending=b'';stderr_bytes=0;failure=None;process=None;cleanup=None
    def interrupted(*_):
        global _interrupted
        _interrupted=True
    handlers={sig:signal.signal(sig,interrupted) for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP)}
    try:
        environment=legacy.minimal_environment();environment.update(VN_DOTENV_DISABLED='1',TMPDIR=str(directory))
        process=subprocess.Popen([str(PYTHON),'-I','-B',str(Path(__file__).resolve()),'--child',str(os.getpid()),
            hashlib.sha256(canonical(pins)).hexdigest()],cwd=WORKER,env=environment,
            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True,start_new_session=True)
        with selectors.DefaultSelector() as selector:
            for pipe in (process.stdout,process.stderr):
                os.set_blocking(pipe.fileno(),False);selector.register(pipe,selectors.EVENT_READ)
            while selector.get_map():
                if _interrupted:failure='interrupted';break
                if time.monotonic()>=deadline-CLEANUP_RESERVE_SECONDS:failure='parent_deadline';break
                for key,_ in selector.select(min(.1,max(0,deadline-CLEANUP_RESERVE_SECONDS-time.monotonic()))):
                    data=os.read(key.fileobj.fileno(),4096)
                    if not data:selector.unregister(key.fileobj);continue
                    if key.fileobj is process.stderr:stderr_bytes+=len(data);raise Refused()
                    pending+=data;need(len(pending)+events.total<=MAX_CHILD_BYTES)
                    while b'\n' in pending:
                        line,pending=pending.split(b'\n',1);events.add_line(line+b'\n')
                    need(len(pending)<=MAX_EVENT_BYTES)
            need(not pending)
    except BaseException:
        failure=failure or ('interrupted' if _interrupted else 'supervisor_refused')
    finally:
        # No final write occurs until the exact owned child has been reaped.
        cleanup=legacy.finish_child(process,deadline)
        if process is not None:
            try:os.killpg(process.pid,0);cleanup['group_absent']=False
            except ProcessLookupError:cleanup['group_absent']=True
        else:cleanup['group_absent']=True
        for sig,handler in handlers.items():signal.signal(sig,handler)
    unchanged=sources()==pins;elapsed=time.monotonic()-started
    if elapsed>PARENT_SECONDS:failure=failure or 'parent_deadline'
    good=bool(failure is None and cleanup['reaped'] and cleanup['group_absent'] and cleanup['exit_code']==0
        and unchanged and events.finished and events.events[-1]['outcome']=='complete' and not _interrupted)
    result={'format':'dashboard-cooperative-bootstrap-result-v1','source_pins':pins,'source_unchanged':unchanged,
        'parent_seconds':PARENT_SECONDS,'child_seconds':CHILD_SECONDS,'elapsed_seconds':elapsed,'claims':CLAIMS,
        'events':events.events,'completed':good,'failure':failure,'cleanup':cleanup,'stderr_bytes':stderr_bytes,
        'output_bytes':events.total,'automatic_retry':False,'timing_scope':'local_arm64_bootstrap_only_no_target_extrapolation'}
    legacy.save_new(directory/'result.json',result)
    sys.stdout.buffer.write(canonical(result)+b'\n');sys.stdout.buffer.flush()
    return 0 if good else 1


def main():
    started=time.monotonic()
    if len(sys.argv)==4 and sys.argv[1]=='--child':
        need(os.getppid()==int(sys.argv[2]) and hashlib.sha256(canonical(sources())).hexdigest()==sys.argv[3])
        return child(started)
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--attempt-dir',type=Path,required=True)
    return run_once(parser.parse_args().attempt_dir)


if __name__=='__main__':
    try:raise SystemExit(main())
    except (Exception,KeyboardInterrupt):raise SystemExit(2)
