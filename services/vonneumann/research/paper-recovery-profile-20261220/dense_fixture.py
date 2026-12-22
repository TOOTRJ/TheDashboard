"""Construct a deterministic dense journal and original recipes entirely offline."""
from uuid import UUID
from hashlib import sha256


def require(ok):
    if not ok:
        raise RuntimeError('dense_fixture_invariant')


def mark_at(serial, offset, price):
    from tests.test_prospective_source_v3 import OWNER, RUN, MARKET, PROCESS, ISSUER, PRINCIPAL, PACKAGE, RECEIPT, START
    from vonneumann.market import provider_acquisition_v3 as a, provider_derivation_v3 as d
    from vonneumann.market import prospective_source_v3 as source
    from vonneumann.core.prospective_artifacts import mark_recipe

    wall = (START + offset + 50) * 1_000_000 - 300_000
    mono = (offset + 61) * 1_000_000
    binding = a.IssuerBinding(OWNER, RUN, MARKET, PROCESS, ISSUER,
        (('jupiter-price-v3', str(UUID(int=21))), ('solana-rpc', str(UUID(int=22)))))
    slot = 348004023 + serial
    requests = (a.public_request('jupiter-price-v3'),
        a.public_request('solana-rpc', rpc_method='getGenesisHash', rpc_id=1),
        a.public_request('solana-rpc', rpc_method='getBlockTime', rpc_id=2, slot=slot))
    bodies = (a.canonical({a.MINT: {'usdPrice': price, 'blockId': slot, 'decimals': 9}}),
        a.canonical({'jsonrpc': '2.0', 'id': 1, 'result': a.GENESIS}),
        a.canonical({'jsonrpc': '2.0', 'id': 2, 'result': wall // 1_000_000 - 2}))
    base = 1_000_000 + serial * 10
    capsules = tuple(a.capture_capsule(binding, record_id=str(UUID(int=base+i)),
        provider_family='jupiter-price-v3' if i == 0 else 'solana-rpc',
        request=request, raw_body=body, http_status=200,
        started_wall_us=wall-100_000, received_wall_us=wall,
        started_monotonic_us=mono-100_000, received_monotonic_us=mono)
        for i, (request, body) in enumerate(zip(requests, bodies)))
    clock = a.ClockBound(OWNER, RUN, MARKET, PROCESS, wall+200_000, wall+200_000, mono+200_000)
    observed = d.derive_observation(*capsules, binding, clock, observation_id=str(UUID(int=base+4)))
    ref = source.RecordReference(OWNER, RUN, MARKET, PROCESS, str(UUID(int=base+4)),
        observed.sha256, str(UUID(int=base+5)), serial+1, wall+300_000, wall+400_000,
        PRINCIPAL, PACKAGE, RECEIPT)
    return mark_recipe(*capsules, binding, clock, ref)


async def build(report):
    from tests.test_prospective_source_v3 import OWNER, RUN, MARKET, PROCESS, PRINCIPAL, PACKAGE, START, END
    from tests.test_prospective_runtime import MemoryJournal
    from tests.test_prospective_ga_v3_model import fill_policy, inputs_for_mark, new_inputs
    from vonneumann.market import prospective_source_v3 as source
    from vonneumann.core.prospective_artifacts import history_recipe, series_recipe
    from vonneumann.core.prospective_runtime import ProspectiveRuntime
    from vonneumann.research.prospective_ga_v3_policy import V3Config, SourceBinding

    recipes, artifacts, marks, states, kinds = {}, {}, [], [], []
    held = 0
    journal = MemoryJournal()
    runtime = ProspectiveRuntime(OWNER, RUN, journal, lambda kind, digest: artifacts[kind, digest])

    def remember(kind, pair):
        artifact, recipe = pair
        key = kind, artifact.sha256
        recipes[key] = recipe.wire
        artifacts[key] = artifact
        return artifact

    def advance(start, end, previous):
        window = tuple(m for m in marks if start*1_000_000 <=
                       int(m.to_dict()['reference']['accepted_at_us']) < end*1_000_000)
        ref = source.SealReference(OWNER, RUN, MARKET, str(UUID(int=700_000+len(marks))),
            source.record_set_digest(window), int(window[-1].to_dict()['reference']['ingest_sequence']),
            start, end, end*1_000_000+source.COMPLETION_MARGIN_US, PACKAGE)
        history = remember('history', history_recipe(window, ref, previous=previous))
        return history, remember('series', series_recipe(history))

    async def commit(candidate, kind):
        await runtime.submit(candidate, command_id=str(UUID(int=900_001+len(states))))
        states.append(sha256(runtime.state._V3State__wire).hexdigest())
        kinds.append(kind)

    for i in range(915):
        marks.append(remember('mark', mark_at(i, i*60, 100)))
    history, series = advance(START, END, None)
    config = V3Config(OWNER, RUN, MARKET,
        SourceBinding(OWNER, RUN, MARKET, PROCESS, PRINCIPAL, PACKAGE), fill_policy())
    await commit(runtime.prepare_bootstrap(config, history, series,
        inputs=new_inputs((END+5)*1_000_000, 54_905_000_000)), 'bootstrap')
    report('bootstrap_ready', 1)
    end = END
    for step in range(121):
        mark = remember('mark', mark_at(915+step, 915*60+step*30, (100, 80, 120, 100, 120)[step//30]))
        marks.append(mark)
        accepted = int(mark.to_dict()['reference']['accepted_at_us'])
        cutoff = (accepted-source.COMPLETION_MARGIN_US)//900_000_000*900
        update = cutoff > end
        if update:
            require(cutoff == end+900)
            history, series = advance(cutoff-1800, cutoff, history)
            end = cutoff
        inputs = inputs_for_mark(mark, serial=10+len(states),
            generation=runtime.state.to_dict()['engine']['generation']+1)
        await commit(runtime.prepare_protective(mark, inputs=inputs), 'protective')
        await commit(runtime.prepare_decision(mark, inputs=inputs,
            history=history if update else None, series=series if update else None),
            'history_decision' if update else 'decision')
        held = max(held, len(runtime.state.to_dict()['positions']))
        if step % 20 == 0:
            report('generate', len(states))
    generation = runtime.state.to_dict()['engine']['generation']
    require(generation == 1 and held > 0)
    terminal = new_inputs(inputs.event_us+1_000_000, inputs.clock.monotonic_us+1_000_000,
                          serial=1000, generation=generation+1)
    await commit(runtime.prepare_control('stop', terminal), 'stop')
    return journal.rows, recipes, states, kinds, runtime, held
