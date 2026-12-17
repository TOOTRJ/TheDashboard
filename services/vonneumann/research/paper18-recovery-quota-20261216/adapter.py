"""Bounded forensic input reader for ONE expired, already-applied paper run.

No credential, environment, SQL server, native write or model-state import.
The outside manifest seal and fixed public profile authenticate the handoff;
this is not a fresh native authorization or a checkpoint certificate.
"""
from __future__ import annotations

import base64
from collections import Counter
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time
from uuid import UUID

FILES = frozenset({'originals.sqlite3', 'descriptor.json', 'terminal.bin', 'rescue.bin', 'INPUT-MANIFEST.json'})
PAYLOADS = FILES - {'INPUT-MANIFEST.json'}
MAX_INPUT = 128 * 1024 * 1024
MAX_PAGE = 8 * 1024 * 1024
MAX_SECONDS, MAX_PAGES, MAX_ENTRIES = 900, 4096, 1024
NORMAL_LIMIT, RESERVE = 1070596096, 3145728
MAX_WIRE = {'sources': 1048576, 'artifacts': 8388608, 'entries': 524288}
META_FIELDS = {
    'sources': ('sequence', 'packet_id', 'sha256', 'size', 'accepted_at_us', 'receipt_sha256'),
    'artifacts': ('sequence', 'kind', 'sha256', 'size'),
    'entries': ('sequence', 'command_id', 'sha256', 'size', 'accepted_at_us'),
}
PUBLIC_PROFILE = {
    'owner_id': '51406818-2224-4300-91ff-83fe73af40bd',
    'run_id': '730bbbdb-9af1-4e94-a9cd-d3d5c6b6ebc5',
    'rpc_body_sha256': '68b4e05da3ca906562687318578978d167af8c7ba24df6dff1f9c80156e9d60a',
    'sequence': 423,
    'sha256': '0fc9afb3b78331e750f276efe2d90489cba421e0563ae6f94c8cb7b31e02c113',
    'accounted_bytes': 103028955,
    'latest_control_sequence': 10,
    'public_replay_sha256': '652631a56739fec98d17d94484f1817cc3afe7780fcf856cc5edfb9eea109ffa',
    'inventory': {
        'sources': {'rows': 2207, 'raw_bytes': 16018825, 'through_sequence': 4226,
            'original_root': '6a90fba69b1a9c8ac6d6d41b7a379b58c05e58559f7edd9a32bdd41b6e0ffc22'},
        'artifacts': {'rows': 2178, 'raw_bytes': 15583492, 'through_sequence': 4161,
            'original_root': '468d21f97b5e603d42a3b0cc14d7b864fc0d3382cb9f8a31015f163ef24012e6'},
        'entries': {'rows': 423, 'raw_bytes': 68408229, 'through_sequence': 423,
            'original_root': 'd34de730bc0bae27fe71c4b2f9419faa05ef036f63e5cb3e3f568f71a0ab7de9'},
    },
}


class Refused(RuntimeError):
    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def need(value, reason):
    if not value:
        raise Refused(reason)


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True,
                      allow_nan=False).encode('ascii')


def strict_json(raw, maximum):
    need(type(raw) is bytes and 0 < len(raw) <= maximum, 'json_size')
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'json_duplicate')
            result[key] = value
        return result
    def invalid(_):
        raise Refused('json_number')
    try:
        return json.loads(raw, object_pairs_hook=pairs, parse_float=invalid, parse_constant=invalid)
    except Refused:
        raise
    except Exception:
        raise Refused('json_invalid') from None


def fields(value, keys, reason='schema'):
    need(type(value) is dict and set(value) == set(keys), reason)
    return value


def integer(value, minimum=0, maximum=2**63-1):
    need(type(value) is int and minimum <= value <= maximum, 'integer')
    return value


def digest(value):
    need(type(value) is str and re.fullmatch('[a-f0-9]{64}', value) is not None, 'digest')
    return value


def identity(value):
    try:
        need(type(value) is str and str(UUID(value)) == value, 'uuid')
    except ValueError:
        raise Refused('uuid') from None
    return value


def metadata_hash(category, value):
    return sha256(':'.join(str(value[key]) for key in META_FIELDS[category]).encode())


def validate_metadata(category, sequence, value, wire_size):
    fields(value, set(META_FIELDS[category]) | {'wire_sha256', 'metadata_sha256'}, 'metadata_schema')
    need(value['sequence'] == integer(sequence, 1) and type(value['sequence']) is int, 'metadata_sequence')
    need(integer(value['size'], 1, MAX_WIRE[category]) == wire_size, 'metadata_size')
    for key in ('sha256', 'wire_sha256', 'metadata_sha256'):
        digest(value[key])
    if category == 'sources':
        identity(value['packet_id']); integer(value['accepted_at_us'], 1); digest(value['receipt_sha256'])
    elif category == 'entries':
        identity(value['command_id']); integer(value['accepted_at_us'], 1)
    else:
        need(value['kind'] in ('mark', 'history', 'series'), 'artifact_kind')
    need(metadata_hash(category, value) == value['metadata_sha256'], 'metadata_digest')
    if category != 'artifacts':
        need(value['sha256'] == value['wire_sha256'], 'native_wire_digest')
    return value


def _file_identity(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


class ReadOnlyArchive:
    def __init__(self, directory, expected_manifest_sha256, *, started_at=None):
        self.started = time.monotonic() if started_at is None else started_at
        self.calls = Counter(); self.wire_bytes = self.metadata_bytes = self.pages = 0
        self.integrity_file_bytes = 0
        self.mutation_attempts = self.provider_attempts = self.terminal_gets = 0
        self._closed = False; self._db = None; self._files = {}
        self._indexes = {'sources': {}, 'artifacts': {}, 'entries': {}}
        self.directory = Path(directory)
        try:
            self._open(expected_manifest_sha256)
        except BaseException:
            if self._db is not None:
                self._db.close()
            raise

    def check(self):
        need(not self._closed, 'archive_closed')
        need(time.monotonic()-self.started <= MAX_SECONDS, 'read_deadline')
        need(self.wire_bytes+self.metadata_bytes <= MAX_INPUT and self.pages <= MAX_PAGES, 'read_budget')

    def _charge(self, method, *, wire=0, metadata=0):
        self.check(); self.calls[method] += 1; self.pages += 1
        self.wire_bytes += wire; self.metadata_bytes += metadata; self.check()

    def _checked(self, name, maximum):
        path = self.directory/name
        need(path.resolve(strict=True) == path, 'file_path')
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, 'rb') as stream:
            before = os.fstat(stream.fileno())
            need(stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode) == 0o444
                 and before.st_nlink == 1 and before.st_uid == self._owner and before.st_uid != 0
                 and 0 < before.st_size <= maximum, 'file_metadata')
            chunks = bytearray() if name != 'originals.sqlite3' else None
            hashed = hashlib.sha256()
            while True:
                self.check(); chunk = stream.read(1024*1024)
                if not chunk:
                    break
                hashed.update(chunk)
                self.integrity_file_bytes += len(chunk)
                if chunks is not None:
                    chunks.extend(chunk)
            after = os.fstat(stream.fileno())
        need(_file_identity(before) == _file_identity(after)
             == _file_identity(path.stat(follow_symlinks=False)), 'file_changed')
        self._files[name] = _file_identity(before)
        return (None if chunks is None else bytes(chunks)), before.st_size, hashed.hexdigest()

    def _open(self, expected_manifest_sha256):
        digest(expected_manifest_sha256)
        need(self.directory.is_absolute() and self.directory.resolve(strict=True) == self.directory, 'input_path')
        info = self.directory.stat(follow_symlinks=False)
        need(stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o555 and info.st_uid != 0, 'input_directory')
        self._owner = info.st_uid
        need({item.name for item in self.directory.iterdir()} == FILES, 'input_inventory')
        raw, _, hashed = self._checked('INPUT-MANIFEST.json', 16384)
        need(hashed == expected_manifest_sha256, 'manifest_seal')
        manifest = strict_json(raw, 16384)
        fields(manifest, {'format', 'files'}, 'manifest_schema')
        need(manifest['format'] == 'dashboard-paper18-recovery-input-manifest-v1', 'manifest_format')
        fields(manifest['files'], PAYLOADS, 'manifest_files')
        self._manifest = manifest
        self._binary = {}
        maxima = {'originals.sqlite3': MAX_INPUT, 'descriptor.json': 65536,
                  'terminal.bin': 1400000, 'rescue.bin': 524288}
        for name in sorted(PAYLOADS):
            record = fields(manifest['files'][name], {'bytes', 'sha256'}, 'manifest_record')
            integer(record['bytes'], 1, maxima[name]); digest(record['sha256'])
            content, size, hashed = self._checked(name, maxima[name])
            need((size, hashed) == (record['bytes'], record['sha256']), 'payload_seal')
            if content is not None:
                self._binary[name] = content
        self.descriptor = strict_json(self._binary.pop('descriptor.json'), 65536)
        self._descriptor()
        self._terminal()
        uri = (self.directory/'originals.sqlite3').as_uri()+'?mode=ro&immutable=1'
        self._db = sqlite3.connect(uri, uri=True, isolation_level=None)
        self._db.enable_load_extension(False)
        self._db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 9*1024*1024)
        self._db.execute('PRAGMA query_only=ON')
        self._db.execute('PRAGMA trusted_schema=OFF')
        self._schema()
        self._db.set_authorizer(self._authorize_sql)
        self._inventory()
        self.check()

    def _descriptor(self):
        value = fields(self.descriptor, {'format', 'owner_id', 'run_id', 'rpc_body_sha256', 'native_head',
            'closing', 'latest_control', 'archive_read_clock_us', 'inventory', 'provenance'}, 'descriptor_schema')
        need(value['format'] == 'dashboard-paper18-recovery-descriptor-v1', 'descriptor_format')
        self.owner_id = identity(value['owner_id']); self.run_id = identity(value['run_id'])
        need(all(value[key] == PUBLIC_PROFILE[key] for key in ('owner_id', 'run_id', 'rpc_body_sha256')), 'descriptor_scope')
        head = fields(value['native_head'], {'sequence', 'sha256', 'accounted_bytes', 'expires_at_us', 'db_now_us'}, 'head_schema')
        # Five native scalar fields: the clock/expiry remain original, never renewed.
        for key in ('sequence', 'accounted_bytes', 'expires_at_us', 'db_now_us'):
            integer(head[key], 1)
        digest(head['sha256'])
        need(all(head[key] == PUBLIC_PROFILE[key] for key in ('sequence', 'sha256', 'accounted_bytes'))
             and head['sequence'] <= MAX_ENTRIES and head['accounted_bytes'] <= MAX_INPUT
             and head['expires_at_us'] <= head['db_now_us'], 'head_profile')
        closing = fields(value['closing'], {'request_id', 'reason', 'phase', 'frozen_sequence',
            'frozen_sha256', 'bundle_sha256'}, 'closing_schema')
        identity(closing['request_id']); digest(closing['frozen_sha256']); digest(closing['bundle_sha256'])
        need(closing['phase'] == 'applied' and closing['reason'] == 'recovery'
             and type(closing['frozen_sequence']) is int
             and closing['frozen_sequence'] == head['sequence']-1, 'closing_profile')
        control = fields(value['latest_control'], {'sequence', 'request_id', 'action'}, 'control_schema')
        integer(control['sequence'], 1); identity(control['request_id'])
        need(control['action'] == 'stop' and control['sequence'] == PUBLIC_PROFILE['latest_control_sequence']
             and control['request_id'] == closing['request_id'], 'control_action')
        integer(value['archive_read_clock_us'], 1)
        need(value['archive_read_clock_us'] == head['db_now_us'], 'archive_clock')
        fields(value['inventory'], META_FIELDS, 'inventory_schema')
        need(value['inventory'] == PUBLIC_PROFILE['inventory'], 'inventory_profile')
        for category, expected in value['inventory'].items():
            fields(expected, {'rows', 'raw_bytes', 'through_sequence', 'original_root'}, 'inventory_record')
            for key in ('rows', 'raw_bytes', 'through_sequence'):
                integer(expected[key], 1)
            digest(expected['original_root'])
        evidence = fields(value['provenance'], {'public_replay_sha256', 'snapshot_sha256', 'getter_clock_sha256',
            'terminal_source_sha256', 'rescue_source_sha256'}, 'provenance_schema')
        for item in evidence.values():
            digest(item)
        need(evidence['public_replay_sha256'] == PUBLIC_PROFILE['public_replay_sha256'], 'public_evidence')
        need(evidence['terminal_source_sha256'] == sha256(self._binary['terminal.bin'])
             and evidence['rescue_source_sha256'] == sha256(self._binary['rescue.bin']), 'terminal_source_seal')

    def _terminal(self):
        value = strict_json(self._binary['terminal.bin'], 1400000)
        fields(value, {'format', 'owner_id', 'run_id', 'closing_request_id', 'frozen_sequence',
            'frozen_sha256', 'entries'}, 'terminal_schema')
        closing = self.descriptor['closing']
        integer(value['frozen_sequence'])
        need(value['format'] == 'dashboard-paper-terminal-bundle-v1'
             and (value['owner_id'], value['run_id'], value['closing_request_id'], value['frozen_sequence'], value['frozen_sha256'])
             == (self.owner_id, self.run_id, closing['request_id'], closing['frozen_sequence'], closing['frozen_sha256'])
             and sha256(self._binary['terminal.bin']) == closing['bundle_sha256'], 'terminal_binding')
        need(type(value['entries']) is list and len(value['entries']) == 1 and type(value['entries'][0]) is str, 'terminal_entries')
        try:
            original = base64.b64decode(value['entries'][0], validate=True)
        except Exception:
            raise Refused('terminal_encoding') from None
        need(original == self._binary['rescue.bin'] and base64.b64encode(original).decode() == value['entries'][0], 'terminal_rescue')
        row = strict_json(original, 524288)
        need(type(row) is dict and row.get('owner_id') == self.owner_id and row.get('run_id') == self.run_id
             and row.get('sequence') == str(self.descriptor['native_head']['sequence'])
             and row.get('previous_sha256') == closing['frozen_sha256']
             and sha256(original) == self.descriptor['native_head']['sha256'], 'terminal_head')
        self._terminal_id = identity(row['command_id'])

    def _schema(self):
        items = self._db.execute('SELECT type,name,tbl_name FROM sqlite_master ORDER BY type,name').fetchall()
        need({name for kind,name,_ in items if kind == 'table'} == {'original_rows', 'export_state'}, 'sqlite_tables')
        need(all(kind == 'table' or (kind == 'index' and name.startswith('sqlite_autoindex_')
                 and table in ('original_rows', 'export_state')) for kind,name,table in items), 'sqlite_objects')
        expected = {'original_rows': [('category','TEXT'),('sequence','INTEGER'),('metadata','TEXT'),('wire','BLOB')],
                    'export_state': [('name','TEXT'),('value','TEXT')]}
        for table, columns in expected.items():
            rows = self._db.execute('PRAGMA table_xinfo('+table+')').fetchall()
            need([(row[1],row[2].upper()) for row in rows] == columns
                 and all(row[6] == 0 for row in rows), 'sqlite_columns')
        need(self._db.execute('SELECT name,value FROM export_state').fetchall() == [('complete','true')], 'sqlite_complete')

    @staticmethod
    def _authorize_sql(action, first, second, database, trigger):
        if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ):
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_FUNCTION and (second or first or '').lower() in ('length', 'sum', 'count'):
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    def _inventory(self):
        need(self._db.execute('SELECT count(*) FROM original_rows').fetchone()[0]
             == sum(item['rows'] for item in self.descriptor['inventory'].values()), 'sqlite_row_count')
        for category in META_FIELDS:
            self.calls['inventory_metadata'] += 1; self.pages += 1; self.check()
            previous = count = total = 0; root = hashlib.sha256()
            cursor = self._db.execute('SELECT sequence,CASE WHEN length(metadata)<=4096 THEN metadata END,length(wire) '
                'FROM original_rows WHERE category=? ORDER BY sequence', (category,))
            for sequence, text, size in cursor:
                self.check(); need(type(text) is str and sequence > previous, 'inventory_row')
                need(category != 'entries' or sequence == previous+1, 'economic_sequence_gap')
                raw = text.encode(); self.metadata_bytes += len(raw)
                value = validate_metadata(category, sequence, strict_json(raw,4096),size)
                if category != 'artifacts':
                    need(value['accepted_at_us'] <= self.descriptor['archive_read_clock_us'], 'accepted_clock')
                if count:
                    root.update(b',')
                root.update((str(sequence)+':'+value['wire_sha256']+':'+value['metadata_sha256']).encode())
                key = value['packet_id'] if category == 'sources' else value['command_id'] if category == 'entries' else (value['kind'],value['sha256'])
                need(key not in self._indexes[category], 'duplicate_original_identity')
                self._indexes[category][key] = sequence
                previous = sequence; count += 1; total += size
            item = self.descriptor['inventory'][category]
            need((count,total,previous,root.hexdigest()) == (item['rows'],item['raw_bytes'],item['through_sequence'],item['original_root']), 'inventory_root')
        self.check()

    def _rows(self, category, after=0, limit=25):
        integer(after); integer(limit,1,100); limit=min(limit,25)
        query = '''WITH selected AS MATERIALIZED (
          SELECT sequence,metadata,length(wire) AS size FROM original_rows
          WHERE category=? AND sequence>? ORDER BY sequence LIMIT ?), bounded AS (
          SELECT sequence,metadata,size,sum(size) OVER(ORDER BY sequence) AS page_bytes FROM selected)
          SELECT sequence,CASE WHEN length(metadata)<=4096 THEN metadata END,size,page_bytes,
          CASE WHEN size<=? AND page_bytes<=? THEN
            (SELECT wire FROM original_rows AS x WHERE x.category=? AND x.sequence=bounded.sequence) END
          FROM bounded ORDER BY sequence'''
        output=[]
        for sequence,text,size,page_bytes,wire in self._db.execute(query,(category,after,limit,MAX_WIRE[category],MAX_PAGE,category)):
            need(type(text) is str, 'read_metadata_bound')
            if page_bytes > MAX_PAGE and output:
                break
            need(type(wire) is bytes, 'read_wire_bound')
            value = validate_metadata(category, sequence, strict_json(text.encode(),4096),size)
            if category != 'artifacts':
                need(value['accepted_at_us'] <= self.descriptor['archive_read_clock_us'], 'accepted_clock')
            need(len(wire) == size and sha256(wire) == value['wire_sha256'], 'read_wire_digest')
            output.append({**value,'wire':wire})
        return output

    def _read(self, method, category, after=0, limit=25):
        self.check(); rows=self._rows(category,after,limit)
        self._charge(method,wire=sum(len(row['wire']) for row in rows),
            metadata=sum(len(canonical({key:value for key,value in row.items() if key!='wire'})) for row in rows))
        return rows

    def _scope(self):
        return {'owner_id':self.owner_id,'run_id':self.run_id,'protocol':18,
                'rpc_body_sha256':self.descriptor['rpc_body_sha256']}

    async def head(self):
        value={**self._scope(),**self.descriptor['native_head'],**self.descriptor['closing'],
            'normal_limit':NORMAL_LIMIT,'reserve_bytes':RESERVE,
            'bundle_wire':self._binary['terminal.bin'],'bytes':self.descriptor['native_head']['accounted_bytes']}
        self._charge('head',wire=len(value['bundle_wire']),metadata=len(canonical({k:v for k,v in value.items() if k!='bundle_wire'})))
        return deepcopy(value)

    async def get_closing(self):
        value={**self._scope(),**self.descriptor['closing'],'bundle_wire':self._binary['terminal.bin']}
        self._charge('get_closing',wire=len(value['bundle_wire']),metadata=len(canonical({k:v for k,v in value.items() if k!='bundle_wire'})))
        return deepcopy(value)

    async def latest_control(self):
        value={**self._scope(),**self.descriptor['latest_control']}
        self._charge('latest_control',metadata=len(canonical(value)));return value

    async def get(self, command_id):
        from vonneumann.core.prospective_runtime import JournalEntry
        identity(command_id); sequence=self._indexes['entries'].get(command_id)
        rows=self._read('get','entries',sequence-1,1) if sequence is not None else []
        if sequence is None:self._charge('get')
        if not rows:return None
        need(rows[0]['command_id']==command_id,'get_identity')
        if command_id==self._terminal_id:self.terminal_gets+=1
        return JournalEntry(rows[0]['wire'])

    async def scan(self, after_sequence=0, limit=25):
        from vonneumann.core.prospective_runtime import JournalEntry
        return [JournalEntry(row['wire']) for row in self._read('scan','entries',after_sequence,limit)]

    async def source_inventory(self, after_sequence=0, limit=25):
        return self._read('source_inventory','sources',after_sequence,limit)

    async def artifact_inventory(self, after_sequence=0, limit=25):
        return self._read('artifact_inventory','artifacts',after_sequence,limit)

    async def get_source(self, packet_id):
        identity(packet_id); sequence=self._indexes['sources'].get(packet_id)
        rows=self._read('get_source','sources',sequence-1,1) if sequence is not None else []
        if sequence is None:self._charge('get_source')
        if not rows:return None
        need(rows[0]['packet_id']==packet_id,'get_identity')
        value={**rows[0],'available_at_upper_us':self.descriptor['archive_read_clock_us']}
        self.metadata_bytes += len(canonical({k:v for k,v in value.items() if k!='wire'})) \
            - len(canonical({k:v for k,v in rows[0].items() if k!='wire'}))
        self.check();return value

    async def get_artifact(self, kind, digest_value):
        need(kind in ('mark','history','series'),'artifact_kind');digest(digest_value)
        sequence=self._indexes['artifacts'].get((kind,digest_value))
        rows=self._read('get_artifact','artifacts',sequence-1,1) if sequence is not None else []
        if sequence is None:self._charge('get_artifact')
        if not rows:return None
        need((rows[0]['kind'],rows[0]['sha256'])==(kind,digest_value),'get_identity')
        return rows[0]['wire']

    async def get_rescue(self):
        self._charge('get_rescue');raise Refused('rescue_not_current')

    def config_and_binding(self):
        from vonneumann.core.prospective_runtime import JournalEntry,_decoded
        from vonneumann.research.prospective_ga_v3_policy import V3Config
        from vonneumann.server.prospective_source_feed import decode_packet
        rows=self._read('config_selection','entries',0,1);need(len(rows)==1,'bootstrap_missing')
        row=JournalEntry(rows[0]['wire']).to_dict()
        need(row['sequence']=='1' and row['witness']['kind']=='bootstrap','bootstrap_missing')
        config=V3Config.from_dict(_decoded(row['witness']['config']))
        selected=self._read('binding_selection','sources',0,1);need(len(selected)==1,'binding_missing')
        _,prepared,_,_=decode_packet(selected[0]['wire']);binding=prepared.binding
        need((config.owner_id,config.run_id)==(self.owner_id,self.run_id),'config_scope')
        for key,other in (('owner_id','owner_id'),('run_id','run_id'),('market_epoch','market_epoch'),
                          ('issuer_binding_id','issuer_principal_binding_id')):
            need(getattr(binding,key)==getattr(config.initial_binding,other),'binding_scope')
        return config,binding

    def provider_forbidden(self):
        self.provider_attempts+=1;raise Refused('provider_forbidden')

    async def _deny_write(self,*args,**kwargs):
        self.mutation_attempts+=1;raise Refused('mutation_forbidden')

    append=control=begin_close=prepare_terminal=apply_terminal=admit_source=seal_sources=put_artifact=resolve=_deny_write

    def audit_snapshot(self):
        return {'calls':dict(sorted(self.calls.items())),'pages':self.pages,'wire_bytes':self.wire_bytes,
            'metadata_bytes':self.metadata_bytes,'total_bytes':self.wire_bytes+self.metadata_bytes,
            'integrity_file_bytes':self.integrity_file_bytes,
            'terminal_gets':self.terminal_gets,'mutation_attempts':self.mutation_attempts,'provider_attempts':self.provider_attempts,
            'elapsed_seconds':time.monotonic()-self.started}

    def verify_input_identities(self):
        need({item.name for item in self.directory.iterdir()} == FILES, 'input_inventory')
        for name, original in self._files.items():
            info=(self.directory/name).stat(follow_symlinks=False)
            need(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode)==0o444
                 and info.st_nlink==1 and info.st_uid==self._owner
                 and _file_identity(info)==original, 'input_changed')

    async def close(self):
        if not self._closed:
            self._closed=True
            if self._db is not None:self._db.close()


def open_inputs(directory,expected_manifest_sha256,*,verify_inventory=True,started_at=None):
    need(verify_inventory is True,'inventory_verification_required')
    try:
        return ReadOnlyArchive(directory,expected_manifest_sha256,started_at=started_at)
    except Refused:
        raise
    except Exception:
        raise Refused('input_unavailable') from None
