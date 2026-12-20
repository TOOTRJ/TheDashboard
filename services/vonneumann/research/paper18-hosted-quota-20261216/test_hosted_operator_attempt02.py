"""Pure mocked attempt02 lifecycle tests: no staging, network, fork or signals."""
from __future__ import annotations

import ast
from contextlib import ExitStack
import hashlib
import importlib.util
from pathlib import Path
import signal
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

HERE=Path(__file__).resolve().parent

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

op=load('prepared_hosted_attempt02',HERE/'hosted_operator_attempt02.py')
frozen=load('frozen_hosted_attempt01',HERE/'hosted_operator.py')


def prior_documents():
    return {
        'hosted-cleanup-original.json':{'child_created':True,'child_pid':111,'reaped':True,
            'group_absent':True,'forced_kill':True,'returncode':-9},
        'hosted-process-original.json':{'reason':'operator_interrupted','stdout_bytes':20,'stderr_bytes':0},
        'hosted-attempt-original.json':{'format':'paper18-hosted-one-attempt-v1','target':op.TARGET,
            'code_sha256':op.PINS,'runtime_source_sha256':op.SOURCE,
            'input_manifest_sha256':op.INPUT_SEAL,'child_seconds':900,'whole_seconds':1050,'automatic_retry':False}}


def snapshot():
    return {name:{'identity':(name,),'bytes':20 if name=='hosted-stdout-private.bin' else 0,
        'sha256':'a'*64} for name in op.RECEIPT_MAX}


class Attempt02(unittest.TestCase):
    def test_frozen_file_and_semantic_environment_source_and_limits_unchanged(self):
        self.assertEqual(hashlib.sha256((HERE/'hosted_operator.py').read_bytes()).hexdigest(),op.FROZEN_OPERATOR_SHA256)
        for name in ('STAGING','CODE','INPUT','TARGET','PINS','INPUT_MAX','INPUT_SEAL','SOURCE','LOCK',
                     'PYTHON_SHA','STAGES','CAP','MAX_EVENTS','CHILD_SECONDS','WHOLE_SECONDS'):
            self.assertEqual(getattr(op,name),getattr(frozen,name),name)
        self.assertEqual(op.child_environment(),frozen.child_environment())
        self.assertEqual(len(op.child_environment()),9)
        old=ast.parse((HERE/'hosted_operator.py').read_text())
        new=ast.parse((HERE/'hosted_operator_attempt02.py').read_text())
        oldfunc={node.name:ast.dump(node,include_attributes=False) for node in old.body if isinstance(node,ast.FunctionDef)}
        newfunc={node.name:ast.dump(node,include_attributes=False) for node in new.body if isinstance(node,ast.FunctionDef)}
        for name,body in oldfunc.items():
            if name not in ('finish','run_once'):
                self.assertEqual(newfunc[name],body,name)
        source=(HERE/'hosted_operator_attempt02.py').read_text()
        self.assertIn("for signum in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(signum,mark_interrupted)",source)
        self.assertNotIn('SIG_IGN',source)
        self.assertIn('--run-reviewed-attempt-02',source)
        self.assertNotIn("add_argument('--run-reviewed'",source)

    def verify_prior(self,documents=None,snapshots=None,group_present=False):
        documents=documents or prior_documents();state=snapshot()
        def read(path,maximum):return state[path.name],op.canonical(documents[path.name])
        def group(pid,signum):
            self.assertEqual((pid,signum),(111,0))
            if not group_present:raise ProcessLookupError()
        with patch.object(op,'receipt_snapshot',side_effect=snapshots or [state,state]),\
             patch.object(op,'receipt_file',side_effect=read),patch.object(op.os,'killpg',side_effect=group),\
             patch.object(op,'PRIOR_INVENTORY_SHA256',op.receipt_inventory_sha256(state)):
            return op.prior_cleanup_verified()

    def test_prior_interrupted_cleanup_and_all_seven_retained_before_new_prefix(self):
        self.assertEqual(set(self.verify_prior()),set(op.RECEIPT_MAX))

    def test_unsettled_wrong_pid_forged_bool_and_noninterrupted_prior_refuse(self):
        changes=[('hosted-cleanup-original.json','reaped',False),
            ('hosted-cleanup-original.json','group_absent',False),
            ('hosted-cleanup-original.json','child_pid',112),
            ('hosted-cleanup-original.json','child_pid',True),
            ('hosted-cleanup-original.json','returncode',False),
            ('hosted-process-original.json','reason','child_deadline'),
            ('hosted-attempt-original.json','automatic_retry',True),
            ('hosted-attempt-original.json','child_seconds',901)]
        for name,key,value in changes:
            docs=prior_documents();docs[name][key]=value
            with self.subTest(name=name,key=key),self.assertRaises(op.Refused):self.verify_prior(docs)

    def test_present_historic_group_and_changed_originals_refuse_without_signalling_it(self):
        with self.assertRaisesRegex(op.Refused,'prior_group_present'):self.verify_prior(group_present=True)
        before=snapshot();after=snapshot();after['hosted-events-original.json']['sha256']='b'*64
        with self.assertRaisesRegex(op.Refused,'prior_originals_changed'):
            self.verify_prior(snapshots=[before,after])

    def test_attempt_directory_is_exclusive_and_never_reuses_or_chmods_prior(self):
        attempt=Mock();attempt.mkdir.side_effect=FileExistsError()
        with patch.object(op,'ATTEMPT',attempt),patch.object(op,'directory') as check,self.assertRaises(FileExistsError):
            op.create_attempt_directory()
        attempt.mkdir.assert_called_once_with(mode=0o700,parents=False,exist_ok=False)
        check.assert_not_called()

    def final(self,*,input_changed=False,prior_changed=False,write_error=False,reason=None,interrupted=False,now=500,interrupt_during_integrity=False):
        order=[];written={};prior=snapshot();identities={name:(name,) for name in op.INPUT_MAX}
        cleanup={'child_created':True,'child_pid':222,'reaped':True,'group_absent':True,
            'forced_kill':False,'returncode':0}
        events=[{'event':'result','stage':'complete','elapsed_seconds':500,'ok':True,
            'validated_counts':{'verified_entries':423,'accounts':8,'held_positions':2}}]
        before={'memory_peak':100,'oom_kill':0}
        records={'hosted-stdout-private.bin':b'bounded','hosted-stderr-private.bin':b'',
            'hosted-events-original.json':events,'hosted-samples-original.json':[before],
            'hosted-process-original.json':{'reason':reason}}
        def writer(path,value):
            order.append(path.name)
            if write_error and path.name=='hosted-stdout-private.bin':raise OSError('synthetic_disk_full')
            written[path.name]=value
        def settler(child):order.append('reaped');return cleanup
        def input_metadata(path,maximum):
            order.append('input_checked');return ('changed',) if input_changed else identities[path.name]
        def receipts(root):
            order.append('prior_checked' if root==op.STAGING else 'all_seven_checked')
            if interrupt_during_integrity:op._interrupted=True
            result=snapshot()
            if root==op.STAGING and prior_changed:result['hosted-attempt-original.json']['sha256']='b'*64
            return result
        original_finish=op.finish
        def finish(child,values):return original_finish(child,values,writer=writer,settler=settler)
        with patch.object(op,'finish',side_effect=finish),patch.object(op,'save',side_effect=writer),\
             patch.object(op,'receipt_snapshot',side_effect=receipts),\
             patch.object(op,'file_metadata',side_effect=input_metadata),\
             patch.object(op,'_interrupted',interrupted),patch.object(op.time,'monotonic',return_value=now),patch('builtins.print'):
            result=op.final_parent_verdict(object(),records,identities=identities,prior=prior,
                samples=[before],before=before,events=events,reason=reason,whole_started=0,whole_deadline=1050)
        return result,order,written

    def test_final_file_is_last_after_owned_reap_all_seven_and_integrity_checks(self):
        result,order,written=self.final()
        self.assertEqual(result,0);self.assertEqual(order[0],'reaped')
        self.assertEqual(order[-1],'hosted-parent-verdict-original.json')
        self.assertLess(order.index('hosted-process-original.json'),order.index('all_seven_checked'))
        self.assertLess(order.index('input_checked'),order.index('hosted-parent-verdict-original.json'))
        self.assertLess(order.index('prior_checked'),order.index('hosted-parent-verdict-original.json'))
        verdict=written['hosted-parent-verdict-original.json']
        self.assertTrue(verdict['ok'] and verdict['all_seven_originals_verified']
            and verdict['input_metadata_unchanged'] and verdict['prior_originals_unchanged'])
        self.assertFalse(verdict['automatic_retry']);self.assertEqual(verdict['production_changes'],0)
        self.assertEqual(set(verdict['receipt_sha256']),set(op.RECEIPT_MAX))

    def test_input_or_prior_change_cannot_publish_final_verdict(self):
        for kwargs in ({'input_changed':True},{'prior_changed':True}):
            with self.subTest(kwargs=kwargs),self.assertRaises(op.Refused):self.final(**kwargs)

    def test_receipt_write_failure_still_has_owned_cleanup_first(self):
        with self.assertRaises(OSError):self.final(write_error=True)
        order=[]
        def fail(path,value):order.append(path.name);raise OSError('synthetic_disk_full')
        with self.assertRaises(OSError):op.finish(object(),{},writer=fail,
            settler=lambda child:(order.append('reaped') or {'reaped':True}))
        self.assertEqual(order,['reaped','hosted-cleanup-original.json'])

    def test_interruption_or_deadline_retains_negative_final_no_automatic_retry(self):
        for kwargs in ({'reason':'child_deadline'},{'interrupted':True},{'interrupt_during_integrity':True}):
            result,_order,written=self.final(**kwargs)
            self.assertEqual(result,1);self.assertFalse(written['hosted-parent-verdict-original.json']['ok'])
            self.assertFalse(written['hosted-parent-verdict-original.json']['automatic_retry'])

    def test_unverified_first_cleanup_or_existing_prefix_cannot_spawn(self):
        for failed in ('prior_cleanup_verified','create_attempt_directory'):
            order=[]
            with ExitStack() as stack:
                for name,value in {'enter_owned_identity':Mock(),'preflight':Mock(return_value={}),
                    'sample_cgroup':Mock(return_value={}),
                    'prior_cleanup_verified':Mock(return_value={}),
                    'create_attempt_directory':Mock()}.items():
                    stack.enter_context(patch.object(op,name,value))
                stack.enter_context(patch.object(op,failed,side_effect=op.Refused('synthetic_refusal')))
                stack.enter_context(patch.object(op.time,'monotonic',return_value=0))
                spawn=stack.enter_context(patch.object(op.subprocess,'Popen'))
                with self.assertRaises(op.Refused):op.run_once()
                spawn.assert_not_called()

    def test_preflight_clock_budget_refuses_before_new_prefix_or_spawn(self):
        with ExitStack() as stack:
            for name in ('enter_owned_identity','preflight','sample_cgroup','prior_cleanup_verified'):
                stack.enter_context(patch.object(op,name,return_value={}))
            stack.enter_context(patch.object(op.time,'monotonic',side_effect=[0,151]))
            prefix=stack.enter_context(patch.object(op,'create_attempt_directory'))
            spawn=stack.enter_context(patch.object(op.subprocess,'Popen'))
            with self.assertRaisesRegex(op.Refused,'preparation_budget_exhausted'):op.run_once()
            prefix.assert_not_called();spawn.assert_not_called()


    def test_inventory_pin_uses_only_exact_metadata_and_refuses_wrong_pin(self):
        state=snapshot()
        expected=hashlib.sha256(op.canonical({name:{'bytes':row['bytes'],'sha256':row['sha256']}
            for name,row in state.items()})).hexdigest()
        self.assertEqual(op.receipt_inventory_sha256(state),expected)
        with patch.object(op,'receipt_snapshot',return_value=state),\
             patch.object(op,'PRIOR_INVENTORY_SHA256','f'*64),\
             patch.object(op,'receipt_file') as read,patch.object(op.os,'killpg') as group:
            with self.assertRaisesRegex(op.Refused,'prior_inventory_pin'):op.prior_cleanup_verified()
            read.assert_not_called();group.assert_not_called()

    def test_final_whole_deadline_equality_retains_negative_durable_verdict(self):
        result,_order,written=self.final(now=1050)
        verdict=written['hosted-parent-verdict-original.json']
        self.assertEqual(result,1);self.assertFalse(verdict['ok'])
        self.assertEqual(verdict['fixed_reason'],'whole_deadline')
        self.assertEqual(verdict['whole_seconds'],1050)


if __name__=='__main__':unittest.main()
