"""PREPARED fixed-path staging only; never upload, launch, delete or touch /app.

Root independently verifies this public source hash before a separate Console
invocation. Explicit actions are not a substitute for data-handoff approval.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

STAGING=Path('/tmp/dashboard-paper18-hosted-20261216-5f5a6a174ae74709a1c11f535e0105ab')
TARGET={'RAILWAY_PROJECT_ID':'38facb49-4de9-4d66-85aa-2861e0306dcf',
        'RAILWAY_ENVIRONMENT_ID':'9bbe52c6-2305-467a-bf39-8d5e1a98e4e4',
        'RAILWAY_SERVICE_ID':'8e78ad4b-1d8f-43e7-898a-3882ac5053d7',
        'RAILWAY_DEPLOYMENT_ID':'6de5c84c-e346-4fd8-bbc4-9cb766cc166e'}
CODE={'trial_hosted.py':'7519dfb4226c5666b5a09e20bc3f66acb4abcb05e00768e2e5b2574ed11d39f5',
      'adapter.py':'905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
      'runtime-manifest.json':'8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8'}
SIZES={'originals.sqlite3':104984576,'descriptor.json':1797,'terminal.bin':315629,
       'rescue.bin':236476,'INPUT-MANIFEST.json':507}
MANIFEST='e78143b787fdcf2f7e101d62563bd307147b10f57696b9a50bc7300052fe8293'
SOURCE='50f01a120c822c1d84cad9b21588232a254794ca2c37492dae20498f16161ddb'
MODULE='4484cc8f3f1c779b7fa23f70473b3d291db9a4d6f011b3802f98826a978b139d'
LOCK='35ff125f03568ce2f940890110ef6eafa88c76d20f964fac552d773e01bf066b'
BINARY='4dbf3143240288fb2170257ffaa7bd030cdda5d2703d1f5f30b627042267e2e3'


class Refused(RuntimeError):pass


def need(value,reason):
    if not value:raise Refused(reason)


def read_public(path,maximum):
    need(path.resolve(strict=True)==path,'public_path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as stream:
        before=os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_size<=maximum,'public_file')
        raw=stream.read(maximum+1);after=os.fstat(stream.fileno())
    need(len(raw)==before.st_size and identity(before)==identity(after),'public_file_changed')
    return raw


def identity(info):
    return (info.st_dev,info.st_ino,info.st_uid,info.st_gid,stat.S_IMODE(info.st_mode),
            info.st_nlink,info.st_size,info.st_mtime_ns,info.st_ctime_ns)


def guard():
    need(os.getpid()>1 and os.getuid()==os.geteuid()==os.getgid()==0,'separate_root_process')
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.version_info[:3]==(3,12,14)
         and sys.platform=='linux' and sys.implementation.name=='cpython','interpreter')
    names=frozenset(os.environ)
    need(set(TARGET)<=names and all(os.environ[name]==value for name,value in TARGET.items()),'exact_target')
    app=Path('/app');need(Path.cwd()==app and app.resolve(strict=True)==app,'app_path')
    raw=read_public(app/'vonneumann/server/runtime_identity.py',8192)
    need(hashlib.sha256(raw).hexdigest()==MODULE,'identity_module_pin')
    namespace={'__name__':'verified_public_source_identity'}
    exec(compile(raw,'verified_public_runtime_identity','exec'),namespace)
    need(namespace['source_identity'](app)=={'format':'dashboard-runtime-public-source-v1',
        'files':142,'bytes':2113754,'sha256':SOURCE},'app_source_pin')
    need(hashlib.sha256(read_public(app/'requirements.txt',2097152)).hexdigest()==LOCK,'lock_pin')
    executable=Path(sys.executable).resolve(strict=True)
    need(hashlib.sha256(read_public(executable,16777216)).hexdigest()==BINARY,'binary_pin')


def root_directory(path):
    need(path.resolve(strict=True)==path,'staging_path')
    info=path.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid==info.st_gid==0
         and stat.S_IMODE(info.st_mode)==0o700,'root_staging_directory')
    return info.st_dev,info.st_ino


def prepare():
    guard()
    try:STAGING.lstat()
    except FileNotFoundError:pass
    else:raise Refused('existing_staging_refused')
    old=os.umask(0o077)
    try:
        os.mkdir(STAGING,0o700)
        os.mkdir(STAGING/'code',0o700);os.mkdir(STAGING/'input',0o700)
        for path in (STAGING,STAGING/'code',STAGING/'input'):root_directory(path)
    finally:os.umask(old)
    return {'action':'prepared','directories':3,'root_owned':True,'private_mode':448,
            'input_files_read':0,'files_uploaded':0,'child_started':False,'existing_app_changed':False}


def open_copy(path,*,size=None,digest=None):
    need(path.resolve(strict=True)==path,'copy_path')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        info=os.fstat(fd)
        need(stat.S_ISREG(info.st_mode) and info.st_uid==info.st_gid==0 and info.st_nlink==1
             and stat.S_IMODE(info.st_mode) in (0o600,0o644) and 0<info.st_size<=134217728,'root_copy_metadata')
        if size is not None:need(info.st_size==size,'copy_size')
        if digest is not None:
            need(info.st_size<=131072,'public_copy_bound')
            raw=os.read(fd,131073)
            need(len(raw)==info.st_size and hashlib.sha256(raw).hexdigest()==digest,'copy_hash')
        need(identity(info)==identity(os.fstat(fd))==identity(path.lstat()),'copy_changed')
        return fd,identity(info)
    except BaseException:
        os.close(fd);raise


def seal():
    guard();paths=(STAGING,STAGING/'code',STAGING/'input')
    directories={path:root_directory(path) for path in paths}
    need({path.name for path in STAGING.iterdir()}=={'code','input'},'outer_inventory')
    need({path.name for path in (STAGING/'code').iterdir()}==set(CODE)
         and {path.name for path in (STAGING/'input').iterdir()}==set(SIZES),'leaf_inventory')
    opened=[]
    try:
        for name,digest in CODE.items():
            opened.append(open_copy(STAGING/'code'/name,digest=digest))
        for name,size in SIZES.items():
            opened.append(open_copy(STAGING/'input'/name,size=size,
                digest=MANIFEST if name=='INPUT-MANIFEST.json' else None))
        # Validate EVERYTHING before the first permission/ownership mutation.
        need(all(identity(os.fstat(fd))==original for fd,original in opened),'copy_changed')
        need(all(root_directory(path)==original for path,original in directories.items()),'directory_changed')
        for fd,_ in opened:os.fchown(fd,10001,10001);os.fchmod(fd,0o444)
        for path in paths[1:]:os.chown(path,10001,10001,follow_symlinks=False);os.chmod(path,0o555,follow_symlinks=False)
        os.chown(STAGING,10001,10001,follow_symlinks=False);os.chmod(STAGING,0o700,follow_symlinks=False)
        need(all(os.fstat(fd).st_uid==os.fstat(fd).st_gid==10001
            and stat.S_IMODE(os.fstat(fd).st_mode)==0o444 for fd,_ in opened),'sealed_file_metadata')
        for path in paths:
            info=path.lstat();mode=0o700 if path==STAGING else 0o555
            need(stat.S_ISDIR(info.st_mode) and info.st_uid==info.st_gid==10001
                 and stat.S_IMODE(info.st_mode)==mode,'sealed_directory_metadata')
    finally:
        for fd,_ in opened:os.close(fd)
    return {'action':'sealed','code_files':3,'input_files':5,'input_body_hashes_deferred_to_child':True,
        'input_manifest_bytes_read':507,'files_uid_gid':10001,'outer_mode':448,'leaf_mode':365,'file_mode':292,
        'child_started':False,'existing_app_changed':False,'automatic_retry':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare','seal'))
    args=parser.parse_args()
    try:result=prepare() if args.action=='prepare' else seal()
    except BaseException as error:
        result={'ok':False,'fixed_reason':str(error) if type(error) is Refused else 'staging_failed',
                'existing_app_changed':False,'automatic_cleanup':False,'child_started':False}
        print(json.dumps(result,sort_keys=True));raise SystemExit(1)
    print(json.dumps(result,sort_keys=True))
