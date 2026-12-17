"""Mocked staging guards; no real filesystem, chown, host or private input."""
from __future__ import annotations

from contextlib import ExitStack
import hashlib
import importlib.util
from pathlib import Path
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('synthetic_hosted_staging',HERE/'hosted_staging.py')
stage=importlib.util.module_from_spec(spec);spec.loader.exec_module(stage)


def info(*,uid=0,gid=0,mode=0o100644,size=1):
    return SimpleNamespace(st_dev=1,st_ino=2,st_uid=uid,st_gid=gid,st_mode=mode,
        st_nlink=1,st_size=size,st_mtime_ns=1,st_ctime_ns=1)


class FakePath:
    def __init__(self,name,metadata=None,existing=False):self.name=name;self.metadata=metadata;self.existing=existing
    def __truediv__(self,name):return FakePath(self.name+'/'+name,self.metadata,self.existing)
    def resolve(self,**unused):return self
    def lstat(self):
        if not self.existing:raise FileNotFoundError()
        return self.metadata


class StagingTests(unittest.TestCase):
    def test_prepare_only_creates_three_root_private_directories(self):
        path=FakePath('synthetic-new-staging')
        with patch.object(stage,'guard') as guard,patch.object(stage,'STAGING',path),\
             patch.object(stage,'root_directory') as metadata,patch.object(stage.os,'mkdir') as mkdir,\
             patch.object(stage.os,'umask',return_value=0o22),\
             patch.object(stage.os,'chown') as chown,patch.object(stage.os,'open') as opening:
            value=stage.prepare()
        guard.assert_called_once();self.assertEqual(mkdir.call_count,3)
        self.assertTrue(all(call.args[1]==0o700 for call in mkdir.call_args_list))
        self.assertEqual(metadata.call_count,3);chown.assert_not_called();opening.assert_not_called()
        self.assertEqual(value['input_files_read'],0);self.assertEqual(value['files_uploaded'],0)

    def test_existing_path_refuses_before_any_creation_or_ownership_change(self):
        path=FakePath('synthetic-existing',info(),True)
        with patch.object(stage,'guard'),patch.object(stage,'STAGING',path),\
             patch.object(stage.os,'mkdir') as mkdir,patch.object(stage.os,'chown') as chown:
            with self.assertRaises(stage.Refused):stage.prepare()
        mkdir.assert_not_called();chown.assert_not_called()

    def test_input_body_is_never_read_by_sealing_open_copy(self):
        metadata=info(size=104984576);path=FakePath('synthetic-originals',metadata,True)
        with patch.object(stage.os,'open',return_value=7),patch.object(stage.os,'fstat',return_value=metadata),\
             patch.object(stage.os,'read',side_effect=AssertionError('body_read')) as read,\
             patch.object(stage.os,'close') as close:
            fd,snapshot=stage.open_copy(path,size=104984576)
        self.assertEqual(fd,7);read.assert_not_called();close.assert_not_called()
        self.assertEqual(snapshot,stage.identity(metadata))

    def test_known_public_hash_or_manifest_mismatch_closes_fd(self):
        metadata=info();path=FakePath('synthetic-public',metadata,True)
        with patch.object(stage.os,'open',return_value=7),patch.object(stage.os,'fstat',return_value=metadata),\
             patch.object(stage.os,'read',return_value=b'x'),patch.object(stage.os,'close') as close:
            with self.assertRaises(stage.Refused):stage.open_copy(path,digest='0'*64)
        close.assert_called_once_with(7)

    def test_wrong_size_root_uid_or_multiple_links_refuses_before_read(self):
        for change in ({'st_size':2},{'st_uid':10001},{'st_nlink':2}):
            metadata=info();metadata.__dict__.update(change);path=FakePath('synthetic-copy',metadata,True)
            with patch.object(stage.os,'open',return_value=7),patch.object(stage.os,'fstat',return_value=metadata),\
                 patch.object(stage.os,'read') as read,patch.object(stage.os,'close') as close:
                with self.subTest(change=change),self.assertRaises(stage.Refused):stage.open_copy(path,size=1)
                read.assert_not_called();close.assert_called_once_with(7)

    def test_seal_hashes_only_public_code_and507byte_manifest(self):
        opened=[];files={};directories={path:info(mode=stat.S_IFDIR|0o700) for path in (
            stage.STAGING,stage.STAGING/'code',stage.STAGING/'input')}
        def iterdir(path):
            names={'code','input'} if path==stage.STAGING else stage.CODE if path.name=='code' else stage.SIZES
            return iter(path/name for name in names)
        def open_copy(path,**kwargs):
            opened.append((path,kwargs));fd=len(opened);files[fd]=info(size=kwargs.get('size',1))
            return fd,stage.identity(files[fd])
        def fchown(fd,uid,gid):files[fd].st_uid=uid;files[fd].st_gid=gid
        def fchmod(fd,mode):files[fd].st_mode=stat.S_IFREG|mode
        def chown(path,uid,gid,**unused):directories[path].st_uid=uid;directories[path].st_gid=gid
        def chmod(path,mode,**unused):directories[path].st_mode=stat.S_IFDIR|mode
        with ExitStack() as stack:
            for name,replacement in {'guard':Mock(),'root_directory':Mock(return_value=(1,2)),
                                     'open_copy':open_copy}.items():
                stack.enter_context(patch.object(stage,name,replacement))
            stack.enter_context(patch.object(Path,'iterdir',iterdir))
            stack.enter_context(patch.object(Path,'lstat',lambda path:directories[path]))
            for name,replacement in {'fstat':lambda fd:files[fd],'fchown':fchown,'fchmod':fchmod,
                                     'chown':chown,'chmod':chmod,'close':Mock()}.items():
                stack.enter_context(patch.object(stage.os,name,replacement))
            result=stage.seal()
        self.assertEqual(len(opened),8)
        input_calls=[(path.name,kwargs) for path,kwargs in opened if path.parent.name=='input']
        self.assertEqual({name:kwargs['size'] for name,kwargs in input_calls},stage.SIZES)
        self.assertEqual({name:kwargs['digest'] for name,kwargs in input_calls if kwargs['digest'] is not None},
                         {'INPUT-MANIFEST.json':stage.MANIFEST})
        self.assertTrue(all(files[fd].st_uid==10001 for fd in files))
        self.assertEqual(stat.S_IMODE(directories[stage.STAGING].st_mode),0o700)
        self.assertEqual(stat.S_IMODE(directories[stage.STAGING/'input'].st_mode),0o555)
        self.assertFalse(result['existing_app_changed']);self.assertFalse(result['child_started'])

    def test_unexpected_file_refuses_before_open_or_chown(self):
        def iterdir(path):return iter((path/'code',path/'input',path/'unexpected'))
        with patch.object(stage,'guard'),patch.object(stage,'root_directory',return_value=(1,2)),\
             patch.object(Path,'iterdir',iterdir),patch.object(stage,'open_copy') as opening,\
             patch.object(stage.os,'fchown') as chown:
            with self.assertRaises(stage.Refused):stage.seal()
        opening.assert_not_called();chown.assert_not_called()


if __name__=='__main__':unittest.main()
