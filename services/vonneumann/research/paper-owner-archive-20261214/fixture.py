"""Genuine public synthetic v3 originals for the isolated owner archive fixture.

No private configuration, production identity, provider, database or clock is
read. The existing literal source/kernel constructors retain their full warmup
and common evaluation windows. This creates data; it is not runtime admission.
"""
from uuid import UUID, uuid4


async def genuine_archive_prefix():
    from tests.security_support import deny_network
    with deny_network():
        from tests import test_prospective_runtime as fixture
        from tests import test_prospective_source_v3 as observations
        from vonneumann.market import prospective_source_v3 as source
        fixture.ProspectiveRuntimeTests.setUpClass()
        case = fixture.ProspectiveRuntimeTests(); case.setUp()

        async def commit(candidate):
            case.serial += 1
            return await case.runtime.submit(candidate, command_id=str(uuid4()))

        case.commit = commit
        try:
            await case.bootstrap()
            history, all_marks = case.initial_history, list(case.marks)
            trajectory = ('100', '80', '120', '100', '120', '80', '120', '100', '120')
            for bar, price in enumerate(trajectory):
                series = None
                if bar:
                    added = tuple(observations.mark(index, price=trajectory[bar-1])
                        for index in range(915+(bar-1)*15, 915+bar*15))
                    all_marks.extend(added); end = observations.END+bar*900
                    history = source.derive_sampled_history(observations.seal(tuple(all_marks[-30:]),
                        start=end-1800, end=end, seal_id=str(UUID(int=100_000+bar))),
                        previous=history, expected_previous_sha256=history.sha256)
                    series = source.derive_close_series(history, expected_history_sha256=history.sha256)
                for later in (False, True):
                    observation = observations.mark(915+bar*15+int(later), price=price)
                    await case.observe(observation, history=history if bar and not later else None,
                        series=series if bar and not later else None)
                    state = case.runtime.state.to_dict()
                    if state['engine']['generation'] >= 1 and len(state['positions']) == 8:
                        return {'entries': tuple(case.journal.rows), 'runtime': case.runtime,
                            'artifacts': dict(case.artifacts), 'config': case.config,
                            'owner_id': observations.OWNER, 'run_id': observations.RUN}
            raise AssertionError('Genuine replacement/held prefix was not reached')
        finally:
            case.doCleanups()
