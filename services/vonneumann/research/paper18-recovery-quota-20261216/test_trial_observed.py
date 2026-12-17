"""Public metadata-only bookkeeping/source tests; never invoke trial.main()."""
from __future__ import annotations

import ast
import asyncio
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial_observed as observed


class ObservedHelpers(unittest.IsolatedAsyncioTestCase):
    async def test_exact_page_delegation_no_added_yield(self):
        class Archive:
            async def artifact_inventory(self,**kwargs):
                self.kwargs=kwargs
                return [{'wire':b'abc'},{'wire':b'de'}]
        archive=Archive();proxy=observed.ArtifactReadObservation(archive);callbacks=[]
        asyncio.get_running_loop().call_soon(callbacks.append,'ran')
        rows=await proxy.artifact_inventory(7,100)
        self.assertEqual(callbacks,[])
        self.assertEqual(archive.kwargs,{'after_sequence':7,'limit':100})
        self.assertEqual((proxy.attempts,proxy.completed,proxy.rows,proxy.wire_bytes),(1,1,2,5))
        self.assertEqual(rows,[{'wire':b'abc'},{'wire':b'de'}])
        await asyncio.sleep(0);self.assertEqual(callbacks,['ran'])

    async def test_empty_page_and_exception_accounting(self):
        class Archive:
            async def artifact_inventory(self,**kwargs):
                if self.fail:raise ValueError('public synthetic failure')
                return []
        archive=Archive();archive.fail=False;proxy=observed.ArtifactReadObservation(archive)
        self.assertEqual(await proxy.artifact_inventory(),[])
        archive.fail=True
        with self.assertRaises(ValueError):await proxy.artifact_inventory()
        self.assertEqual((proxy.attempts,proxy.completed,proxy.failed,proxy.rows),(2,1,1,0))
        self.assertEqual(proxy.records[-1]['exception_type'],'ValueError')
        self.assertIsNone(proxy.active)

    async def test_other_artifact_calls_delegate_without_swallowing_denials(self):
        class Archive:
            def __init__(self):self.calls=[]
            async def get_artifact(self,*args):self.calls.append(('get',args));return b'public'
            async def put_artifact(self,*args):
                self.calls.append(('put',args));raise observed.Refused('mutation_forbidden')
        archive=Archive();proxy=observed.ArtifactReadObservation(archive)
        self.assertEqual(await proxy.get_artifact('mark','public-digest'),b'public')
        with self.assertRaises(observed.Refused):await proxy.put_artifact('mark','public-digest',b'public')
        self.assertEqual(archive.calls,[('get',('mark','public-digest')),('put',('mark','public-digest',b'public'))])
        self.assertEqual(proxy.attempts,0)

    async def test_page_ring_is_bounded_independent_of_total_reads(self):
        class Archive:
            async def artifact_inventory(self,**kwargs):return []
        proxy=observed.ArtifactReadObservation(Archive())
        for cursor in range(25):await proxy.artifact_inventory(cursor,100)
        self.assertEqual(len(proxy.records),8)
        self.assertEqual([row['ordinal'] for row in proxy.records],list(range(18,26)))
        self.assertEqual(len(proxy.snapshot(records=True)['last_eight_pages']),8)
        self.assertNotIn('last_eight_pages',proxy.snapshot())


class ObservedLedger(unittest.TestCase):
    def test_before_await_counter_and_response_not_yet_success(self):
        health=observed.HealthObservation();record=health.begin(0,'periodic_health',5,{'public':True})
        self.assertEqual((health.attempts,health.validated_successes,health.active['ordinal']),(1,0,1))
        self.assertEqual(record['outcome'],'awaiting')
        health.returned(SimpleNamespace(status_code=500,content=b'public'),1)
        self.assertEqual((health.responses,health.validated_successes),(1,0))
        self.assertEqual(record['outcome'],'response_unvalidated')

    def test_last_eight_preserves_failed_ordinal_and_last_success(self):
        health=observed.HealthObservation()
        for index in range(25):
            health.begin(0,'periodic_health',index*5,{})
            health.returned(SimpleNamespace(status_code=200,content=b'public'),.1)
            health.success(0,{})
        health.begin(0,'periodic_health',125,{})
        health.failure(ValueError('never print this message'),0,{})
        result=health.snapshot()
        self.assertEqual((result['attempts'],result['responses'],result['validated_successes']),(26,25,25))
        self.assertEqual(result['last_success']['ordinal'],25)
        self.assertEqual([row['ordinal'] for row in result['last_eight_health_attempts']],list(range(19,27)))
        self.assertEqual(result['last_eight_health_attempts'][-1]['outcome'],'error')
        self.assertEqual(result['last_eight_health_attempts'][-1]['exception_type'],'ValueError')
        self.assertNotIn('never print',json.dumps(result))
        self.assertIsNone(result['active_ordinal'])

    def test_safe_chain_omits_messages_args_and_locals(self):
        try:
            try:raise OSError(13,'DO_NOT_PRINT_SENTINEL')
            except OSError as cause:raise ValueError('DO_NOT_PRINT_SENTINEL') from cause
        except ValueError as error:chain=observed.safe_exception_chain(error)
        self.assertEqual([row['type'] for row in chain],['ValueError','PermissionError'])
        self.assertEqual(chain[1]['errno'],13)
        self.assertNotIn('DO_NOT_PRINT_SENTINEL',json.dumps(chain))
        self.assertTrue(all(set(row)<={'type','errno','sites'} for row in chain))

    def test_final_payload_and_reserved_final_survive_progress_cap(self):
        health=observed.HealthObservation()
        service=SimpleNamespace(_phase='recovering',_initialized=False,runtime=SimpleNamespace(sequence=1024))
        store=SimpleNamespace(_wires={index:None for index in range(2178)})
        feed=SimpleNamespace(_marks=[None]*2207)
        proxy=observed.ArtifactReadObservation(None)
        for index in range(8):
            proxy.records.append({'ordinal':index,'after_sequence':4096,'limit':100,'outcome':'returned',
                'rows':25,'wire_bytes':8388608,'wall_seconds':.1,'cpu_seconds':.05})
        lag={'samples':3600,'max_lag_seconds':1.25,'sum_lag_seconds':500.0,
             'interval_seconds':.25,'over_one_second':10,'over_five_seconds':0}
        for index in range(25):
            context=observed.recovery_context(service,store,feed,proxy,lag)
            health.begin(0,'periodic_health',index*5,context)
            health.returned(SimpleNamespace(status_code=200,content=b'public'),.1)
            health.success(0,context)
        payload=observed.observations(health,proxy,lag,service,store,feed)
        self.assertLessEqual(len(observed.canonical(payload)),32768)
        original=(observed.sys,observed._emitted_events,observed._emitted_bytes,observed._result_emitted)
        buffer=io.BytesIO()
        try:
            observed.sys=SimpleNamespace(stdout=SimpleNamespace(buffer=buffer))
            observed._emitted_events=511;observed._emitted_bytes=observed.OUTPUT_BYTES-65536
            observed._result_emitted=False
            observed.event('progress','capped',0,observation=payload)
            self.assertEqual(buffer.getvalue(),b'')
            observed.event('result','synthetic',0,ok=False,observation=payload)
            result=buffer.getvalue()
            self.assertLessEqual(len(result),65536)
            self.assertEqual(json.loads(result)['event'],'result')
            self.assertEqual(observed._emitted_events,512)
        finally:
            observed.sys,observed._emitted_events,observed._emitted_bytes,observed._result_emitted=original


class SourceContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=ast.parse((HERE/'trial.py').read_bytes())
        cls.after=ast.parse((HERE/'trial_observed.py').read_bytes())

    @staticmethod
    def dump(node):return ast.dump(node,include_attributes=False)

    @staticmethod
    def calls(tree,name):
        return [node for node in ast.walk(tree) if isinstance(node,ast.Call)
            and isinstance(node.func,(ast.Name,ast.Attribute))
            and (node.func.id if isinstance(node.func,ast.Name) else node.func.attr)==name]

    def test_exact_client_gate_and_pre_request_clock_update(self):
        self.assertEqual(self.dump(self.calls(self.before,'AsyncClient')[0]),
                         self.dump(self.calls(self.after,'AsyncClient')[0]))
        self.assertEqual(len(self.calls(self.after,'AsyncClient')),1)
        def gate(tree):
            return next(node.test for node in ast.walk(tree) if isinstance(node,ast.If)
                and isinstance(node.test,ast.BoolOp) and isinstance(node.test.values[0],ast.Attribute)
                and self.dump(node.test.values[0])=="Attribute(value=Name(id='server', ctx=Load()), attr='started', ctx=Load())")
        self.assertEqual(self.dump(gate(self.before)),self.dump(gate(self.after)))
        for tree in (self.before,self.after):
            updates=[node for node in ast.walk(tree) if isinstance(node,ast.Assign)
                and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='last_health']
            self.assertEqual(len(updates),1)
            self.assertEqual(self.dump(updates[0].value),"Name(id='elapsed', ctx=Load())")

    def test_canonical_feed_service_http_and_budgets_unchanged(self):
        for name in ('ProspectiveSourceFeed','ProspectivePaperService','RecoveryPolicy','Config','timeout'):
            self.assertEqual([self.dump(node) for node in self.calls(self.before,name)],
                             [self.dump(node) for node in self.calls(self.after,name)],name)
        self.assertEqual(observed.OUTPUT_EVENTS,512)
        self.assertEqual(observed.OUTPUT_BYTES,262144)
        self.assertEqual(observed.CODE_NAMES,{'adapter.py','trial_observed.py','runtime-manifest.json'})

    def test_terminal_original_acceptance_assertions_retained(self):
        def checks(tree):
            rows=[]
            for node in self.calls(tree,'need'):
                if node.args and isinstance(node.args[-1],ast.Constant) and node.args[-1].value in {
                    'final_status','retained_economics','state_original_equality','final_originals',
                    'terminal_assessments','recovery_policy','forbidden_operation','memory_result'}:
                    rows.append(self.dump(node))
            return sorted(rows)
        self.assertEqual(checks(self.before),checks(self.after))
        self.assertEqual(len(checks(self.after)),8)


if __name__=='__main__':unittest.main()
