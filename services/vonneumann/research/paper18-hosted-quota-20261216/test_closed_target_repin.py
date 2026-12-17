"""Exact public-source target delta and command decoding; never execute payload."""
import ast
import base64
import hashlib
from pathlib import Path
import shlex
import unittest
import zlib

HERE=Path(__file__).resolve().parent
BASE_COMMIT='78f53fc032d2235f40ad88e8c8d3af5508e128b4'
OLD='60748965-98e6-45c2-80b0-d87f3718b8ba'
NEW='6de5c84c-e346-4fd8-bbc4-9cb766cc166e'
ORIGINAL={'hosted_operator.py':'aad088c26ff1b06681e66eb1d9c2f6e7a1e6a7789db07ecb064acfbcb8e7c298',
          'hosted_staging.py':'e36075688bad915d3d7193736958a8680afb7e4caa1fb180253b3a877b58edeb'}


class ClosedTargetRepin(unittest.TestCase):
    def test_only_one_literal_target_change_against_verified_git78_blobs(self):
        # Root/independent preparation verified these immutable Git78 blob
        # hashes. Reversing the ONE new literal must reproduce each exact blob,
        # so every other byte is protected without requiring Git history in CI.
        self.assertEqual(len(BASE_COMMIT),40)
        for name,digest in ORIGINAL.items():
            raw=(HERE/name).read_bytes()
            with self.subTest(file=name):
                self.assertEqual(raw.count(NEW.encode()),1)
                self.assertNotIn(OLD.encode(),raw)
                self.assertEqual(hashlib.sha256(raw.replace(NEW.encode(),OLD.encode())).hexdigest(),digest)

    def test_executed_and_frozen_sources_remain_byte_exact(self):
        for name,digest in {
                'closed_cutover.py':'f073579a041f18cc0b5427568204b2cf743ecd59a1402553fb300d28dfb0a943',
                'trial_hosted.py':'7519dfb4226c5666b5a09e20bc3f66acb4abcb05e00768e2e5b2574ed11d39f5',
                'adapter.py':'905eb5137b79c34db558ceb5e4757bb87174e5f2b009e3de012be7716d13d5d0',
                'runtime-manifest.json':'8156895121d63c140e457b6b2b640522ad29cd9959a097416d7030093c2efbb8'}.items():
            self.assertEqual(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),digest)

    def test_bounded_public_prepare_command_decodes_only_current_reviewed_helper(self):
        raw=(HERE/'STAGING-PREPARE-COMMAND.txt').read_bytes()
        self.assertLessEqual(len(raw),16384)
        args=shlex.split(raw.decode())
        self.assertEqual(args[:4],['/usr/local/bin/python','-I','-B','-c'])
        self.assertEqual(len(args),5)
        tree=ast.parse(args[4]);values={}
        for node in tree.body:
            if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
                if node.targets[0].id in {'PAYLOAD','EXPECTED_SOURCE_SHA256','EXPECTED_SOURCE_BYTES','MAX_SOURCE_BYTES'}:
                    values[node.targets[0].id]=ast.literal_eval(node.value)
        compressed=base64.b64decode(values['PAYLOAD'],validate=True);decoder=zlib.decompressobj()
        source=decoder.decompress(compressed,values['MAX_SOURCE_BYTES']+1)
        self.assertTrue(decoder.eof);self.assertFalse(decoder.unused_data or decoder.unconsumed_tail)
        self.assertEqual(source,(HERE/'hosted_staging.py').read_bytes())
        self.assertEqual(len(source),values['EXPECTED_SOURCE_BYTES'])
        self.assertEqual(hashlib.sha256(source).hexdigest(),values['EXPECTED_SOURCE_SHA256'])
        argv=next(node.value for node in tree.body if isinstance(node,ast.Assign)
                  and any(isinstance(target,ast.Attribute) and target.attr=='argv' for target in node.targets))
        self.assertEqual(ast.literal_eval(argv),['hosted_staging.py','prepare'])
        self.assertTrue(any(isinstance(node,ast.Raise) for node in ast.walk(tree)))
        self.assertFalse(any(isinstance(node,ast.Assert) for node in ast.walk(tree)))


if __name__=='__main__':unittest.main()
