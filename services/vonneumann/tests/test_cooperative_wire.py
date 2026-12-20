"""Exact legacy-oracle and real-work cooperation checks; no network or database.

The read/number reference below is frozen from released82b34f4, not a second
implementation of the new generators. Wire comparison additionally uses the
standard-library canonical encoder and the unchanged command protocol rules.
"""
from __future__ import annotations

import asyncio
from contextlib import ExitStack
from decimal import Decimal
import hashlib
import json
import math
import random
import re
import struct
import types
import unittest
from unittest.mock import patch

from tests.security_support import deny_network
with deny_network():
    from vonneumann.core.cooperative_work import run_sync,run_async
    from vonneumann.market import provider_acquisition_v3 as a
    from vonneumann.research import numeric_wire as n
    from tests.test_provider_acquisition_v3 import binding,price,clock

AcquisitionError=a.AcquisitionError
def require(condition):
    if not condition:raise AcquisitionError()

def canonical(value):
    try:return json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf-8')
    except (TypeError,ValueError,UnicodeError,RecursionError):raise AcquisitionError() from None

def legacy_read_json(raw, maximum, *, numeric=False, exact=False):
    """Pre-bound nesting, exact numeric lexemes and duplicate/object/node limits."""
    require(type(raw) is bytes and 0 < len(raw) <= maximum)
    def number(token, integral=False):
        require(numeric and len(token) <= 128)
        parts = re.split('[eE]', token, maxsplit=1)
        require(sum(char.isdigit() for char in parts[0]) <= 80)
        if len(parts) == 2: require(-80 <= int(parts[1]) <= 80)
        require(token != '-0')
        result = int(token) if integral else Decimal(token)
        require(type(result) is int or result.is_finite())
        return result
    def pairs(items):
        require(len(items) <= 1024); result = {}
        for key, value in items:
            require(key not in result); result[key] = value
        return result
    def constant(_): raise AcquisitionError()
    try:
        text = raw.decode('utf-8', errors='strict'); require(not text.startswith('\ufeff'))
        depth, quoted, escaped = 0, False, False
        for char in text:
            if quoted:
                if escaped: escaped = False
                elif char == '\\': escaped = True
                elif char == '"': quoted = False
            elif char == '"': quoted = True
            elif char in '[{':
                depth += 1; require(depth <= 32)
            elif char in ']}':
                depth -= 1; require(depth >= 0)
        result = json.loads(text, object_pairs_hook=pairs,
            parse_int=lambda token: number(token, True), parse_float=number, parse_constant=constant)
        stack, visits = [result], 0
        while stack:
            item = stack.pop(); visits += 1; require(visits <= 200000)
            if type(item) is dict: stack.extend(item.keys()); stack.extend(item.values())
            elif type(item) is list: require(len(item) <= 5000); stack.extend(item)
            elif type(item) is str:
                require('\x00' not in item and not any(0xd800 <= ord(char) <= 0xdfff for char in item))
            else: require(item is None or type(item) in (bool, int, Decimal))
        if exact: require(canonical(result) == raw)
        return result
    except AcquisitionError: raise
    except (ValueError, TypeError, UnicodeError, OverflowError, RecursionError): raise AcquisitionError() from None

_LEGACY_NUMERIC_SOURCE='"""Canonical research JSON numbers, safe through JavaScript JSON round trips.\n\nDecoding returns bounded primitive evidence only, never a runtime or authority.\nEvery integer/finite binary64 value is tagged; untagged JSON numbers are refused.\n"""\nimport json\nimport math\nimport re\n\nfrom ..db.command_protocol import CommandValidationError, canonical_json\n\nMAX_BYTES = 262144\nMAX_NODES = 20000\nMAX_DEPTH = 64\nTAGS = {\'$integer\', \'$float64\'}\n\n\ndef _fail(message):\n    raise CommandValidationError(message)\n\n\ndef _walk(value, *, decode):\n    visits, budget, active = [0], [0], set()\n\n    def visit(item, depth=0):\n        visits[0] += 1\n        budget[0] += 4\n        if visits[0] > MAX_NODES or depth > MAX_DEPTH or budget[0] > MAX_BYTES:\n            _fail(\'Numeric evidence exceeds structural capacity\')\n        kind = type(item)\n        if kind is str:\n            if len(item) > 16384 or len(item.encode(\'utf-8\')) > 16384 or \'\\x00\' in item:\n                _fail(\'Numeric evidence string exceeds capacity\')\n            budget[0] += len(item.encode(\'utf-8\'))\n            if budget[0] > MAX_BYTES:\n                _fail(\'Numeric evidence exceeds byte traversal capacity\')\n            return item\n        if item is None or kind is bool:\n            return item\n        if kind is int:\n            if decode or item.bit_length() > 256:\n                _fail(\'Untagged or oversized integer\')\n            return {\'$integer\': str(item)}\n        if kind is float:\n            if decode or not math.isfinite(item):\n                _fail(\'Untagged or nonfinite float\')\n            return {\'$float64\': item.hex()}\n        if kind not in (dict, list) or len(item) > 4096 or id(item) in active:\n            _fail(\'Numeric evidence requires bounded acyclic exact JSON\')\n        active.add(id(item))\n        try:\n            if kind is list:\n                return [visit(child, depth + 1) for child in item]\n            if any(type(key) is not str for key in item):\n                _fail(\'Numeric evidence keys must be strings\')\n            if TAGS.intersection(item):\n                if not decode or len(item) != 1:\n                    _fail(\'Reserved numeric tag collision\')\n                key, text = next(iter(item.items()))\n                if type(text) is not str or len(text) > 100:\n                    _fail(\'Invalid numeric tag\')\n                if key == \'$integer\':\n                    if not re.fullmatch(r\'0|-?[1-9][0-9]*\', text):\n                        _fail(\'Noncanonical integer tag\')\n                    number = int(text)\n                    if number.bit_length() > 256:\n                        _fail(\'Integer tag exceeds capacity\')\n                    return number\n                try:\n                    number = float.fromhex(text)\n                except ValueError:\n                    _fail(\'Invalid binary64 tag\')\n                if not math.isfinite(number) or number.hex() != text:\n                    _fail(\'Noncanonical binary64 tag\')\n                return number\n            result = {}\n            for key, child in item.items():\n                visit(key, depth + 1)\n                result[key] = visit(child, depth + 1)\n            return result\n        finally:\n            active.remove(id(item))\n\n    try:\n        return visit(value)\n    except (UnicodeError, RecursionError, OverflowError):\n        _fail(\'Invalid numeric evidence\')\n\n\ndef encode(value, *, maximum=MAX_BYTES):\n    wire = canonical_json(_walk(value, decode=False))\n    if len(wire) > maximum:\n        _fail(\'Numeric wire exceeds capacity\')\n    return wire\n\n\ndef decode(wire, *, maximum=MAX_BYTES):\n    if type(wire) is not bytes or len(wire) > maximum:\n        _fail(\'Numeric wire exceeds capacity\')\n\n    def pairs(items):\n        result = {}\n        for key, value in items:\n            if key in result:\n                _fail(\'Duplicate numeric evidence key\')\n            result[key] = value\n        return result\n\n    try:\n        tagged = json.loads(wire, object_pairs_hook=pairs)\n        if canonical_json(tagged) != wire:\n            _fail(\'Noncanonical numeric wire\')\n        result = _walk(tagged, decode=True)\n        if encode(result, maximum=maximum) != wire:\n            _fail(\'Numeric evidence round trip differs\')\n        return result\n    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):\n        _fail(\'Invalid numeric wire\')\n'
_LEGACY_NUMERIC_SHA256='2c26477e4c4fa1910319605981a64b82e7d0b67c1cbe69a92c492374aed05015'
legacy_n=types.ModuleType('vonneumann.research._cooperative_legacy_numeric')
legacy_n.__package__='vonneumann.research'
assert hashlib.sha256(_LEGACY_NUMERIC_SOURCE.encode()).hexdigest()==_LEGACY_NUMERIC_SHA256
exec(compile(_LEGACY_NUMERIC_SOURCE,'released82b34f4-numeric','exec'),legacy_n.__dict__)


def outcome(call):
    try:return ('ok',call())
    except Exception as error:return ('error',type(error),str(error))


class CooperativeWireTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.guard=deny_network();self.guard.__enter__()
        self.addCleanup(self.guard.__exit__,None,None,None)

    def test_canonical_matches_stdlib_unicode_escapes_scalars_order_and_subclasses(self):
        class Int(int):pass
        class Float(float):pass
        class Str(str):
            def __getitem__(self,index):return 'overridden'
            def __len__(self):return 2
        class Dict(dict):
            def items(self):return [('custom',4)]
        class List(list):pass
        values=[None,True,False,0,-1,2**256-1,-0.0,1e-300,1e300,
            '', '"/\\\b\f\n\r\t'+''.join(chr(i) for i in range(32)),
            'a'*4095+'😀'+'é'*4097, {'é':'😀','a':[None,True,4,-0.0]},
            (1,'two'),{2:'two',1:'one'},{None:True},{False:False},{1.5:'fraction'},
            Dict(),Dict(a=1),List([Int(4),Float(2.5),Str('underlying')])]
        for value in values:
            with self.subTest(kind=type(value).__name__):
                expected=canonical(value)
                self.assertEqual(a.canonical(value),expected)
                self.assertEqual(run_sync(a.canonical_steps(value)),expected)
        self.assertEqual(a.POLICY_SHA256,'912fd28c718311f9b6f72cf0327a7c6b5f4ec7cc4033744d3306064ed869ac89')

    def test_canonical_rejects_same_unsupported_cycles_nonfinite_and_surrogates(self):
        cycle=[];cycle.append(cycle)
        values=[Decimal('1.0'),{object():1},{1:0,'a':1},float('inf'),float('nan'),
            '\ud800',{'a':'\udfff'},cycle,object()]
        for value in values:
            with self.subTest(kind=type(value).__name__):
                self.assertEqual(outcome(lambda:canonical(value)),outcome(lambda:a.canonical(value)))

    def test_read_json_exact_numeric_duplicate_unicode_and_invalid_differential(self):
        good=[b'null',b'true',b'false',b'[]',b'{}',b'{"a":"x","b":[null,true]}',
            canonical({'text':'a'*4095+'😀'+'\\'*4096+'"[]{}','z':'é'}),
            b'{"n":12345678901234567890,"d":1.2300e-12}',b'[-0.0,1e80,1e-80]']
        bad=[b'',b'\xff',b'\xef\xbb\xbf{}',br'{"a":null,"\u0061":false}',
            b'{"n":-0}',b'[NaN]',b'[Infinity]',b'1e81',b'1e-81',b'1'*81,
            br'"\ud800"',br'"\u0000"',b'{"x":true} ',b'[}',b'"unterminated']
        for raw in good+bad:
            for numeric in (False,True):
                for exact in (False,True):
                    expected=outcome(lambda:legacy_read_json(raw,max(1,len(raw)),numeric=numeric,exact=exact))
                    actual=outcome(lambda:run_sync(a.read_json_steps(raw,max(1,len(raw)),numeric=numeric,exact=exact)))
                    with self.subTest(bytes=len(raw),numeric=numeric,exact=exact):self.assertEqual(actual,expected)
        value=a.read_json(b'[1,1.25,true]',32,numeric=True)
        self.assertIs(type(value[0]),int);self.assertIs(type(value[1]),Decimal);self.assertIs(type(value[2]),bool)

    def test_read_json_depth_object_array_and_byte_boundaries(self):
        raw=b'['*32+b'null'+b']'*32
        self.assertEqual(a.read_json(raw,len(raw)),legacy_read_json(raw,len(raw)))
        for wire,maximum in ((b'['+raw+b']',len(raw)+2),(b'true',3),(b'true',0)):
            self.assertEqual(outcome(lambda:a.read_json(wire,maximum)),outcome(lambda:legacy_read_json(wire,maximum)))
        for value in ([None]*5000,[None]*5001,{str(i):None for i in range(1024)},{str(i):None for i in range(1025)}):
            wire=canonical(value)
            self.assertEqual(outcome(lambda:a.read_json(wire,len(wire))),outcome(lambda:legacy_read_json(wire,len(wire))))

    def test_read_json_exact_node_limit_and_one_over_preserved(self):
        value=[[None]*4999 for _ in range(40)]
        value[-1].pop() #1root+40lists+199959leaves=200000
        wire=canonical(value)
        self.assertEqual(len(a.read_json(wire,len(wire))[-1]),4998)
        value[-1].append(None);wire=canonical(value)
        self.assertEqual(outcome(lambda:a.read_json(wire,len(wire))),outcome(lambda:legacy_read_json(wire,len(wire))))
        self.assertEqual(outcome(lambda:a.read_json(wire,len(wire)))[0],'error')

    def test_numeric_encode_decode_matches_frozen_values_and_float_bits(self):
        values=[None,True,False,0,2**256-1,-(2**256-1),0.0,-0.0,0.1,
            float.fromhex('0x1.fffffffffffffp+1023'),float.fromhex('0x0.0000000000001p-1022'),
            {'é':'emoji😀','values':[1,2.5,True,None],'escaped':'"/\\\n'}]
        rng=random.Random(1926)
        while len(values)<150:
            item=struct.unpack('>d',rng.getrandbits(64).to_bytes(8,'big'))[0]
            if math.isfinite(item):values.append(item)
        for value in values:
            wire=legacy_n.encode(value)
            self.assertEqual(n.encode(value),wire);self.assertEqual(run_sync(n.encode_steps(value)),wire)
            current=run_sync(n.decode_steps(wire));old=legacy_n.decode(wire)
            self.assertEqual(current,old);self.assertIs(type(current),type(old))
            if type(value) is float:self.assertEqual(struct.pack('>d',current),struct.pack('>d',old))

    def test_numeric_invalid_inputs_limits_and_error_messages_unchanged(self):
        cycle=[];cycle.append(cycle)
        values=[{'$integer':'1'}, {'$float64':'0x0.0p+0'},2**256,-2**256,float('nan'),float('inf'),
            {'k':object()},(1,),{'a':cycle},{1:False},'x'*16385,'é'*8193,'\ud800',
            [None]*4097,[[None]*4096]*5,['x'*16000]*17]
        for value in values:
            with self.subTest(kind=type(value).__name__):
                self.assertEqual(outcome(lambda:n.encode(value)),outcome(lambda:legacy_n.encode(value)))
        value=None
        for _ in range(64):value=[value]
        self.assertEqual(n.encode(value),legacy_n.encode(value))
        for value in ([value],['x'*16384],['é'*8192]):
            self.assertEqual(outcome(lambda:n.encode(value)),outcome(lambda:legacy_n.encode(value)))
        for wire in (b'{"a":true,"a":false}',br'{"a":true,"\u0061":false}',b' null',b'null ',
            b'{"$integer":"01"}',b'{"$integer":"-0"}',b'{"$integer":"1","x":false}',
            b'{"$integer":"'+str(2**256).encode()+b'"}',b'1',b'1.0',b'NaN',br'"\ud800"',
            b'{"$float64":"0x1p+0"}',b'{"$float64":"nan"}',b'\xff',b''):
            self.assertEqual(outcome(lambda:n.decode(wire)),outcome(lambda:legacy_n.decode(wire)))
        nested=1
        for _ in range(64):nested=[nested]
        self.assertEqual(outcome(lambda:n.encode(nested)),outcome(lambda:legacy_n.encode(nested)))
        wire=n.encode({'x':3})
        for maximum in (len(wire),len(wire)-1,0):
            self.assertEqual(outcome(lambda:n.decode(wire,maximum=maximum)),outcome(lambda:legacy_n.decode(wire,maximum=maximum)))
            self.assertEqual(outcome(lambda:n.encode({'x':3},maximum=maximum)),outcome(lambda:legacy_n.encode({'x':3},maximum=maximum)))

    async def test_real_character_proof_yields_before_atomic_parse_and_completion(self):
        text=('é😀"\\'*100000);raw=canonical(text);observed=[];done=False
        loads=json.loads
        async def heartbeat():
            while not done:
                observed.append(parse.call_count);await asyncio.sleep(0)
        with patch.object(a.json,'loads',wraps=loads) as parse:
            pulse=asyncio.create_task(heartbeat())
            result=await run_async(a.read_json_steps(raw,len(raw)));done=True;await pulse
            self.assertEqual(parse.call_count,1)
        self.assertEqual(result,text)
        # The depth/quoted/escaped proof advances through real4096-character
        # chunks before the unchanged bounded C parser is invoked.
        self.assertGreater(sum(count==0 for count in observed),20)
        self.assertIn(1,observed)

    async def test_cancel_during_real_character_proof_closes_all_steps(self):
        raw=canonical({'long':'x'*1000000})
        work=a.read_json_steps(raw,len(raw));loads=json.loads
        with patch.object(a.json,'loads',wraps=loads) as parse:
            task=asyncio.create_task(run_async(work));await asyncio.sleep(0)
            parse.assert_not_called()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):await task
        self.assertIsNone(work.gi_frame)
        self.assertEqual(a.read_json(raw,len(raw)),{'long':'x'*1000000})

    async def test_numeric_walk_yields_during_real_transform_before_emission(self):
        ticks=[];done=False
        class AtEmission(Exception):pass
        def emission(value):
            if False:yield None
            self.assertEqual(value[-1],{'v':{'$integer':'1999'}})
            raise AtEmission()
        async def heartbeat():
            while not done:ticks.append(True);await asyncio.sleep(0)
        pulse=asyncio.create_task(heartbeat())
        with patch.object(n,'_canonical_json_steps',side_effect=emission):
            with self.assertRaises(AtEmission):await run_async(n.encode_steps([{'v':i} for i in range(2000)]))
        done=True;await pulse
        self.assertGreater(len(ticks),20)

    async def test_numeric_cancellation_leaves_input_plain_and_reusable(self):
        value=[{'v':i} for i in range(2000)]
        work=n.encode_steps(value);task=asyncio.create_task(run_async(work))
        await asyncio.sleep(0);task.cancel()
        with self.assertRaises(asyncio.CancelledError):await task
        self.assertIsNone(work.gi_frame)
        self.assertEqual(value[0],{'v':0});self.assertEqual(value[-1],{'v':1999})
        self.assertEqual(n.encode(value),legacy_n.encode(value))

    async def test_late_iteration_failures_keep_fixed_original_error_translation(self):
        raw=b'{"long":"'+b'x'*20000+br'","bad":"\ud800"}'
        with self.assertRaises(a.AcquisitionError) as caught:
            await run_async(a.read_json_steps(raw,len(raw)))
        self.assertEqual(str(caught.exception),'Forward acquisition evidence is invalid or unsupported')
        wire=b'['+b','.join([b'{"$integer":"1"}']*1000+[b'{"$integer":"01"}'])+b']'
        expected=outcome(lambda:legacy_n.decode(wire))
        try:await run_async(n.decode_steps(wire))
        except Exception as error:actual=('error',type(error),str(error))
        else:self.fail('noncanonical numeric tag was accepted')
        self.assertEqual(actual,expected)

    async def test_same_cumulative_check_refuses_midwork_and_after_completion(self):
        class BudgetExpired(Exception):pass
        calls=[];work=a.read_json_steps(canonical({'large':'x'*50000}),60000,exact=True)
        def check():
            calls.append(True)
            if len(calls)==9:raise BudgetExpired()
        with self.assertRaises(BudgetExpired):await run_async(work,check=check)
        self.assertIsNone(work.gi_frame);self.assertEqual(len(calls),9)
        work=a.canonical_steps(None);calls=[]
        def after():
            calls.append(True)
            if len(calls)==2:raise BudgetExpired()
        with self.assertRaises(BudgetExpired):await run_async(work,check=after)
        self.assertEqual(len(calls),2)

    async def test_capsule_age_and_request_paths_compose_exact_shared_steps(self):
        capsule=price();expected=binding()
        decoded=await run_async(a.decode_capsule_steps(capsule.wire,expected))
        self.assertIs(type(decoded),a.AcquisitionCapsule)
        self.assertEqual(decoded.wire,capsule.wire);self.assertEqual(decoded.raw_body,capsule.raw_body)
        self.assertEqual(await run_async(decoded.to_dict_steps()),capsule.to_dict())
        age=await run_async(a.assess_record_age_steps(capsule,expected,clock()))
        self.assertEqual(age._wire,a.assess_record_age(capsule,expected,clock())._wire)
        self.assertEqual(await run_async(a.sha256_steps(capsule.wire)),capsule.sha256)
        self.assertFalse(decoded.native_admission or decoded.provider_authenticated or decoded.hosted_activation)
        bad=capsule.wire+b' '
        with self.assertRaises(a.AcquisitionError):await run_async(a.decode_capsule_steps(bad,expected))
        request=await run_async(a.public_request_steps('solana-rpc',rpc_method='getBlockTime',rpc_id=3,slot=9))
        self.assertEqual(await run_async(a.request_fields_steps(request,'solana-rpc')),a.request_fields(request,'solana-rpc'))


if __name__=='__main__':unittest.main()
