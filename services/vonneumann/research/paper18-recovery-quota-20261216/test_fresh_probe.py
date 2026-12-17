"""Offline policy/source/bookkeeping checks; no HTTP, input or Docker run."""
from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
from pathlib import Path
import socket
import sys
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import trial_fresh_probe as fresh


def setUpModule():
    # Local loop wakeup sockets may be constructed, but no connection/bind or
    # HTTP request is permitted by this public-metadata validation suite.
    for target,attribute in ((socket,'create_connection'),(socket.socket,'connect'),
                             (socket.socket,'connect_ex'),(socket.socket,'bind')):
        guard=patch.object(target,attribute,side_effect=AssertionError('network_forbidden'))
        guard.start();unittest.addModuleCleanup(guard.stop)


class FreshContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent=ast.parse((HERE/'trial_observed.py').read_bytes())
        cls.full=ast.parse((HERE/'trial_fresh_probe.py').read_bytes())
        cls.narrow_parent=ast.parse((HERE/'recipe_periodic_http_diagnostic.py').read_bytes())
        cls.narrow=ast.parse((HERE/'recipe_fresh_http_diagnostic.py').read_bytes())

    @staticmethod
    def dump(node):return ast.dump(node,include_attributes=False)

    @staticmethod
    def functions(tree):return {node.name:node for node in tree.body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}

    def test_full_function_delta_is_limits_and_public_metadata_only(self):
        before=self.functions(self.parent);after=self.functions(self.full)
        self.assertEqual(set(before),set(after))
        class RemoveLimits(ast.NodeTransformer):
            def visit_Call(self,node):
                self.generic_visit(node)
                if isinstance(node.func,ast.Attribute) and node.func.attr=='AsyncClient':
                    node.keywords=[keyword for keyword in node.keywords if keyword.arg!='limits']
                return node
        for name in before:
            if name=='observations':continue
            transformed=RemoveLimits().visit(copy.deepcopy(after[name]))
            self.assertEqual(self.dump(before[name]),self.dump(transformed),name)
        observed=copy.deepcopy(after['observations'])
        for node in ast.walk(observed):
            if isinstance(node,ast.Dict):
                pairs=[(key,value) for key,value in zip(node.keys,node.values)
                    if not isinstance(key,ast.Constant) or key.value not in {'parent_observed_trial_sha256','health_connection_policy'}]
                node.keys=[key for key,_ in pairs];node.values=[value for _,value in pairs]
                for index,key in enumerate(node.keys):
                    if isinstance(key,ast.Constant) and key.value=='scope':
                        node.values[index]=ast.Constant('diagnostic bookkeeping; no query/yield/policy/retry repair')
        self.assertEqual(self.dump(before['observations']),self.dump(observed))
        self.assertEqual(fresh.CODE_NAMES,{'adapter.py','trial_fresh_probe.py','runtime-manifest.json'})
        # Compare the complete module as well, so an added top-level statement,
        # changed cap/import or hidden executable expression cannot evade the
        # function-only comparison above.
        normalized=RemoveLimits().visit(copy.deepcopy(self.full))
        normalized.body[0]=copy.deepcopy(self.parent.body[0])
        normalized.body=[node for node in normalized.body if not(isinstance(node,ast.Assign)
            and any(isinstance(target,ast.Name) and target.id=='PARENT_OBSERVED_TRIAL_SHA' for target in node.targets))]
        for index,node in enumerate(normalized.body):
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name=='observations':
                normalized.body[index]=observed
        class ParentFilename(ast.NodeTransformer):
            def visit_Constant(self,node):
                if node.value=='trial_fresh_probe.py':node.value='trial_observed.py'
                return node
        normalized=ParentFilename().visit(normalized)
        self.assertEqual(self.dump(self.parent),self.dump(normalized))
        self.assertEqual(hashlib.sha256((HERE/'trial_observed.py').read_bytes()).hexdigest(),
            'b291d4bebf3ed712bc0ea9c383c54d6a0f1c316753de49746793952d6cc52c32')

    def test_complete_narrow_ast_delta_is_declared_limits_six_samples_and_metadata(self):
        before=copy.deepcopy(self.narrow_parent);after=copy.deepcopy(self.narrow)
        after.body[0]=copy.deepcopy(before.body[0])
        class ForwardOnly(ast.NodeTransformer):
            def visit_Assign(self,node):
                names={target.id for target in node.targets if isinstance(target,ast.Name)}
                if names & {'PARENT_PERIODIC_SOURCE_SHA','distinct_stream'}:return None
                if names=={'HEALTH_SAMPLES'}:node.value=ast.Constant(3)
                return self.generic_visit(node)
            def visit_Expr(self,node):
                if isinstance(node.value,ast.Call) and any(isinstance(arg,ast.Constant)
                        and arg.value=='fresh_health_stream_reused_or_unobserved' for arg in node.value.args):
                    return None
                return self.generic_visit(node)
            def visit_Constant(self,node):
                if node.value=='recipe_fresh_http_diagnostic.py':node.value='recipe_periodic_http_diagnostic.py'
                return node
            def visit_Dict(self,node):
                self.generic_visit(node)
                pairs=[(key,value) for key,value in zip(node.keys,node.values)
                    if not isinstance(key,ast.Constant) or key.value not in {
                        'parent_periodic_source_sha256','health_connection_policy',
                        'network_stream_distinct_from_all_prior_successes'}]
                node.keys=[key for key,_ in pairs];node.values=[value for _,value in pairs]
                return node
            def visit_Call(self,node):
                self.generic_visit(node)
                if isinstance(node.func,ast.Attribute) and node.func.attr=='AsyncClient':
                    node.keywords=[keyword for keyword in node.keywords if keyword.arg!='limits']
                if isinstance(node.func,ast.Attribute) and node.func.attr=='emit':
                    node.keywords=[keyword for keyword in node.keywords
                                   if keyword.arg not in {'max_connections','max_keepalive_connections'}]
                    for keyword in node.keywords:
                        if keyword.arg=='keepalive_client_seconds':
                            keyword.value=ast.parse('httpx.Limits().keepalive_expiry',mode='eval').body
                return node
        normalized=ForwardOnly().visit(after)
        self.assertEqual(self.dump(before),self.dump(normalized))
        self.assertEqual(hashlib.sha256((HERE/'recipe_periodic_http_diagnostic.py').read_bytes()).hexdigest(),
            '073ba7d60af2b480f4379f9085a2807ebe262fd17e7c2c0a1d4bc2122e9e6624')

    def test_eight_final_proofs_and_fatal_full_trial_path_are_unchanged(self):
        reasons={'final_status','retained_economics','state_original_equality','final_originals',
                 'terminal_assessments','recovery_policy','forbidden_operation','memory_result'}
        def proof_calls(tree):
            return {node.args[-1].value:self.dump(node) for node in ast.walk(tree)
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='need'
                and node.args and isinstance(node.args[-1],ast.Constant) and node.args[-1].value in reasons}
        self.assertEqual(set(proof_calls(self.full)),reasons)
        self.assertEqual(proof_calls(self.parent),proof_calls(self.full))
        # The parent/fresh whole-module comparison also covers timeout900,
        # fatal BaseException return1, .25 polling and all server/resource caps.
        self.assertEqual((fresh.OUTPUT_BYTES,fresh.OUTPUT_EVENTS),(262144,512))

    def test_limits_literal_and_single_client_in_both_cases(self):
        for tree in (self.full,self.narrow):
            clients=[node for node in ast.walk(tree) if isinstance(node,ast.Call)
                and isinstance(node.func,ast.Attribute) and node.func.attr=='AsyncClient']
            self.assertEqual(len(clients),1)
            kwargs={key.arg:key.value for key in clients[0].keywords}
            self.assertEqual(kwargs['timeout'].value,60)
            self.assertIs(kwargs['trust_env'].value,False)
            self.assertIs(kwargs['follow_redirects'].value,False)
            limits=kwargs['limits'];self.assertEqual(limits.func.attr,'Limits')
            self.assertEqual({key.arg:key.value.value for key in limits.keywords},
                {'max_connections':100,'max_keepalive_connections':0,'keepalive_expiry':5.0})

    def test_narrow_six_fixed_attempts_schedule_and_stream_guard(self):
        count=next(node.value.value for node in self.narrow.body if isinstance(node,ast.Assign)
            and any(isinstance(target,ast.Name) and target.id=='HEALTH_SAMPLES' for target in node.targets))
        self.assertEqual(count,6)
        def gate(tree):
            return next(node.test for node in ast.walk(tree) if isinstance(node,ast.If)
                and isinstance(node.test,ast.BoolOp) and isinstance(node.test.values[0],ast.Attribute)
                and self.dump(node.test.values[0])=="Attribute(value=Name(id='server', ctx=Load()), attr='started', ctx=Load())")
        self.assertEqual(self.dump(gate(self.narrow_parent)),self.dump(gate(self.narrow)))
        last=[node for node in ast.walk(self.narrow) if isinstance(node,ast.Assign)
            and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id=='last_health']
        self.assertEqual(len(last),2)
        self.assertEqual(self.dump(last[-1].value),"Name(id='elapsed', ctx=Load())")
        # Execute only the exact public scalar identity-check statements from
        # the diagnostic, never its HTTP/store/canonical graph functions.
        assignment=next(node for node in ast.walk(self.narrow) if isinstance(node,ast.Assign)
            and any(isinstance(target,ast.Name) and target.id=='distinct_stream' for target in node.targets))
        check=next(node for node in ast.walk(self.narrow) if isinstance(node,ast.Expr)
            and isinstance(node.value,ast.Call) and any(isinstance(arg,ast.Constant)
                and arg.value=='fresh_health_stream_reused_or_unobserved' for arg in node.value.args))
        fragment=ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(assignment),copy.deepcopy(check)],type_ignores=[]))
        held=[object() for _ in range(6)]
        for stream in (None,held[0],held[4]):
            with self.assertRaises(fresh.Refused):exec(compile(fragment,'public-stream-check','exec'),
                {'stream':stream,'held_streams':held,'trial':fresh})
        namespace={'stream':object(),'held_streams':held,'trial':fresh}
        exec(compile(fragment,'public-stream-check','exec'),namespace)
        self.assertIs(namespace['distinct_stream'],True)
        append=next(node for node in ast.walk(self.narrow) if isinstance(node,ast.If)
            and isinstance(node.test,ast.Compare) and self.dump(node.test)==
            "Compare(left=Name(id='stream', ctx=Load()), ops=[IsNot()], comparators=[Constant(value=None)])")
        exact=ast.fix_missing_locations(ast.Module(body=[copy.deepcopy(assignment),copy.deepcopy(check),
            copy.deepcopy(append)],type_ignores=[]))
        compiled=compile(exact,'public-six-stream-successes','exec')
        references=[]
        for index in range(6):
            candidate=object()
            state={'stream':candidate,'held_streams':references,'trial':fresh}
            exec(compiled,state)
            self.assertIs(references[-1],candidate)
            self.assertEqual(len(references),index+1)
            self.assertTrue(all(candidate is not earlier for earlier in references[:-1]))
        for bad in (None,references[0],references[-1]):
            with self.assertRaises(fresh.Refused):
                exec(compiled,{'stream':bad,'held_streams':references,'trial':fresh})
            self.assertEqual(len(references),6)


class InstalledPoolPolicy(unittest.IsolatedAsyncioTestCase):
    async def test_pinned_httpx_accepts_no_keepalive_without_network_or_retry(self):
        import httpx
        self.assertEqual(httpx.__version__,'0.28.1')
        async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=60,
                limits=httpx.Limits(max_connections=100,max_keepalive_connections=0,keepalive_expiry=5.0)) as client:
            pool=client._transport._pool
            self.assertEqual((pool._max_connections,pool._max_keepalive_connections,pool._keepalive_expiry),(100,0,5.0))
            self.assertEqual(pool._retries,0)


def load_tests(loader,standard,pattern):
    # Reuse only the prior eight metadata-only helper tests against the forward
    # copy's unchanged helpers. This changes test-module binding, not a canonical
    # runtime/model class, maintained module or CLI behavior.
    path=HERE/'test_trial_observed.py';raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='94806e324537410e616b5a1a6736422ab9a431989eb4449c2d9fbec299a79771':
        raise RuntimeError('public_helper_tests_changed')
    spec=importlib.util.spec_from_file_location('verified_public_observed_tests',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.observed=fresh
    standard.addTests(loader.loadTestsFromTestCase(module.ObservedHelpers))
    standard.addTests(loader.loadTestsFromTestCase(module.ObservedLedger))
    return standard


if __name__=='__main__':unittest.main()
