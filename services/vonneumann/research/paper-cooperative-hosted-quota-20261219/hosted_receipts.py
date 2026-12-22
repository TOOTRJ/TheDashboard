"""Fixed eight-receipt readback; inert until --metadata or named --download.

Metadata prints no receipt bodies. Explicit named download is private base64
transport, never a public diagnostic. No files, permissions or processes change.
"""
from contextlib import ExitStack
import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
import time

OLD=Path('/tmp/dashboard-paper18-hosted-20261216-5f5a6a174ae74709a1c11f535e0105ab')
NEW=OLD/'cooperative-a40ff2fefc4e-20261219'
ATTEMPT=NEW/'attempt-01'
TARGET={'RAILWAY_PROJECT_ID':'38facb49-4de9-4d66-85aa-2861e0306dcf',
 'RAILWAY_ENVIRONMENT_ID':'9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
 'RAILWAY_SERVICE_ID':'8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
 'RAILWAY_DEPLOYMENT_ID':'6de5c84c-e346-4fd8-bbc4-9cb766cc166e'}
SOURCE='50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
INSTANCE='cc27b941-bbfd-4fa4-9e01-2c3c37eb49a6'
JSON_NAMES=('hosted-cleanup-original.json','hosted-process-original.json','hosted-attempt-original.json',
 'hosted-events-original.json','hosted-samples-original.json','hosted-parent-verdict-original.json')
MAXIMUM={**{name:1048576 for name in JSON_NAMES},
 'hosted-stdout-private.bin':262144,'hosted-stderr-private.bin':262144}
MAX_TOTAL=sum(MAXIMUM.values())  #6,815,744 bytes: unchanged strict-verifier caps.
FORBIDDEN=('SUPABASE_SERVICE_ROLE_KEY','SUPABASE_SECRET_KEY','RAILWAY_TOKEN','RAILWAY_API_TOKEN',
 'JUPITER_API_KEY','JUP_API_KEY','VN_SOLANA_RPC_URL','BIRDEYE_API_KEY','VN_PAPER_DB_LOGIN',
 'VN_PAPER_DB_PASSWORD','VN_DATABASE_CA_PEM','VN_ECONOMIC_LOGIN','VN_ECONOMIC_PASSWORD',
 'VN_RELAY_LOGIN','VN_RELAY_PASSWORD')


class Refused(RuntimeError):pass


def need(value,reason):
 if not value:raise Refused(reason)


def unique(pairs):
 result={}
 for key,value in pairs:
  need(key not in result,'duplicate_json_key');result[key]=value
 return result


def identity(s):
 return (s.st_dev,s.st_ino,s.st_uid,s.st_gid,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)


def metadata(s):
 return {'uid':s.st_uid,'gid':s.st_gid,'mode':stat.S_IMODE(s.st_mode),'nlink':s.st_nlink,'bytes':s.st_size}


def environment_guard(environment):
 need(all(environment.get(name)==value for name,value in TARGET.items()),'target_identity')
 need(environment.get('VN_SERVICE_MODE')=='paper-v6-closed'
      and environment.get('VN_DOTENV_DISABLED')=='1'
      and environment.get('PYTHON_DOTENV_DISABLED')=='1','closed_mode')
 names=frozenset(environment)  #Mapping membership can read values; iterate keys only.
 need(not names.intersection(FORBIDDEN),'credential_name_present')
 return {'target_matches':True,'closed_mode':True,'forbidden_credential_names_absent':True,
         'credential_values_read':False}


def health_identity(raw):
 need(type(raw) is bytes and 0<len(raw)<=4096,'health_bound')
 value=json.loads(raw,object_pairs_hook=unique);need(type(value) is dict,'health_schema')
 runtime=value.get('runtime');need(type(runtime) is dict,'health_schema')
 return (value.get('alive') is True and value.get('version')=='paper-service-v6'
   and runtime.get('format')=='dashboard-runtime-public-source-v1'
   and type(runtime.get('bytes')) is int and runtime['bytes']==2113754
   and runtime.get('sha256')==SOURCE and type(runtime.get('uid')) is int and runtime['uid']==10001
   and type(runtime.get('files')) is int and runtime['files']==142
   and runtime.get('python')=='3.12.14' and runtime.get('instance_id')==INSTANCE)


def health_guard():
 connection=http.client.HTTPConnection('127.0.0.1',8080,timeout=5)
 try:
  connection.request('GET','/health',headers={'Connection':'close'})
  response=connection.getresponse();raw=response.read(4097)
  need(response.status==200 and response.getheader('Cache-Control')=='no-store'
       and health_identity(raw),'closed_app_identity')
  return {'expected_app_identity_matches':True,'health_status':200,
          'closed_mode_proven_by_health_alone':False}
 finally:connection.close()


def parse_caps(raw):
 need(type(raw) is dict and set(raw)=={'cpu.max','memory.max','memory.swap.max'},'cgroup_schema')
 need(all(type(value) is bytes and 0<len(value)<=128 for value in raw.values()),'cgroup_bound')
 need(re.fullmatch(rb'[0-9]{1,20} [0-9]{1,20}\n?',raw['cpu.max']) is not None,'cpu_profile')
 quota,period=map(int,raw['cpu.max'].split());values=[quota,period]
 for name in ('memory.max','memory.swap.max'):
  need(re.fullmatch(rb'[0-9]{1,20}\n?',raw[name]) is not None,'memory_profile');values.append(int(raw[name]))
 need(values==[50000,100000,499998720,0],'cgroup_profile')
 return dict(zip(('cpu_quota_us','cpu_period_us','memory_max','swap_max'),values))


def caps_guard():
 values={}
 for name in ('cpu.max','memory.max','memory.swap.max'):
  fd=os.open('/sys/fs/cgroup/'+name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
  try:values[name]=os.read(fd,129)
  finally:os.close(fd)
 return parse_caps(values)


def guard():
 need(os.getpid()>1 and sys.flags.isolated and sys.dont_write_bytecode
      and sys.version_info[:3]==(3,12,14) and sys.platform=='linux'
      and Path.cwd()==Path('/app'),'execution_context')
 context=environment_guard(os.environ)
 context.update(health_guard());context['current_console_cgroup_caps']=caps_guard()
 context['app_pid_cgroup_correlated_by_this_helper']=False
 return context


class ReceiptSet:
 """Keep descriptor-bound fixed ancestors and validate every size before reads."""
 def __enter__(self):
  self.stack=ExitStack();self.directories=[]
  try:
   previous=None
   for path in (OLD,NEW,ATTEMPT):
    need(path.resolve(strict=True)==path,'receipt_directory_path');before=path.lstat()
    fd=os.open(str(path) if previous is None else path.name,
               os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,**({} if previous is None else {'dir_fd':previous}))
    self.stack.callback(os.close,fd);opened=os.fstat(fd)
    need(identity(before)==identity(opened) and stat.S_ISDIR(opened.st_mode)
         and opened.st_uid==opened.st_gid==10001 and stat.S_IMODE(opened.st_mode)==0o700,
         'receipt_directory_metadata')
    self.directories.append((path,fd,identity(opened)));previous=fd
   self.fd=previous
   need(set(os.listdir(self.fd))==set(MAXIMUM),'receipt_inventory')
   self.before={name:os.stat(name,dir_fd=self.fd,follow_symlinks=False) for name in MAXIMUM}
   for name,s in self.before.items():
    need(stat.S_ISREG(s.st_mode) and s.st_uid==s.st_gid==10001 and stat.S_IMODE(s.st_mode)==0o600
         and s.st_nlink==1 and 0<=s.st_size<=MAXIMUM[name]
         and (name.endswith('.bin') or s.st_size>0),'receipt_metadata')
   need(sum(s.st_size for s in self.before.values())<=MAX_TOTAL,'receipt_total_bound')
   return self
  except BaseException:self.stack.close();raise

 def unchanged(self):
  for path,fd,before in self.directories:
   need(identity(os.fstat(fd))==before==identity(path.lstat()),'receipt_directory_changed')
  need(set(os.listdir(self.fd))==set(MAXIMUM),'receipt_inventory_changed')
  for name,s in self.before.items():
   need(identity(os.stat(name,dir_fd=self.fd,follow_symlinks=False))==identity(s),'receipt_changed')

 def read(self,name):
  need(name in MAXIMUM,'receipt_name');self.unchanged()
  fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=self.fd)
  try:
   need(identity(os.fstat(fd))==identity(self.before[name]),'receipt_changed');raw=bytearray()
   while True:
    chunk=os.read(fd,min(65536,MAXIMUM[name]+1-len(raw)))
    if not chunk:break
    raw.extend(chunk);need(len(raw)<=MAXIMUM[name],'receipt_bound')
   need(len(raw)==self.before[name].st_size and identity(os.fstat(fd))==identity(self.before[name]),'receipt_changed')
  finally:os.close(fd)
  self.unchanged();return bytes(raw)

 def __exit__(self,*_):self.stack.close()


def select(action,name=None,expected_sha256=None):
 need(action in ('metadata','download'),'explicit_action')
 if action=='download':
  need(name in MAXIMUM and type(expected_sha256) is str
       and re.fullmatch('[a-f0-9]{64}',expected_sha256) is not None,'download_selection')
 else:need(name is None and expected_sha256 is None,'metadata_selection')
 context=guard()  #No receipt body can be read before context/caps checks.
 with ReceiptSet() as receipts:
  if action=='metadata':
   rows={}
   for selected in MAXIMUM:
    raw=receipts.read(selected)
    rows[selected]={**metadata(receipts.before[selected]),'sha256':hashlib.sha256(raw).hexdigest()}
   receipts.unchanged()
   return {'format':'dashboard-cooperative-receipt-metadata-v1','ok':True,'context':context,
    'files':rows,'total_bytes':sum(row['bytes'] for row in rows.values()),'maximum_total_bytes':MAX_TOTAL,
    'receipt_bodies_published':False,'acceptance_established':False,
    'durable_parent_verdict_and_local_verifier_required':True}
  raw=receipts.read(name);digest=hashlib.sha256(raw).hexdigest()
  need(digest==expected_sha256,'download_hash_changed');receipts.unchanged()
  return {'format':'dashboard-cooperative-private-receipt-download-v1','ok':True,
   'file':name,'bytes':len(raw),'sha256':digest,'content_base64':base64.b64encode(raw).decode('ascii'),
   'private_download_transport':True,'acceptance_established':False}


def arguments(argv):
 if argv==['--metadata']:return ('metadata',None,None)
 if len(argv)==4 and argv[0]=='--download' and argv[2]=='--expected-sha256':
  need(argv[1] in MAXIMUM and re.fullmatch('[a-f0-9]{64}',argv[3]) is not None,'download_selection')
  return ('download',argv[1],argv[3])
 raise Refused('explicit_action')


def main(argv):
 previous=None
 try:
  action,name,digest=arguments(argv)
  need(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0),'existing_timer')
  def expired(*_):raise Refused('readback_deadline')
  previous=signal.signal(signal.SIGALRM,expired);signal.setitimer(signal.ITIMER_REAL,15)
  started=time.monotonic();result=select(action,name,digest)
  raw=json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False)
  maximum=16384 if action=='metadata' else 4096+4*((MAXIMUM[name]+2)//3)
  need(len(raw.encode())<=maximum and time.monotonic()-started<=15,'output_or_time_bound')
  print(raw,flush=True);return 0
 except BaseException:
  print('{"format":"dashboard-cooperative-receipt-readback-v1","ok":false,"failure":"readback_unavailable","acceptance_established":false}',flush=True);return 1
 finally:
  if previous is not None:signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,previous)


if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
