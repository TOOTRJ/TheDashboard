"""Canonical research JSON numbers, safe through JavaScript JSON round trips.

Decoding returns bounded primitive evidence only, never a runtime or authority.
Every integer/finite binary64 value is tagged; untagged JSON numbers are refused.
"""
import json
import math
import re

from ..db.command_protocol import CommandValidationError, canonical_json, MAX_JSON_DEPTH
from ..core.cooperative_work import run_sync
from ..market import provider_acquisition_v3 as acquisition

MAX_BYTES = 262144
MAX_NODES = 20000
MAX_DEPTH = 64
TAGS = {'$integer', '$float64'}


def _fail(message):
    raise CommandValidationError(message)


def _walk_steps(value, *, decode):
    visits, budget, active = [0], [0], set()

    def visit(item, depth=0):
        visits[0] += 1
        if visits[0]%64==0:yield None
        budget[0] += 4
        if visits[0] > MAX_NODES or depth > MAX_DEPTH or budget[0] > MAX_BYTES:
            _fail('Numeric evidence exceeds structural capacity')
        kind = type(item)
        if kind is str:
            if len(item) > 16384 or len(item.encode('utf-8')) > 16384 or '\x00' in item:
                _fail('Numeric evidence string exceeds capacity')
            budget[0] += len(item.encode('utf-8'))
            if budget[0] > MAX_BYTES:
                _fail('Numeric evidence exceeds byte traversal capacity')
            return item
        if item is None or kind is bool:
            return item
        if kind is int:
            if decode or item.bit_length() > 256:
                _fail('Untagged or oversized integer')
            return {'$integer': str(item)}
        if kind is float:
            if decode or not math.isfinite(item):
                _fail('Untagged or nonfinite float')
            return {'$float64': item.hex()}
        if kind not in (dict, list) or len(item) > 4096 or id(item) in active:
            _fail('Numeric evidence requires bounded acyclic exact JSON')
        active.add(id(item))
        try:
            if kind is list:
                result=[]
                for child in item:result.append((yield from visit(child,depth+1)))
                return result
            if any(type(key) is not str for key in item):
                _fail('Numeric evidence keys must be strings')
            if TAGS.intersection(item):
                if not decode or len(item) != 1:
                    _fail('Reserved numeric tag collision')
                key, text = next(iter(item.items()))
                if type(text) is not str or len(text) > 100:
                    _fail('Invalid numeric tag')
                if key == '$integer':
                    if not re.fullmatch(r'0|-?[1-9][0-9]*', text):
                        _fail('Noncanonical integer tag')
                    number = int(text)
                    if number.bit_length() > 256:
                        _fail('Integer tag exceeds capacity')
                    return number
                try:
                    number = float.fromhex(text)
                except ValueError:
                    _fail('Invalid binary64 tag')
                if not math.isfinite(number) or number.hex() != text:
                    _fail('Noncanonical binary64 tag')
                return number
            result = {}
            for key, child in item.items():
                yield from visit(key, depth + 1)
                result[key] = yield from visit(child, depth + 1)
            return result
        finally:
            active.remove(id(item))

    try:
        return (yield from visit(value))
    except (UnicodeError, RecursionError, OverflowError):
        _fail('Invalid numeric evidence')


def _walk(value, *, decode):
    return run_sync(_walk_steps(value,decode=decode))


def _canonical_json_steps(value):
    # Preserve the exact command-protocol snapshot rules and messages; numeric
    # tags add a level, so the protocol depth check remains independently needed.
    visits=[0]
    def snapshot(item,depth=0,ancestors=frozenset()):
        visits[0]+=1
        if visits[0]%64==0:yield None
        if depth>MAX_JSON_DEPTH:
            _fail('JSON nesting exceeds the protocol limit')
        if item is None or type(item) in (bool,int):return item
        if type(item) is str:
            if '\x00' in item:_fail('JSON strings cannot contain a NUL character')
            try:item.encode('utf-8')
            except UnicodeEncodeError:_fail('JSON strings must contain valid Unicode')
            return item
        if type(item) not in (dict,list):
            _fail('JSON values must be exact strings, integers, booleans, null, objects or lists; floats are unsupported')
        if id(item) in ancestors:_fail('JSON values cannot contain cycles')
        following=ancestors|{id(item)}
        if type(item) is list:
            copied=[]
            for child in item:copied.append((yield from snapshot(child,depth+1,following)))
            return copied
        copied={}
        for key,child in item.items():
            if type(key) is not str:_fail('JSON object keys must be strings')
            yield from snapshot(key,depth+1)
            copied[key]=yield from snapshot(child,depth+1,following)
        return copied
    copied=yield from snapshot(value)
    try:return (yield from acquisition.canonical_steps(copied))
    except acquisition.AcquisitionError:
        _fail('JSON cannot be represented within the protocol limits')


def encode_steps(value, *, maximum=MAX_BYTES):
    wire = yield from _canonical_json_steps((yield from _walk_steps(value, decode=False)))
    if len(wire) > maximum:
        _fail('Numeric wire exceeds capacity')
    return wire


def encode(value, *, maximum=MAX_BYTES):
    return run_sync(encode_steps(value,maximum=maximum))


def decode_steps(wire, *, maximum=MAX_BYTES):
    if type(wire) is not bytes or len(wire) > maximum:
        _fail('Numeric wire exceeds capacity')

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                _fail('Duplicate numeric evidence key')
            result[key] = value
        return result

    try:
        # The byte envelope is unchanged. Standard-library parsing remains an
        # atomic bounded operation; tree proof and exact emission yield below.
        tagged = json.loads(wire, object_pairs_hook=pairs)
        if (yield from _canonical_json_steps(tagged)) != wire:
            _fail('Noncanonical numeric wire')
        result = yield from _walk_steps(tagged, decode=True)
        if (yield from encode_steps(result, maximum=maximum)) != wire:
            _fail('Numeric evidence round trip differs')
        return result
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        _fail('Invalid numeric wire')


def decode(wire, *, maximum=MAX_BYTES):
    return run_sync(decode_steps(wire,maximum=maximum))
