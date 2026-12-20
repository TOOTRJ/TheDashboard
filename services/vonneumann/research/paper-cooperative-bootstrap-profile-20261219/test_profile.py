"""Pure guard checks; never construct the fixture or spawn a process."""
from __future__ import annotations

import ast
from copy import deepcopy
import importlib.util
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('_cooperative_bootstrap_profile',HERE/'profile.py')
profile=importlib.util.module_from_spec(spec);spec.loader.exec_module(profile)


def counts():
    return dict(marks=915,recipes=917,packets_and_seals=916,economic_entries=1,
                accounts=8,held_positions=0,reader_cached=3)


def result(outcome='complete'):
    return {'format':profile.FORMAT,'kind':'result','outcome':outcome,
        'completed_phases':list(profile.PHASES),
        'proofs':dict.fromkeys(profile.PROOFS,True),
        'budget':{'method':'full_original_verification_and_replay','checkpoint_import':False,
            'max_seconds':900,'max_bytes':134217728,'max_pages':4096,'max_entries':1024,
            'elapsed_seconds':1.,'fetched_wire_bytes':100,'pages':2,'replayed_entries':1,'limit_reason':None},
        'claims':dict(profile.CLAIMS),'process_peak_rss_bytes':123456}


def line(value):return profile.canonical(value)+b'\n'


def fill(events):
    for phase in profile.PHASES:
        events.add_line(line({'format':profile.FORMAT,'kind':'phase_begin','phase':phase}))
        events.add_line(line({'format':profile.FORMAT,'kind':'phase_complete','phase':phase,
            'wall_seconds':.02,'cpu_seconds':.01,'counts':counts(),
            'heartbeat':None if phase=='setup_reference' else {
                'ticks':2,'period_seconds':.01,'max_gap_seconds':.02,'max_lag_seconds':.01}}))


class ProfileGuards(unittest.TestCase):
    def test_complete_requires_exact_order_and_all_proofs(self):
        events=profile.Events();fill(events);events.add_line(line(result()))
        self.assertTrue(events.finished);self.assertEqual(len(events.events),7)
        bad=result();bad['proofs']['head']=False
        with self.assertRaises(profile.Refused):profile.validate_event(bad)
        with self.assertRaises(profile.Refused):profile.Events().add_line(line(result()))

    def test_partial_failure_is_not_completion(self):
        events=profile.Events()
        events.add_line(line({'format':profile.FORMAT,'kind':'phase_begin','phase':'setup_reference'}))
        failed=result('failed');failed.update(completed_phases=[],process_peak_rss_bytes=None)
        failed['proofs']=dict.fromkeys(profile.PROOFS,False)
        events.add_line(line(failed))
        self.assertTrue(events.finished);self.assertEqual(events.completed,[])
        self.assertIsNone(events.events[-1]['process_peak_rss_bytes'])
        with self.assertRaises(profile.Refused):events.add_line(line(failed))

    def test_complete_counter_and_policy_contradictions_are_refused(self):
        for key,value in [('max_seconds',900.),('max_bytes',134217728.),('max_pages',4096.),
                          ('max_entries',1024.),('elapsed_seconds',900.1),
                          ('fetched_wire_bytes',134217729),('pages',4097),('replayed_entries',1025),
                          ('fetched_wire_bytes',True),('limit_reason','recovery_time_limit')]:
            with self.subTest(key=key,value=value):
                bad=result();bad['budget'][key]=value
                with self.assertRaises(profile.Refused):profile.validate_event(bad)

    def test_schema_rejects_numeric_claims_raw_body_and_unavailable_complete_rss(self):
        bad=result();bad['claims']['bootstrap_only']=1
        with self.assertRaises(profile.Refused):profile.validate_event(bad)
        bad=result();bad['raw_body']='forbidden'
        with self.assertRaises(profile.Refused):profile.validate_event(bad)
        bad=result();bad['process_peak_rss_bytes']=None
        with self.assertRaises(profile.Refused):profile.validate_event(bad)
        bad=result();bad['budget']['elapsed_seconds']=float('nan')
        with self.assertRaises(profile.Refused):profile.validate_event(bad)

    def test_canonical_duplicate_size_and_phase_guards(self):
        valid={'format':profile.FORMAT,'kind':'phase_begin','phase':'setup_reference'}
        for raw in [line(valid).replace(b'"kind":',b'"kind":"phase_begin","kind":'),
                    b' '+line(valid),line(valid)[:-1],b' '*profile.MAX_EVENT_BYTES+b'\n']:
            with self.subTest(raw_length=len(raw)):
                with self.assertRaises((profile.Refused,ValueError)):profile.Events().add_line(raw)
        wrong=dict(valid,phase='bootstrap_replay')
        with self.assertRaises(profile.Refused):profile.Events().add_line(line(wrong))
        events=profile.Events();events.add_line(line(valid))
        with self.assertRaises(profile.Refused):events.add_line(line(valid))

    def test_heartbeat_captures_initial_and_final_no_await_stalls(self):
        now=[0.];pulse=profile.Heartbeat(clock=lambda:now[0]);pulse.begin()
        now[0]=.25;pulse.sample();now[0]=.70
        measured=pulse.end()
        self.assertEqual(measured['ticks'],2)
        self.assertAlmostEqual(measured['max_gap_seconds'],.45)
        self.assertAlmostEqual(measured['max_lag_seconds'],.44)
        now[0]=4.;pulse.sample();self.assertEqual(pulse.ticks,2)
        pulse.begin();now[0]=4.2
        self.assertAlmostEqual(pulse.end()['max_gap_seconds'],.2)

    def test_child_guard_blocks_process_and_private_configuration_paths(self):
        for event in ('subprocess.Popen','os.system','os.fork','os.posix_spawn'):
            with self.assertRaises(profile.Refused):profile.child_guard(event,())
        for path in ['/project/ssl/private.json','/project/.env','/project/.env.local',b'/project/ssl/body']:
            with self.assertRaises(profile.Refused):profile.child_guard('open',(path,))
        profile.child_guard('open',('/project/tests/public.py',))
        profile.child_guard('open',(12,))

    def test_import_is_stdlib_only_and_single_owned_spawn_is_inside_supervisor(self):
        tree=ast.parse((HERE/'profile.py').read_text())
        top=[node for node in tree.body if isinstance(node,(ast.Import,ast.ImportFrom))]
        self.assertFalse(any(isinstance(node,ast.ImportFrom) and
                             (node.module or '').startswith(('tests','vonneumann')) for node in top))
        spawns=[node for node in ast.walk(tree) if isinstance(node,ast.Call)
                and isinstance(node.func,ast.Attribute) and node.func.attr=='Popen']
        self.assertEqual(len(spawns),1)
        self.assertTrue(any(keyword.arg=='start_new_session' and
                            isinstance(keyword.value,ast.Constant) and keyword.value.value is True
                            for keyword in spawns[0].keywords))
        self.assertIn('stdin=subprocess.DEVNULL',ast.unparse(spawns[0]))
        child=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='child')
        self.assertTrue(any(isinstance(node,ast.With) and any(
            isinstance(item.context_expr,ast.Call) and isinstance(item.context_expr.func,ast.Name)
            and item.context_expr.func.id=='deny_network' for item in node.items) for node in child.body))

    def test_spawn_failure_is_settled_before_negative_receipt(self):
        writes=[];order=[]
        def save(path,value):writes.append((path.name,deepcopy(value)));order.append(path.name)
        def finish(process,deadline):
            self.assertIsNone(process);order.append('reaped')
            return {'started':False,'reaped':True,'exit_code':None,'kill_sent':False}
        legacy=SimpleNamespace(save_new=save,finish_child=finish,minimal_environment=lambda:{'PATH':'/usr/bin:/bin'})
        with tempfile.TemporaryDirectory(prefix='dashboard-cooperative-bootstrap-profile-20261219-',dir='/private/tmp') as base:
            attempt=Path(base).parent/(Path(base).name+'-exclusive')
            try:
                with patch.object(profile,'load_public',return_value=legacy),patch.object(profile,'sources',return_value={'runtime':'fixed'}),\
                     patch.object(profile.subprocess,'Popen',side_effect=OSError('never disclosed')) as spawn,\
                     patch.object(profile.sys,'stdout',SimpleNamespace(buffer=io.BytesIO())),\
                     patch.object(profile,'_interrupted',False):
                    self.assertEqual(profile.run_once(attempt),1)
                    self.assertEqual(spawn.call_count,1)
                    self.assertNotIn('HOME',spawn.call_args.kwargs['env'])
                self.assertEqual(order,['attempt.json','reaped','result.json'])
                self.assertFalse(writes[-1][1]['completed'])
                self.assertEqual(writes[-1][1]['failure'],'supervisor_refused')
                self.assertTrue(writes[-1][1]['cleanup']['group_absent'])
            finally:
                if attempt.exists():attempt.rmdir()

    def test_existing_attempt_is_refused_before_spawn(self):
        with tempfile.TemporaryDirectory(prefix='dashboard-cooperative-bootstrap-profile-20261219-',dir='/private/tmp') as base:
            with patch.object(profile.subprocess,'Popen') as spawn:
                with self.assertRaises(FileExistsError):profile.run_once(Path(base))
                spawn.assert_not_called()

    def test_source_pin_set_includes_transitive_fixture_imports_and_versioned_tools(self):
        pinned=profile.sources()
        support=pinned['public_support_sha256']
        self.assertTrue({'tests/test_provider_recorded_transport_v3.py','tests/test_provider_contract.py',
            'tests/test_exact_rehearsal.py','profile.py','test_profile.py','README.md','legacy_supervisor.py'}<=support.keys())
        self.assertTrue(all(len(value)==64 for value in support.values()))
        self.assertEqual(pinned['runtime']['format'],'dashboard-runtime-public-source-v1')
        self.assertGreater(pinned['runtime']['files'],100)


if __name__=='__main__':unittest.main()
