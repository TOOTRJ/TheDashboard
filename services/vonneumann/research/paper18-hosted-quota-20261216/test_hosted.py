"""Public AST/fault checks only; never run main, service, HTTP or staged data."""
from __future__ import annotations

import ast
from collections.abc import Mapping
from copy import deepcopy
import hashlib
import importlib.util
import os
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'paper18-recovery-quota-20261216'
sys.path.insert(0,str(HERE))
import trial_hosted as hosted


class HostedPreparation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before=ast.parse((PARENT/'trial_fresh_probe.py').read_bytes())
        cls.after=ast.parse((HERE/'trial_hosted.py').read_bytes())

    def setUp(self):
        for target,name in ((socket,'create_connection'),(socket.socket,'connect'),
                            (socket.socket,'connect_ex'),(socket.socket,'bind')):
            guard=patch.object(target,name,side_effect=AssertionError('network_forbidden'))
            guard.start();self.addCleanup(guard.stop)

    @staticmethod
    def dump(value):return ast.dump(value,include_attributes=False)

    def functions(self,tree):
        return {node.name:node for node in tree.body
                if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}

    def test_frozen_public_inputs_are_byte_exact(self):
        for name,digest in {'adapter.py':'905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
                            'runtime-manifest.json':'8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8'}.items():
            self.assertEqual((HERE/name).read_bytes(),(PARENT/name).read_bytes())
            self.assertEqual(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),digest)
        self.assertEqual(hashlib.sha256((PARENT/'trial_fresh_probe.py').read_bytes()).hexdigest(),
                         '9e69d0924ed3b543e9d19f1c31a7592784a5978d9ee1ef7443d0f578d3b54a9e')

    def test_canonical_recovery_ast_has_only_declared_staging_and_port_differences(self):
        before=self.functions(self.before)['run_recovery']
        after=deepcopy(self.functions(self.after)['run_recovery'])
        class Normalize(ast.NodeTransformer):
            def visit_Name(self,node):
                if node.id=='INPUT_DIR':return ast.parse("Path('/trial-input')",mode='eval').body
                if node.id=='PROBE_PORT':return ast.Constant(8080)
                if node.id=='staging_info':node.id='mount_info'
                return node
            def visit_arg(self,node):
                if node.arg=='staging_info':node.arg='mount_info'
                return node
            def visit_Constant(self,node):
                if type(node.value) is str:node.value=node.value.replace('127.0.0.1:8081','127.0.0.1:8080')
                return node
            def visit_keyword(self,node):
                if node.arg=='staging':node.arg='mounts'
                return self.generic_visit(node)
            def visit_Assign(self,node):
                if any(isinstance(target,ast.Subscript) and isinstance(target.value,ast.Name)
                       and target.value.id=='staging_info' and isinstance(target.slice,ast.Constant)
                       and target.slice.value in {'post_replay_integrity_bytes','before_after_identity_hash_verified'}
                       for target in node.targets):return None
                return self.generic_visit(node)
            def visit_Dict(self,node):
                self.generic_visit(node)
                pairs=[(key,value) for key,value in zip(node.keys,node.values)
                       if not isinstance(key,ast.Constant) or key.value not in {
                           'whole_current_execution_cgroup','app_pid_cgroup_correlated','isolated_docker_claim'}]
                node.keys=[key for key,_ in pairs];node.values=[value for _,value in pairs]
                return node
        self.assertEqual(self.dump(before),self.dump(Normalize().visit(after)))

    def test_all_eight_canonical_final_proofs_and_observation_helpers_are_unchanged(self):
        reasons={'final_status','retained_economics','state_original_equality','final_originals',
                 'terminal_assessments','recovery_policy','forbidden_operation','memory_result'}
        def proof(tree):
            return {node.args[-1].value:self.dump(node) for node in ast.walk(tree)
                    if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='need'
                    and node.args and isinstance(node.args[-1],ast.Constant) and node.args[-1].value in reasons}
        self.assertEqual(set(proof(self.after)),reasons)
        self.assertEqual(proof(self.before),proof(self.after))
        before=self.functions(self.before);after=self.functions(self.after)
        changed={'_readonly_file','verify_runtime','cgroup_snapshot','mounts','guard_network',
                 'safe_exception_chain','observations','run_recovery','main'}
        for name in set(before)-changed:
            self.assertEqual(self.dump(before[name]),self.dump(after[name]),name)

    def test_fresh_sampler_and_original_deadlines_caps_remain(self):
        clients=[node for node in ast.walk(self.after) if isinstance(node,ast.Call)
                 and isinstance(node.func,ast.Attribute) and node.func.attr=='AsyncClient']
        self.assertEqual(len(clients),1)
        keywords={item.arg:item.value for item in clients[0].keywords}
        self.assertEqual(keywords['timeout'].value,60)
        self.assertIs(keywords['trust_env'].value,False)
        self.assertIs(keywords['follow_redirects'].value,False)
        self.assertEqual({item.arg:item.value.value for item in keywords['limits'].keywords},
                         {'max_connections':100,'max_keepalive_connections':0,'keepalive_expiry':5.0})
        self.assertEqual((hosted.OUTPUT_BYTES,hosted.OUTPUT_EVENTS),(262144,512))
        self.assertEqual(hosted.PROBE_PORT,8081)
        self.assertEqual(hosted.EXPECTED_MEMORY_MAX,499998720)

    def test_network_audit_allows_only_private_probe_8081(self):
        function=self.functions(self.after)['guard_network']
        audit=next(node for node in function.body if isinstance(node,ast.FunctionDef))
        fragment=ast.fix_missing_locations(ast.Module(body=[deepcopy(audit)],type_ignores=[]))
        namespace={'need':hosted.need,'Refused':hosted.Refused,'PROBE_PORT':8081}
        exec(compile(fragment,'public-hosted-network-guard','exec'),namespace)
        namespace['audit']('socket.connect',(None,('127.0.0.1',8081)))
        namespace['audit']('socket.getaddrinfo',('127.0.0.1',8081))
        for event,args in (('socket.connect',(None,('127.0.0.1',8080))),
                           ('socket.bind',(None,('0.0.0.0',8081))),
                           ('socket.getaddrinfo',('provider.invalid',443))):
            with self.subTest(event=event,args=args),self.assertRaises(hosted.Refused):
                namespace['audit'](event,args)

    def test_unknown_or_overbudget_native_cgroup_values_refuse_before_input(self):
        class FakePath:
            def __init__(self,name):self.name=name
            def __truediv__(self,name):return FakePath(name)
            def read_text(self):return {'cpu.max':'50000 100000','memory.max':'499998720',
                                        'memory.swap.max':'0','memory.peak':'1024',
                                        'memory.current':'512'}[self.name]
        with patch.object(hosted,'Path',FakePath),patch.object(hosted.os,'sysconf',return_value=4096),\
             patch.object(hosted,'_numbers',return_value={}),\
             patch.object(hosted.resource,'getrusage',return_value=SimpleNamespace(ru_maxrss=1)):
            self.assertEqual(hosted.cgroup_snapshot()['memory_max'],499998720)
            with patch.object(hosted,'EXPECTED_MEMORY_MAX',None):
                with self.assertRaises(hosted.Refused):hosted.cgroup_snapshot()
            with patch.object(hosted,'EXPECTED_MEMORY_MAX',500000001):
                with self.assertRaises(hosted.Refused):hosted.cgroup_snapshot()

    def test_inherited_private_or_extra_environment_refuses_before_filesystem(self):
        expected={'PATH':'/usr/local/bin:/usr/bin:/bin','HOME':str(hosted.STAGING),'TMPDIR':str(hosted.STAGING),
                  'LANG':'C.UTF-8','PYTHON_DOTENV_DISABLED':'1','VN_DOTENV_DISABLED':'1',
                  'PYTHONDONTWRITEBYTECODE':'1','VN_SERVICE_MODE':'closed',
                  'TRIAL_INPUT_MANIFEST_SHA256':hosted.INPUT_SEAL}
        class FilesystemReached(Exception):pass
        with patch.object(hosted.sys,'flags',SimpleNamespace(isolated=1)),\
             patch.object(hosted.sys,'dont_write_bytecode',True),\
             patch.object(hosted.sys,'version_info',(3,12,14)),\
             patch.object(hosted.sys,'platform','linux'),\
             patch.object(hosted.os,'getuid',return_value=10001),\
             patch.object(hosted.os,'getgid',return_value=10001),\
             patch.object(hosted,'_directory',side_effect=FilesystemReached):
            with patch.dict(os.environ,expected,clear=True):
                with self.assertRaises(FilesystemReached):hosted.verify_runtime()
            for key in ('RAILWAY_TOKEN','JUPITER_API_KEY','VN_PAPER_DB_PASSWORD','UNEXPECTED'):
                with self.subTest(key=key),patch.dict(os.environ,{**expected,key:'synthetic'},clear=True):
                    with self.assertRaises(hosted.Refused):hosted.verify_runtime()
            class NamesOnly(Mapping):
                def __iter__(self):return iter((*expected,'JUPITER_API_KEY'))
                def __len__(self):return len(expected)+1
                def __getitem__(self,key):raise AssertionError('environment_value_not_needed')
                def __contains__(self,key):raise AssertionError('environment_membership_can_fetch_values')
            with patch.object(hosted.os,'environ',NamesOnly()):
                with self.assertRaises(hosted.Refused):hosted.verify_runtime()

    def test_staging_latch_reports_modes_without_mount_or_readonly_root_claims(self):
        private_snapshot={'synthetic_private':'never-published'}
        with patch.object(hosted,'_STAGING_BEFORE',None),\
             patch.object(hosted,'_staging_snapshot',return_value=private_snapshot):
            result=hosted.staging_begin()
            self.assertNotIn('synthetic_private',hosted.canonical(result).decode())
            self.assertEqual((result['outer_mode'],result['leaf_mode'],result['file_mode']),(0o700,0o555,0o444))
            self.assertFalse(result['readonly_mount_claim']);self.assertFalse(result['root_readonly_claim'])
            self.assertTrue(result['whole_cgroup_measurement']);self.assertFalse(result['baseline_subtracted'])
            with self.assertRaises(hosted.Refused):hosted.staging_begin()

    def test_end_integrity_hashes_all_tiny_copies_and_rejects_changed_content(self):
        with tempfile.TemporaryDirectory(prefix='hosted-public-hash-') as temporary:
            folder=Path(temporary).resolve();files={};records={}
            for name in ('originals.sqlite3','descriptor.json','terminal.bin','rescue.bin'):
                path=folder/name;path.write_bytes(b'public-synthetic')
                files[('input',name)]=hosted._file_identity(path.stat())
                records[name]={'bytes':len(b'public-synthetic'),'sha256':hashlib.sha256(b'public-synthetic').hexdigest()}
            snapshot={'files':files,'manifest':{'files':records}}
            with patch.object(hosted,'INPUT_DIR',folder),patch.object(hosted,'_STAGING_BEFORE',snapshot),\
                 patch.object(hosted,'_staging_snapshot',return_value=deepcopy(snapshot)),\
                 patch.object(hosted.time,'monotonic',return_value=1):
                self.assertEqual(hosted.staging_end(0),4*len(b'public-synthetic'))
                records['rescue.bin']['sha256']='0'*64
                with self.assertRaises(hosted.Refused):hosted.staging_end(0)


if __name__=='__main__':unittest.main()
