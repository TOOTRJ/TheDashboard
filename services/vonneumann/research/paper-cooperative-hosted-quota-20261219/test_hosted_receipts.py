"""Tiny public/mocked guards; no receipts, proc, HTTP, environment or host probe."""
import ast
from collections.abc import Mapping
from contextlib import ExitStack
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

PATH=Path(__file__).with_name('hosted_receipts.py')
SPEC=importlib.util.spec_from_file_location('_cooperative_receipt_guards',PATH)
h=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(h)


def info(**changes):
 values=dict(st_dev=1,st_ino=2,st_uid=10001,st_gid=10001,st_mode=stat.S_IFREG|0o600,
  st_nlink=1,st_size=3,st_mtime_ns=1,st_ctime_ns=1)
 values.update(changes);return SimpleNamespace(**values)


class FakePath:
 def __init__(self,name,metadata):self.name=name;self.metadata=metadata
 def __str__(self):return '/fake/'+self.name
 def resolve(self,**_):return self
 def lstat(self):return self.metadata


class Filesystem:
 def __init__(self):
  self.raw={name:(b'' if name=='hosted-stderr-private.bin' else b'private-receipt-marker') for name in h.MAXIMUM}
  self.files={name:info(st_ino=100+i,st_size=len(self.raw[name])) for i,name in enumerate(h.MAXIMUM)}
  self.paths=[FakePath(name,info(st_ino=i,st_mode=stat.S_IFDIR|0o700,st_nlink=2,st_size=8)) for i,name in enumerate(('old','new','attempt'))]
  self.handles={};self.closed=[];self.read_names=[];self.entries=list(h.MAXIMUM);self.after_read=None
 def open(self,path,flags,**_):
  name=str(path).rsplit('/',1)[-1];fd=20+len(self.handles)
  value=next((p.metadata for p in self.paths if p.name==name),self.files.get(name))
  if value is None:raise FileNotFoundError()
  self.handles[fd]=[name,value,0];return fd
 def fstat(self,fd):return self.handles[fd][1]
 def read(self,fd,size):
  row=self.handles[fd];name=row[0];self.read_names.append(name)
  raw=self.raw[name][row[2]:row[2]+size];row[2]+=len(raw)
  if self.after_read:self.after_read(name,row)
  return raw
 def patch(self):
  stack=ExitStack()
  for name,value in zip(('OLD','NEW','ATTEMPT'),self.paths):stack.enter_context(patch.object(h,name,value))
  for name,value in {'open':self.open,'close':self.closed.append,'fstat':self.fstat,'read':self.read,
    'listdir':lambda _:self.entries,'stat':lambda name,**_:self.files[name]}.items():stack.enter_context(patch.object(h.os,name,value))
  return stack


def health():
 return {'alive':True,'version':'paper-service-v6','runtime':{'format':'dashboard-runtime-public-source-v1',
  'bytes':2113754,'sha256':h.SOURCE,'uid':10001,'files':142,'python':'3.12.14','instance_id':h.INSTANCE}}


class KeyOnlyEnvironment(Mapping):
 def __init__(self,forbidden=False):
  self.values={**h.TARGET,'VN_SERVICE_MODE':'paper-v6-closed','VN_DOTENV_DISABLED':'1','PYTHON_DOTENV_DISABLED':'1'}
  self.names=tuple(self.values)+(('RAILWAY_TOKEN',) if forbidden else ())
 def __iter__(self):return iter(self.names)
 def __len__(self):return len(self.names)
 def __getitem__(self,key):
  if key in h.FORBIDDEN:raise AssertionError('credential value read')
  return self.values[key]
 def __contains__(self,_):raise AssertionError('environment membership reads forbidden')


class HostedReceiptGuards(unittest.TestCase):
 def test_exact_eight_existing_contract_bounds(self):
  self.assertEqual(len(h.MAXIMUM),8);self.assertEqual(h.MAX_TOTAL,6815744)
  self.assertEqual({cap for name,cap in h.MAXIMUM.items() if name.endswith('.json')},{1048576})
  self.assertEqual({cap for name,cap in h.MAXIMUM.items() if name.endswith('.bin')},{262144})
  self.assertEqual(h.ATTEMPT,h.OLD/'cooperative-a40ff2fefc4e-20261219'/'attempt-01')

 def test_selected_environment_reads_names_only_and_refuses_present_credentials(self):
  self.assertTrue(h.environment_guard(KeyOnlyEnvironment())['forbidden_credential_names_absent'])
  with self.assertRaises(h.Refused):h.environment_guard(KeyOnlyEnvironment(True))
  value=KeyOnlyEnvironment();value.values['RAILWAY_PROJECT_ID']='wrong'
  with self.assertRaises(h.Refused):h.environment_guard(value)

 def test_health_public_identity_is_typed_and_old_app_specific(self):
  value=health();self.assertTrue(h.health_identity(json.dumps(value).encode()))
  for key,bad in (('files',True),('uid',0),('sha256','a'*64),('instance_id','different')):
   value=health();value['runtime'][key]=bad;self.assertFalse(h.health_identity(json.dumps(value).encode()))
  with self.assertRaises(h.Refused):h.health_identity(b'x'*4097)
  with self.assertRaises(h.Refused):h.health_identity(b'{"alive":true,"alive":true}')

 def test_caps_exact_and_bounded_without_resource_calls(self):
  raw={'cpu.max':b'50000 100000\n','memory.max':b'499998720\n','memory.swap.max':b'0\n'}
  self.assertEqual(h.parse_caps(raw)['memory_max'],499998720)
  for key,value in (('cpu.max',b'50001 100000'),('memory.max',b'max'),('memory.swap.max',b'1'),('cpu.max',b'0'*129)):
   with self.subTest(key=key,value=value),self.assertRaises(h.Refused):h.parse_caps({**raw,key:value})

 def test_explicit_arguments_only_and_bad_selection_precedes_guard(self):
  self.assertEqual(h.arguments(['--metadata']),('metadata',None,None))
  for args in ([],['--download','../input/originals.sqlite3','--expected-sha256','a'*64],['--download',next(iter(h.MAXIMUM))]):
   with self.assertRaises(h.Refused):h.arguments(args)
  with patch.object(h,'guard') as guard:
   with self.assertRaises(h.Refused):h.select('download','../anything','a'*64)
   guard.assert_not_called()

 def test_context_failure_precedes_any_receipt_access(self):
  with patch.object(h,'guard',side_effect=h.Refused('context')),patch.object(h,'ReceiptSet') as receipts:
   with self.assertRaises(h.Refused):h.select('metadata')
   receipts.assert_not_called()

 def test_metadata_is_only_hashes_and_stat_fields_and_closes_all_fds(self):
  fs=Filesystem()
  with fs.patch(),patch.object(h,'guard',return_value={'safe':True}):result=h.select('metadata')
  self.assertEqual(set(result['files']),set(h.MAXIMUM));self.assertFalse(result['acceptance_established'])
  self.assertFalse(result['receipt_bodies_published']);self.assertNotIn('private-receipt-marker',json.dumps(result))
  for name,row in result['files'].items():self.assertEqual(row['sha256'],hashlib.sha256(fs.raw[name]).hexdigest())
  self.assertEqual(set(fs.closed),set(fs.handles))

 def test_invalid_or_extra_metadata_precedes_all_body_reads(self):
  for bad in ('link','owner','mode','oversize','extra'):
   fs=Filesystem();name=next(iter(h.MAXIMUM))
   if bad=='extra':fs.entries.append('unrelated-private-file')
   else:
    changes={'link':{'st_nlink':2},'owner':{'st_uid':0},'mode':{'st_mode':stat.S_IFREG|0o644},'oversize':{'st_size':h.MAXIMUM[name]+1}}[bad]
    fs.files[name]=info(**changes)
   with self.subTest(bad=bad),fs.patch(),patch.object(h,'guard',return_value={}):
    with self.assertRaises(h.Refused):h.select('metadata')
   self.assertEqual(fs.read_names,[]);self.assertEqual(set(fs.closed),set(fs.handles))

 def test_deliberate_named_download_requires_same_hash_and_reads_only_one_file(self):
  fs=Filesystem();name='hosted-events-original.json';digest=hashlib.sha256(fs.raw[name]).hexdigest()
  with fs.patch(),patch.object(h,'guard',return_value={}):result=h.select('download',name,digest)
  self.assertEqual(base64.b64decode(result['content_base64']),fs.raw[name]);self.assertEqual(set(fs.read_names),{name})
  self.assertTrue(result['private_download_transport']);self.assertFalse(result['acceptance_established'])
  self.assertEqual(set(fs.closed),set(fs.handles))
  fs=Filesystem()
  with fs.patch(),patch.object(h,'guard',return_value={}):
   with self.assertRaises(h.Refused):h.select('download',name,'0'*64)
  self.assertEqual(set(fs.closed),set(fs.handles))

 def test_empty_stderr_transport_is_exact_and_changed_fd_refuses(self):
  fs=Filesystem();name='hosted-stderr-private.bin'
  with fs.patch(),patch.object(h,'guard',return_value={}):result=h.select('download',name,hashlib.sha256(b'').hexdigest())
  self.assertEqual(result['bytes'],0);self.assertEqual(result['content_base64'],'')
  fs=Filesystem()
  def mutate(name,row):row[1]=info(st_ino=row[1].st_ino,st_size=len(fs.raw[name]),st_ctime_ns=2)
  fs.after_read=mutate
  with fs.patch(),patch.object(h,'guard',return_value={}):
   with self.assertRaises(h.Refused):h.select('metadata')
  self.assertEqual(set(fs.closed),set(fs.handles))

 def test_imports_and_actions_have_no_runtime_write_or_process_api(self):
  tree=ast.parse(PATH.read_bytes())
  modules={node.module for node in tree.body if isinstance(node,ast.ImportFrom)}
  modules.update(alias.name for node in tree.body if isinstance(node,ast.Import) for alias in node.names)
  self.assertFalse(any(name and name.startswith(('vonneumann','subprocess')) for name in modules))
  forbidden={'chmod','chown','mkdir','makedirs','unlink','rename','remove','Popen','system','execv','setuid','setgid'}
  self.assertFalse(any(isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr in forbidden for node in ast.walk(tree)))


if __name__=='__main__':unittest.main()
