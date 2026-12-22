"""Write a fixed public synthetic reference for identical before/after replay."""
from pathlib import Path
import asyncio
import hashlib
import json
import os
import signal
import sys
import time

HERE = Path(__file__).resolve().parent
WORKER = HERE.parents[1]


def guard(event, args):
    if event in ('subprocess.Popen', 'os.system', 'os.fork', 'os.posix_spawn', 'socket.connect',
                 'socket.getaddrinfo', 'socket.bind', 'socket.sendto'):
        raise RuntimeError('offline_only')
    if event == 'open' and isinstance(args[0], (str, bytes)):
        parts = Path(os.fsdecode(args[0])).parts
        if 'ssl' in parts or any(part.startswith('.env') for part in parts):
            raise RuntimeError('private_input_forbidden')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def root(rows):
    return digest(b'\n'.join(rows))


def oracle(runtime):
    from vonneumann.market.provider_acquisition_v3 import canonical
    return {'history': root(runtime._ledger._history),
            'identities': digest(canonical(sorted(runtime._ledger._identities))),
            'head': runtime.head_sha256, 'sequence': runtime.sequence,
            'state': digest(runtime.state._V3State__wire)}


def main():
    import tempfile
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError('use_isolated_interpreter')
    signal.alarm(900)
    sys.addaudithook(guard)
    sys.path[:0] = [str(HERE), str(WORKER)]
    from tests.security_support import deny_network
    from dense_fixture import build
    started = time.monotonic()

    def report(phase, rows):
        print(phase, rows, round(time.monotonic()-started, 3), flush=True)

    with deny_network():
        from vonneumann.server.runtime_identity import source_identity
        before = source_identity(WORKER)
        entries, recipes, states, kinds, runtime, held = asyncio.run(build(report))
        if before != source_identity(WORKER):
            raise RuntimeError('runtime_changed_during_generation')
        summary = {'runtime': before, 'oracle': oracle(runtime), 'peak_held': held,
                   'generator': digest((HERE/'dense_fixture.py').read_bytes()),
                   'entry_root': root(e.wire for e in entries),
                   'state_root': root(s.encode() for s in states)}
        directory = Path(tempfile.mkdtemp(prefix='dashboard-public-replay-'))
        for name, data in [('entries', [e.wire.decode() for e in entries]),
                           ('recipes', [(k, d, w.decode()) for (k, d), w in recipes.items()]),
                           ('trajectory', list(zip(states, kinds)))]:
            raw = json.dumps(data, separators=(',', ':')).encode()
            if len(raw) > 128*1024*1024:
                raise RuntimeError('fixture_size')
            summary[name] = digest(raw)
            (directory/name).write_bytes(raw)
        raw = json.dumps(summary, sort_keys=True).encode()
        (directory/'manifest.json').write_bytes(raw)
        print(json.dumps({'directory': str(directory), 'manifest': digest(raw), **summary}), flush=True)


if __name__ == '__main__':
    main()
