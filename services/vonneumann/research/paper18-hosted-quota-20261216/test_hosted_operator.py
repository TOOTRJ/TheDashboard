"""Synthetic lifecycle/metadata tests; no fork, staging, cgroup or network I/O."""
from __future__ import annotations

import ast
from collections.abc import MutableMapping
from contextlib import ExitStack
import hashlib
import importlib.util
from pathlib import Path
import signal
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('public_hosted_operator',HERE/'hosted_operator.py')
op=importlib.util.module_from_spec(spec);spec.loader.exec_module(op)


class NamesOnlyEnvironment(MutableMapping):
    def __init__(self,values):self.values=dict(values);self.read=[]
    def __iter__(self):return iter(self.values)
    def __len__(self):return len(self.values)
    def __getitem__(self,key):
        if key not in op.TARGET:raise AssertionError('credential_value_read')
        self.read.append(key);return self.values[key]
    def __setitem__(self,key,value):self.values[key]=value
    def __delitem__(self,key):del self.values[key]
    def __contains__(self,key):raise AssertionError('membership_can_fetch_value')


class HostedOperator(unittest.TestCase):
    def test_public_pins_and_child_environment_match_driver_exactly(self):
        for name,digest in op.PINS.items():
            self.assertEqual(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),digest)
        tree=ast.parse((HERE/'trial_hosted.py').read_bytes())
        assignment=next(node for node in ast.walk(tree) if isinstance(node,ast.Assign)
            and any(isinstance(target,ast.Name) and target.id=='expected_env' for target in node.targets))
        namespace={'STAGING':op.STAGING,'INPUT_SEAL':op.INPUT_SEAL}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[assignment],type_ignores=[])),
            'public-child-environment','exec'),namespace)
        self.assertEqual(op.child_environment(),namespace['expected_env'])
        self.assertNotIn('JUPITER_API_KEY',op.child_environment())
        self.assertEqual((op.CHILD_SECONDS,op.WHOLE_SECONDS),(900,1050))

    def fake_identity(self,environment,pid=2222):
        state={'uid':0,'gid':0,'groups':[44]};calls=[]
        def groups(value):calls.append(('groups',value));state['groups']=value
        def gid(value):calls.append(('gid',value));state['gid']=value
        def uid(value):calls.append(('uid',value));state['uid']=value
        return SimpleNamespace(environ=environment,getpid=lambda:pid,getuid=lambda:state['uid'],
            geteuid=lambda:state['uid'],getgid=lambda:state['gid'],getegid=lambda:state['gid'],
            getgroups=lambda:state['groups'],setgroups=groups,setgid=gid,setuid=uid),calls

    def test_target_then_keys_only_purge_then_drop_only_own_identity(self):
        environment=NamesOnlyEnvironment({**op.TARGET,'JUPITER_API_KEY':'never-read','PGPASSWORD':'never-read'})
        fake,calls=self.fake_identity(environment)
        with patch.object(op,'os',fake),patch.object(op.sys,'version_info',(3,12,14)),\
             patch.object(op.sys,'flags',SimpleNamespace(isolated=1)),\
             patch.object(op.sys,'dont_write_bytecode',True):op.enter_owned_identity()
        self.assertEqual(environment.read,list(op.TARGET))
        self.assertEqual(list(environment),[])
        self.assertEqual(calls,[('groups',[]),('gid',10001),('uid',10001)])

    def test_wrong_target_or_pid_one_cannot_drop_identity(self):
        for pid,change in ((1,{}),(2222,{'RAILWAY_PROJECT_ID':'other-project'})):
            environment=NamesOnlyEnvironment({**op.TARGET,**change,'JUPITER_API_KEY':'never-read'})
            fake,calls=self.fake_identity(environment,pid)
            with patch.object(op,'os',fake),patch.object(op.sys,'version_info',(3,12,14)),\
                 patch.object(op.sys,'flags',SimpleNamespace(isolated=1)),\
                 patch.object(op.sys,'dont_write_bytecode',True),self.assertRaises(op.Refused):op.enter_owned_identity()
            self.assertEqual(calls,[]);self.assertIn('JUPITER_API_KEY',list(environment))

    def test_wrong_parent_interpreter_refuses_before_environment_or_identity_change(self):
        environment=NamesOnlyEnvironment(op.TARGET);fake,calls=self.fake_identity(environment)
        with patch.object(op,'os',fake),patch.object(op.sys,'version_info',(3,9,6)),\
             patch.object(op.sys,'flags',SimpleNamespace(isolated=1)),\
             patch.object(op.sys,'dont_write_bytecode',True),self.assertRaises(op.Refused):op.enter_owned_identity()
        self.assertEqual(environment.read,[]);self.assertEqual(calls,[])

    def test_stream_cap_equality_and_one_more_retains_only_bounded_prefix(self):
        value=bytearray(b'x'*(op.CAP-1));op.capture(value,b'y')
        self.assertEqual(len(value),op.CAP)
        with self.assertRaises(op.Refused):op.capture(value,b'z')
        self.assertEqual(len(value),op.CAP)

    def test_event_counts_duplicates_lifecycle_and_partial_line(self):
        progress=op.canonical({'event':'progress','stage':'service_recovery','elapsed_seconds':1})+b'\n'
        result=op.canonical({'event':'result','stage':'complete','elapsed_seconds':2,'ok':True})+b'\n'
        self.assertEqual(len(op.parse_events(progress*512,settled=True)),512)
        for raw in (progress*513,result+progress,b'{"event":"result","event":"progress"}\n',
                    b'{"event":"result","stage":"complete","elapsed_seconds":NaN}\n'):
            with self.subTest(bytes=len(raw)),self.assertRaises((op.Refused,ValueError)):
                op.parse_events(raw,settled=True)
        self.assertEqual(op.parse_events(progress+b'{',settled=False),[op.parse_events(progress,settled=True)[0]])
        with self.assertRaises(op.Refused):op.parse_events(progress+b'{',settled=True)

    def test_all_real_driver_literal_event_stages_are_accepted(self):
        tree=ast.parse((HERE/'trial_hosted.py').read_bytes())
        stages={node.args[1].value for node in ast.walk(tree)
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='event'
                and len(node.args)>1 and isinstance(node.args[1],ast.Constant)}
        self.assertTrue({'health_request_begin','health_request_complete'}<=stages)
        self.assertTrue(stages<=op.STAGES)
        for stage in stages:
            raw=op.canonical({'event':'progress','stage':stage,'elapsed_seconds':1})+b'\n'
            self.assertEqual(op.parse_events(raw,settled=True)[0]['stage'],stage)

    def test_deadline_equalities_refuse_independently(self):
        self.assertIsNone(op.deadline_reason(899.99,900,1050))
        self.assertEqual(op.deadline_reason(900,900,1050),'child_deadline')
        self.assertEqual(op.deadline_reason(1050,1200,1050),'whole_deadline')

    def test_interrupt_handler_defers_until_owned_spawn_identity_exists(self):
        with patch.object(op,'_interrupted',False):
            op.mark_interrupted(signal.SIGTERM,None)
            self.assertTrue(op._interrupted)

    def test_settle_kills_only_tracked_new_session_then_reaps(self):
        calls=[];child=SimpleNamespace(pid=2222,poll=lambda:None,
            wait=lambda timeout:(calls.append(('wait',timeout)) or -9))
        def kill(pid,signum):
            calls.append(('signal',pid,signum))
            if signum==0:raise ProcessLookupError()
        fake=SimpleNamespace(getpid=lambda:3333,getpgid=lambda pid:pid,killpg=kill)
        with patch.object(op,'os',fake):result=op.settle_child(child)
        self.assertEqual(calls,[('signal',2222,signal.SIGKILL),('wait',5),('signal',2222,0)])
        self.assertTrue(result['reaped'] and result['forced_kill'] and result['group_absent'])

    def test_other_process_group_or_pid_one_is_never_signalled(self):
        for pid,group in ((1,1),(2222,1)):
            fake=SimpleNamespace(getpid=lambda:3333,getpgid=lambda unused:group,killpg=Mock())
            child=SimpleNamespace(pid=pid,poll=lambda:None,wait=Mock())
            with patch.object(op,'os',fake),self.assertRaises(op.Refused):op.settle_child(child)
            fake.killpg.assert_not_called();child.wait.assert_not_called()

    def test_already_exited_child_is_reaped_without_kill(self):
        calls=[];child=SimpleNamespace(pid=2222,poll=lambda:0,wait=lambda timeout:0)
        def signal_zero(pid,signum):
            calls.append((pid,signum));raise ProcessLookupError()
        with patch.object(op,'os',SimpleNamespace(getpid=lambda:3333,killpg=signal_zero)):
            result=op.settle_child(child)
        self.assertEqual(calls,[(2222,0)]);self.assertFalse(result['forced_kill'])

    def test_cleanup_happens_before_final_receipt_even_when_writer_fails(self):
        calls=[]
        def settle(child):calls.append('reaped');return {'reaped':True}
        def fail(path,value):calls.append(path.name);raise OSError('synthetic_write_failure')
        with self.assertRaises(OSError):op.finish(object(),{'other.json':{}},writer=fail,settler=settle)
        self.assertEqual(calls,['reaped','hosted-cleanup-original.json'])

    def test_timeout_lifecycle_has_one_spawn_cleanup_first_and_no_retry(self):
        order=[];child=SimpleNamespace(stdout=Mock(),stderr=Mock())
        before={'memory_peak':1024,'oom_kill':0}
        identities={name:(name,) for name in op.INPUT_MAX}
        original_finish=op.finish
        def save(path,value):order.append(('save',path.name))
        def settle(unused):order.append(('reap',));return {'reaped':True,'returncode':-9,'forced_kill':True}
        def finish(child,records):return original_finish(child,records,writer=save,settler=settle)
        with ExitStack() as stack:
            for name,value in {'enter_owned_identity':Mock(),'preflight':Mock(return_value=identities),
                    'sample_cgroup':Mock(return_value=before),'save':save,'finish':finish,
                    'monitor':Mock(side_effect=op.Refused('child_deadline')),
                    'file_metadata':lambda path,maximum:identities[path.name]}.items():
                stack.enter_context(patch.object(op,name,value))
            stack.enter_context(patch.object(op.time,'monotonic',return_value=0))
            spawn=stack.enter_context(patch.object(op.subprocess,'Popen',return_value=child))
            stack.enter_context(patch('builtins.print'))
            self.assertEqual(op.run_once(),1)
        spawn.assert_called_once()
        self.assertTrue(spawn.call_args.kwargs['start_new_session'])
        self.assertTrue(spawn.call_args.kwargs['close_fds'])
        self.assertEqual(spawn.call_args.kwargs['env'],op.child_environment())
        self.assertLess(order.index(('reap',)),order.index(('save','hosted-cleanup-original.json')))
        self.assertEqual(order[0],('save','hosted-attempt-original.json'))
        child.stdout.close.assert_called_once();child.stderr.close.assert_called_once()

    def test_existing_attempt_latch_refuses_without_spawning(self):
        with ExitStack() as stack:
            for name,value in {'enter_owned_identity':Mock(),'preflight':Mock(return_value={}),
                    'sample_cgroup':Mock(return_value={}),
                    'save':Mock(side_effect=FileExistsError('synthetic_existing_latch'))}.items():
                stack.enter_context(patch.object(op,name,value))
            stack.enter_context(patch.object(op.time,'monotonic',return_value=0))
            spawn=stack.enter_context(patch.object(op.subprocess,'Popen'))
            with self.assertRaises(FileExistsError):op.run_once()
            spawn.assert_not_called()


if __name__=='__main__':unittest.main()
