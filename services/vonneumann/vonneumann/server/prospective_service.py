"""Owned production paper orchestration for the maintained two-EMA model.

One durable control stream governs collection; one CAS journal governs simulated
economics.  Stop during warmup is still durable.  Replay, provider collection and
database replies are owned by background work, never by an HTTP request task.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
import time
from uuid import uuid4

from ..core.decimal_execution import CASH_SCALE, EntryPlan, _units, _text, mark_value
from ..core.prospective_artifacts import SourceRecipeStore
from ..core.prospective_runtime import (ProspectiveRuntime, RuntimePending, RuntimeRefused,
    JournalRejected, JournalClosing, JournalExcluded, JournalEntry)
from ..core.prospective_terminal import (TerminalBundle, prepare_terminal, verify_terminal,
    prepare_rescue, terminal_from_rescue)
from ..core.prospective_recovery import RecoveryPolicy, RecoveryBudget, RecoveryLimit
from ..core.prospective_capacity import collection_capacity, MAX_ITERATION_BYTES, TERMINAL_RESERVE_BYTES
from ..market import provider_acquisition_v3 as acquisition
from ..market import prospective_source_v3 as source
from ..research.prospective_ga_v3_policy import V3Config, V3Inputs, SourceBinding


# Fresh unseeded Starts need the full warmup, evaluation, recovery, closing
# and one minute of alignment. Ongoing runs retain their own admission policy.
FINITE_START_MIN_US = ((915 + 60) * 60 + 900 + 120 + 60) * 1_000_000
FINITE_START_MAX_US = 7 * 86400 * 1_000_000


class StartWindowRefused(RuntimeRefused):
    """This invocation ended before dispatch. Previous replies can still be unknown."""


@dataclass(frozen=True, slots=True)
class SourceBatch:
    mark: source.SourceMark | None
    history: source.SampledHistory | None = None
    series: source.SampledCloseSeries | None = None
    safe_error: str | None = None

    def __post_init__(self):
        if self.mark is None:
            if self.history is not None or self.series is not None or self.safe_error != 'provider_sample_unavailable':
                raise RuntimeRefused('invalid_source_batch')
            return
        if (type(self.mark) is not source.SourceMark or self.safe_error is not None or
            (self.history is None) != (self.series is None) or
            (self.history is not None and (type(self.history) is not source.SampledHistory
                or type(self.series) is not source.SampledCloseSeries))):
            raise RuntimeRefused('invalid_source_batch')


class ProspectivePaperService:
    def __init__(self, journal, feed, config: V3Config, *, interval=30,
                 clock=None, sleep=asyncio.sleep, artifacts=None,
                 require_capacity_protocol=True, recovery_policy=None, monotonic=time.monotonic):
        if type(config) is not V3Config or type(interval) not in (int, float) or not 5 <= interval <= 60:
            raise RuntimeRefused('invalid_prospective_configuration')
        config.__post_init__()
        self.owner_id, self.run_id = config.owner_id, config.run_id
        self._journal, self._feed, self._config = journal, feed, config
        self._interval, self._sleep = interval, sleep
        self._clock = self._real_clock if clock is None else clock
        if type(require_capacity_protocol) is not bool:
            raise RuntimeRefused('invalid_prospective_configuration')
        self._require_capacity_protocol = require_capacity_protocol
        self._recovery_policy = RecoveryPolicy() if recovery_policy is None else recovery_policy
        if type(self._recovery_policy) is not RecoveryPolicy:
            raise RuntimeRefused('invalid_prospective_configuration')
        self._monotonic, self._recovery_budget = monotonic, None
        self._native_head, self._closing_original = None, None
        self._head_sample_started_ns = None
        self._terminal_bundle = None
        self._terminal_prepare_attempted = self._terminal_apply_attempted = False
        self._automatic_close_id = None
        self._closing_intent_id = None
        self._wake = asyncio.Event()
        self.artifacts = artifacts or SourceRecipeStore(journal, self.owner_id, self.run_id)
        self.runtime = ProspectiveRuntime(self.owner_id, self.run_id, journal, self.artifacts.reader)
        self._phase, self._last_failure = 'idle', None
        self._initialized, self._closing, self._stop_requested = False, False, False
        self._stop_latch = 0
        self._initialize_lock, self._control_lock = asyncio.Lock(), asyncio.Lock()
        self._task = None
        self._recovery_task = None
        self._last_control = None

    def _authorize(self, owner):
        if owner != self.owner_id:
            raise RuntimeRefused('run_unavailable')

    def _real_clock(self, binding):
        # A single process clock read supplies a narrow bound.  This is original
        # local clock evidence; it does not claim a trusted remote time oracle.
        lower = time.time_ns() // 1000
        monotonic = time.monotonic_ns() // 1000
        upper = time.time_ns() // 1000
        return acquisition.ClockBound(self.owner_id, self.run_id, binding.market_epoch,
            binding.acquisition_epoch, lower, max(lower, upper), monotonic)

    def _inputs(self, *, binding=None):
        if binding is None:
            binding = self._feed.current_binding
        clock = self._clock(binding)
        generation = 0 if self.runtime.state is None else self.runtime.state.to_dict()['engine']['generation']+1
        return V3Inputs(clock, clock.wall_upper_us,
            tuple(str(uuid4()) for _ in range(32)),
            tuple((generation, f'Paper-{generation}-{index+1}') for index in range(16)))

    async def _refresh_artifacts(self):
        await self.artifacts.restore()

    def _control(self, value):
        if value is not None:
            if ((value.get('owner_id'), value.get('run_id')) != (self.owner_id, self.run_id)
                or value.get('action') not in ('start', 'stop')):
                raise RuntimeRefused('invalid_durable_control')
            acquisition.uuid(value['request_id'])
        return value

    async def _head(self):
        started_ns = time.monotonic_ns()
        value = await self._journal.head()
        if (type(value) is not dict or value.get('protocol') != 18
            or type(value.get('sequence')) is not int or value['sequence'] < 0):
            raise RuntimeRefused('native_capacity_protocol_required')
        if value['sequence']:
            acquisition.digest(value.get('sha256'))
        elif value.get('sha256') is not None:
            raise RuntimeRefused('native_head_digest_mismatch')
        # This also validates all numeric limits and genuine native time fields.
        collection_capacity(value, required_authority_us=1)
        if 'owner_id' in value and (value['owner_id'], value.get('run_id')) != (self.owner_id, self.run_id):
            raise RuntimeRefused('native_head_scope_mismatch')
        self._native_head = value
        self._head_sample_started_ns = started_ns
        return value

    def _closing_record(self, value):
        if value is None:
            return None
        if (type(value) is not dict or value.get('protocol') != 18
            or (value.get('owner_id'), value.get('run_id')) != (self.owner_id, self.run_id)
            or value.get('phase') not in ('closing', 'prepared', 'applied')
            or value.get('reason') not in ('owner_stop', 'capacity', 'credential_deadline', 'history_gap', 'recovery', 'risk_halt')
            or type(value.get('frozen_sequence')) is not int or value['frozen_sequence'] < 0):
            raise RuntimeRefused('invalid_native_closing_original')
        acquisition.uuid(value['request_id'])
        if value['frozen_sequence']:
            acquisition.digest(value.get('frozen_sha256'))
        elif value.get('frozen_sha256') is not None:
            raise RuntimeRefused('invalid_native_closing_original')
        wire = value.get('bundle_wire')
        if wire is not None:
            bundle = TerminalBundle(wire)
            row = bundle.to_dict()
            if (bundle.sha256 != value.get('bundle_sha256') or
                (row['owner_id'], row['run_id'], row['closing_request_id'], row['frozen_sequence'], row['frozen_sha256']) !=
                (self.owner_id, self.run_id, value['request_id'], value['frozen_sequence'], value['frozen_sha256'])):
                raise RuntimeRefused('native_terminal_original_mismatch')
        elif value.get('bundle_sha256') is not None or value['phase'] == 'prepared':
            raise RuntimeRefused('native_terminal_original_missing')
        self._closing_original = value
        return value

    async def _begin_close(self, reason, request_id=None):
        self._stop_requested = True
        self._phase = 'stopping'
        # Save the original before dispatch. Uncertain responses reconcile by
        # getter only; this method never generates a replacement intent.
        if self._closing_intent_id is not None or self._closing_original is not None:
            if self._closing_intent_id is None:
                self._closing_intent_id = self._closing_original['request_id']
            result = await self._journal.get_closing()
        else:
            if request_id is None:
                if self._automatic_close_id is None:
                    self._automatic_close_id = str(uuid4())
                request_id = self._automatic_close_id
            self._closing_intent_id = request_id
            try:
                result = await self._journal.begin_close(request_id, reason)
            except Exception:
                result = await self._journal.get_closing()
        original = self._closing_record(result)
        if original is None:
            raise RuntimePending('original_closing_intent_unresolved')
        self._last_control = self._control(await self._journal.latest_control())
        return original

    async def _pace(self):
        if self._closing or self._stop_requested:
            return
        self._wake.clear()
        sleeping = asyncio.create_task(self._sleep(self._interval))
        waking = asyncio.create_task(self._wake.wait())
        try:
            done, _ = await asyncio.wait((sleeping, waking), return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                task.result()
        finally:
            for task in (sleeping, waking):
                if not task.done():
                    task.cancel()
            await asyncio.gather(sleeping, waking, return_exceptions=True)

    async def _replay_into(self, following, budget):
        following.begin_restore()
        empty_ahead = None
        while True:
            budget.check()
            if hasattr(self._journal, 'scan_cooperative'):
                rows = await self._journal.scan_cooperative(
                    after_sequence=following.sequence, limit=25,
                    check=budget.check, charge=budget.check)
            else:
                rows = await self._journal.scan(after_sequence=following.sequence, limit=25)
                budget.check(pages=1, bytes=sum(len(entry.wire) for entry in rows))
            for entry in rows:
                budget.check(entries=1)
                await following.restore_page_async((entry,), check=budget.check)
                budget.check()
                await asyncio.sleep(0)
            if self._closing:
                return False
            if rows:
                empty_ahead = None
                continue
            if self._require_capacity_protocol:
                head = await self._head()
                if head['sequence'] > following.sequence:
                    ahead = head['sequence'], head['sha256']
                    if ahead == empty_ahead:
                        raise RuntimePending('native_head_original_missing')
                    # One empty page may precede a concurrently committed
                    # head. A second empty read after that SAME observed head
                    # cannot prove its missing original; never spin or publish.
                    empty_ahead = ahead
                    continue
                if (head['sequence'], head['sha256']) != (following.sequence, following.head_sha256):
                    raise RuntimeRefused('native_head_digest_mismatch')
            following.finish_restore()
            return True

    async def _admit_collection(self):
        if not self._require_capacity_protocol:
            return True
        head = await self._head()
        authority_us = (self._recovery_policy.max_seconds + 120) * 1_000_000
        admission = collection_capacity(head, required_authority_us=authority_us)
        if not admission['can_collect']:
            reason = {'native_closing': None, 'normal_capacity': 'capacity',
                'credential_deadline': 'credential_deadline'}[admission['reason']]
            if reason is None:
                self._closing_record(await self._journal.get_closing())
                self._stop_requested = True
            else:
                await self._begin_close(reason)
            return False
        # Close while the entire prefix still fits the declared recovery
        # envelope, reserving a complete current iteration and terminal budget.
        if (head['accounted_bytes'] + MAX_ITERATION_BYTES + TERMINAL_RESERVE_BYTES > self._recovery_policy.max_bytes
            or head['sequence'] + 4 > self._recovery_policy.max_entries):
            await self._begin_close('recovery')
            return False
        return True

    async def initialize(self):
        if self._recovery_task is None:
            self._phase = 'recovering'
            async def recover():
                try:
                    self._recovery_budget = RecoveryBudget(self._recovery_policy, monotonic=self._monotonic)
                    for participant in (self.artifacts, self._feed):
                        if hasattr(participant, 'set_recovery_budget'):
                            participant.set_recovery_budget(self._recovery_budget)
                    async with asyncio.timeout(self._recovery_policy.max_seconds):
                        await self._recover()
                except (RecoveryLimit, TimeoutError) as error:
                    if isinstance(error, TimeoutError):
                        self._recovery_budget.reason = 'recovery_time_limit'
                    if self._require_capacity_protocol:
                        try:
                            await self._begin_close('recovery')
                        except Exception:
                            self._last_failure = 'recovery_closing_intent_unresolved'
                        else:
                            self._last_failure = 'recovery_budget_exhausted'
                    else:
                        self._last_failure = 'recovery_budget_exhausted'
                    self._phase, self._initialized = 'pending', False
                except asyncio.CancelledError:
                    raise
                except RuntimePending:
                    self._stop_requested = True
                    self._phase, self._initialized = 'pending', False
                    self._last_failure = 'original_recovery_readback_unresolved'
                except Exception:
                    if self._require_capacity_protocol and self._native_head is not None:
                        try:
                            await self._begin_close('recovery')
                        except Exception:
                            pass
                    self._phase, self._last_failure = 'failed', 'paper_recovery_failed'
                finally:
                    for participant in (self.artifacts, self._feed):
                        if hasattr(participant, 'set_recovery_budget'):
                            participant.set_recovery_budget(None)
            self._recovery_task = asyncio.create_task(recover())
            self._recovery_task.add_done_callback(lambda task: None if task.cancelled() else task.exception())

    async def wait_ready(self):
        """Explicit test/operator wait; HTTP health and status never await replay."""
        await self.initialize()
        await asyncio.shield(self._recovery_task)
        if not self._initialized:
            raise RuntimeRefused('paper_recovery_unavailable')

    async def _recover(self):
        async with self._initialize_lock:
            if self._initialized:
                return
            self._phase = 'recovering'
            budget = self._recovery_budget
            if self._require_capacity_protocol:
                head = await self._head()
                admission = collection_capacity(head,
                    required_authority_us=(self._recovery_policy.max_seconds + 120) * 1_000_000)
                if head['phase'] != 'open':
                    self._closing_record(await self._journal.get_closing())
                    if self._closing_original is None:
                        raise RuntimePending('original_closing_intent_unresolved')
                    await self._verify_applied_terminal_originals(self._closing_original)
                elif not admission['can_collect']:
                    await self._begin_close('capacity' if admission['reason'] == 'normal_capacity'
                        else 'credential_deadline')
                # A native zero head proves there is no model prefix to import.
                # A forced warmup closure therefore needs no historical market
                # restore, even when those unreferenced originals are large.
                if self._closing_original is not None and head['sequence'] == 0:
                    self._last_control = self._control(await self._journal.latest_control())
                    self._initialized, self._phase = True, 'stopping'
                    self._launch(self._stop_model)
                    return
                if head['accounted_bytes'] > self._recovery_policy.max_bytes:
                    budget.reason = 'recovery_byte_limit'
                    raise RecoveryLimit(budget.reason)
                if head['sequence'] > self._recovery_policy.max_entries:
                    budget.reason = 'recovery_entry_limit'
                    raise RecoveryLimit(budget.reason)
            await self._refresh_artifacts()
            if hasattr(self._feed, 'restore'):
                await self._feed.restore()
            if not await self._replay_into(self.runtime, budget):
                return
            if hasattr(self._feed, 'set_consumed_history_sha256'):
                self._feed.set_consumed_history_sha256(None if self.runtime.state is None else
                    self.runtime.state.to_dict()['source']['history_sha256'])
            self._last_control = self._control(await self._journal.latest_control())
            terminal = self.runtime.state is not None and self.runtime.state.to_dict()['status'] == 'stopped'
            if self._require_capacity_protocol and terminal:
                await self._verify_applied_terminal_originals(self._closing_original)
            if self._require_capacity_protocol and self.runtime.state is not None and not terminal:
                rescue = await self._get_rescue()
                verify_terminal(self.runtime, terminal_from_rescue(self.runtime, self.run_id, rescue))
                budget.check()
            self._initialized = True
            self._phase = 'stopped' if terminal else 'idle'
            if self._closing_original is not None:
                self._stop_requested = True
                self._phase = 'stopping'
                self._launch(self._stop_model)
                return
            if self._last_control is not None:
                if self._last_control['action'] == 'start' and not terminal:
                    self._phase = 'warming_up' if self.runtime.state is None else 'running'
                    self._launch(self._run)
                elif self._last_control['action'] == 'stop':
                    self._stop_requested = True
                    self._phase = 'stopping'
                    self._launch(self._stop_model)

    def _launch(self, operation):
        if self._task is not None and not self._task.done():
            return
        async def owned():
            try:
                await operation()
            except (JournalRejected, JournalExcluded, JournalClosing):
                # Native storage retained an immutable rejection for the exact
                # prepared candidate because durable Stop won the run lock.
                # The candidate did not advance economics; complete that Stop.
                self._stop_requested = True
                try:
                    self._last_control = self._control(await self._journal.latest_control())
                    if self._last_control is None or self._last_control['action'] != 'stop':
                        raise RuntimeRefused('stop_rejection_control_mismatch')
                    await self._refresh_native_prefix()
                    await self._stop_model()
                except RuntimePending:
                    self._phase, self._last_failure = 'pending', 'original_transition_unresolved'
                except Exception:
                    self._phase, self._last_failure = 'failed', 'paper_stop_reconciliation_failed'
            except RuntimePending:
                if self._closing:
                    self._phase, self._last_failure = 'pending', 'original_transition_unresolved'
                    return
                if self._require_capacity_protocol and self._closing_original is not None:
                    # A retained closing original needs readback reconciliation,
                    # not another automatic Stop attempt or new local identity.
                    self._phase, self._last_failure = 'pending', 'original_transition_unresolved'
                    return
                if self._require_capacity_protocol:
                    try:
                        await self._begin_close('recovery')
                        await self._stop_model()
                    except Exception:
                        self._phase, self._last_failure = 'pending', 'original_transition_unresolved'
                else:
                    self._phase, self._last_failure = 'pending', 'original_transition_unresolved'
            except asyncio.CancelledError:
                self._phase = 'pending' if self.runtime.pending else 'idle'
                raise
            except Exception:
                # Provider/SQL exception messages may contain private URLs.
                if self._closing:
                    self._phase, self._last_failure = 'pending', 'paper_shutdown_interrupted'
                    return
                if self._require_capacity_protocol and self._initialized:
                    try:
                        await self._begin_close('recovery')
                        await self._stop_model()
                    except Exception:
                        pass
                if self._phase != 'stopped':
                    self._phase = 'failed'
                self._last_failure = 'paper_operation_failed'
        self._task = asyncio.create_task(owned())
        self._task.add_done_callback(lambda task: None if task.cancelled() else task.exception())

    async def _commit(self, candidate):
        def rescue_factory(shadow, entry):
            binding = SourceBinding(**shadow.state.to_dict()['source']['current_binding'])
            return prepare_rescue(shadow, self._inputs(binding=binding))
        state = await self.runtime.submit(candidate, command_id=str(uuid4()),
            rescue_factory=rescue_factory if self._require_capacity_protocol else None)
        return state

    async def _get_rescue(self):
        value = await self._journal.get_rescue()
        if (type(value) is not dict or
            (value.get('head_sequence'), value.get('head_sha256')) !=
                (self.runtime.sequence, self.runtime.head_sha256) or type(value.get('wire')) is not bytes):
            raise RuntimeRefused('native_head_rescue_unavailable')
        rescue = JournalEntry(value['wire'])
        if rescue.sha256 != value.get('sha256'):
            raise RuntimeRefused('native_head_rescue_mismatch')
        terminal_from_rescue(self.runtime, self.run_id, rescue)
        if self._recovery_budget is not None and not self._initialized:
            self._recovery_budget.check(bytes=len(rescue.wire), pages=1)
        return rescue

    async def _verify_terminal_originals(self, bundle):
        for expected in bundle.entries:
            try:
                original = await self._journal.get(expected.to_dict()['command_id'])
            except (Exception, asyncio.CancelledError):
                raise RuntimePending('original_terminal_readback_unresolved') from None
            if (type(original) is not JournalEntry or original.wire != expected.wire
                or original.sha256 != expected.sha256):
                raise RuntimePending('original_terminal_readback_unresolved')

    async def _verify_applied_terminal_originals(self, record):
        if record is not None and record['phase'] == 'applied':
            await self._verify_terminal_originals(TerminalBundle(record['bundle_wire']))

    async def _refresh_native_prefix(self):
        """A winning remote Stop may already include its economic Stop command.

        Independently replay that complete native prefix into a fresh owned
        runtime before choosing another control. Never import the remote JSON
        mirror or append a stale Stop against the old local head.
        """
        if not hasattr(self._journal, 'head'):
            return
        head = await self._head() if self._require_capacity_protocol else await self._journal.head()
        if head.get('sequence') == self.runtime.sequence:
            if head.get('sha256') != self.runtime.head_sha256:
                raise RuntimeRefused('native_head_digest_mismatch')
            return
        if type(head.get('sequence')) is not int or head['sequence'] < self.runtime.sequence:
            raise RuntimeRefused('native_head_regressed')
        if self._require_capacity_protocol and head['phase'] == 'open':
            raise RuntimeRefused('native_prefix_reconciliation_requires_closing')
        if self._require_capacity_protocol:
            record = self._closing_record(await self._journal.get_closing())
            if record is None:
                raise RuntimePending('original_closing_intent_unresolved')
            await self._verify_applied_terminal_originals(record)
        # Replay into a separate runtime. The old owned prefix stays fully
        # verified while this replacement is built; no partial after-state is
        # exposed or admitted for new collection.
        self._phase = 'recovering'
        budget = RecoveryBudget(self._recovery_policy, monotonic=self._monotonic)
        self._recovery_budget = budget
        for participant in (self.artifacts, self._feed):
            if hasattr(participant, 'set_recovery_budget'):
                participant.set_recovery_budget(budget)
        following = ProspectiveRuntime(self.owner_id, self.run_id, self._journal, self.artifacts.reader)
        try:
            async with asyncio.timeout(self._recovery_policy.max_seconds):
                await self._refresh_artifacts()
                if self._require_capacity_protocol and hasattr(self._feed, 'verify_provenance'):
                    await self._feed.verify_provenance()
                if not await self._replay_into(following, budget):
                    raise RuntimePending('paper_recovery_interrupted')
        finally:
            for participant in (self.artifacts, self._feed):
                if hasattr(participant, 'set_recovery_budget'):
                    participant.set_recovery_budget(None)
        if self._require_capacity_protocol:
            record = self._closing_record(await self._journal.get_closing())
            await self._verify_applied_terminal_originals(record)
        self.runtime = following
        if (not self._require_capacity_protocol or head['phase'] == 'open') and hasattr(
                self._feed, 'set_consumed_history_sha256'):
            self._feed.set_consumed_history_sha256(None if following.state is None else
                following.state.to_dict()['source']['history_sha256'])
        self._initialized = True

    async def _align_epoch(self):
        if self.runtime.state is None:
            return
        state = self.runtime.state.to_dict()
        binding = self._feed.current_binding
        current = SourceBinding(**state['source']['current_binding'])
        if binding != current:
            await self._commit(self.runtime.prepare_epoch_rollover(binding,
                self._inputs(binding=binding)))
        status = self.runtime.state.to_dict()['status']
        if status == 'paused':
            await self._commit(self.runtime.prepare_control('resume', self._inputs()))

    async def _run(self):
        if self._closing:
            return
        if not await self._admit_collection():
            await self._stop_model()
            return
        if self.runtime.state is not None and self.runtime.state.to_dict()['status'] == 'risk_halted':
            await self._finish_risk_halt()
            return
        await self._align_epoch()
        self._phase = 'warming_up' if self.runtime.state is None else 'running'
        while not self._closing and not self._stop_requested:
            # Warmup has no economic append to reveal a winning remote Stop.
            # Read its original durable control before any history/provider I/O;
            # provider admission separately checks Stop races during collection.
            control = self._control(await self._journal.latest_control())
            if control is None:
                raise RuntimeRefused('paper_control_unavailable')
            if self._closing or self._stop_requested:
                break
            self._last_control = control
            if control['action'] == 'stop':
                self._stop_requested = True
                break
            if not await self._admit_collection():
                break
            batch = await self._feed.next_observation()
            if type(batch) is not SourceBatch:
                raise RuntimeRefused('invalid_source_batch')
            # A Stop acknowledged while a provider request was in flight bars
            # every subsequent mathematical/economic transition from that batch.
            if self._closing or self._stop_requested:
                break
            if (self._require_capacity_protocol and self.runtime.state is not None
                and hasattr(self._feed, 'status') and self._feed.status().get('history_gap') is True):
                await self._begin_close('history_gap')
                break
            if batch.mark is None:
                self._phase = 'waiting_data'
                self._last_failure = batch.safe_error
                await self._pace()
                continue
            self._phase = 'warming_up' if self.runtime.state is None else 'running'
            self._last_failure = None
            # The collector and runtime share SourceRecipeStore. The collector
            # has already inserted/read back every returned recipe and populated
            # that cache; an extra inventory RPC would age the genuine mark.
            if self.runtime.state is None:
                if batch.history is not None:
                    await self._commit(self.runtime.prepare_bootstrap(self._config,
                        batch.history, batch.series, inputs=self._inputs()))
                    if hasattr(self._feed, 'ack_history'):
                        self._feed.ack_history(batch.history.sha256)
                    self._phase = 'running'
            else:
                if self.runtime.state.to_dict()['status'] == 'risk_halted':
                    await self._finish_risk_halt()
                    return
                history, series = batch.history, batch.series
                if history is not None and history.sha256 == self.runtime.state.to_dict()['source']['history_sha256']:
                    history = series = None
                inputs = self._inputs()
                try:
                    # The archived mark can age during CPU work or scheduling.
                    # A known expired mark is an unavailable live opportunity,
                    # not an uncertain economic write. Only this pure preflight
                    # is caught; generic proof failures and any later dispatch
                    # uncertainty still fail closed with their original IDs.
                    source.validate_current_mark(batch.mark, inputs.clock,
                        expected_mark_sha256=batch.mark.sha256)
                except acquisition.SampleUnavailable:
                    self._phase, self._last_failure = 'waiting_data', 'current_mark_expired'
                    await self._pace()
                    continue
                # Collection may cross a completed-bar boundary after the feed
                # checked publication readiness. Protection still consumes this
                # genuine mark; decision waits for its exact completed history.
                # Never move a sealed decision clock or fabricate a missing bar.
                cutoff = (inputs.clock.wall_lower_us-source.COMPLETION_MARGIN_US) // (
                    source.BAR_SECONDS*1_000_000) * source.BAR_SECONDS
                history_end = (int(history.to_dict()['range']['end']) if history is not None else
                    self.runtime.state.to_dict()['source']['history_end'])
                if history_end != cutoff:
                    await self._commit(self.runtime.prepare_protective(batch.mark, inputs=inputs))
                    if self._stop_requested or self._closing:
                        break
                    if self.runtime.state.to_dict()['status'] == 'risk_halted':
                        await self._finish_risk_halt()
                        return
                    self._phase, self._last_failure = 'waiting_data', 'completed_history_unavailable'
                    await self._pace()
                    continue
                protective, decision = self.runtime.prepare_observation(batch.mark,
                    inputs=inputs, history=history, series=series)
                await self._commit(protective)
                if self._stop_requested or self._closing:
                    break
                if decision is None:
                    await self._finish_risk_halt()
                    return
                await self._commit(decision)
                if batch.history is not None and hasattr(self._feed, 'ack_history'):
                    self._feed.ack_history(batch.history.sha256)
            if not self._stop_requested and not self._closing:
                await self._pace()
        if self._stop_requested and not self._closing:
            await self._stop_model()

    async def _finish_risk_halt(self):
        self._phase = 'risk_halted'
        if self._require_capacity_protocol:
            # Leaving a halted run idle would also stop deadline supervision.
            # The exact retained conditional Stop preserves the risk latch and
            # every position; it creates no forced exit or new market request.
            await self._begin_close('risk_halt')
            await self._stop_model()

    async def _stop_model(self):
        # A local Stop latches before its SQL write. Wait for that control task
        # to finish its original dispatch/readback before choosing a terminal
        # continuation from the native fence.
        async with self._control_lock:
            pass
        self._phase = 'stopping'
        if self._require_capacity_protocol:
            await self._stop_native_model()
            return
        if self.runtime.pending:
            await self.runtime.reconcile()
        if self.runtime.state is not None and self.runtime.state.to_dict()['status'] != 'stopped':
            # Original current binding is needed when Stop arrives immediately
            # after a process restart and before any new acquisition epoch.
            binding = SourceBinding(**self.runtime.state.to_dict()['source']['current_binding'])
            if binding.acquisition_epoch != self._feed.current_binding.acquisition_epoch:
                await self._commit(self.runtime.prepare_epoch_rollover(self._feed.current_binding,
                    self._inputs()))
            await self._commit(self.runtime.prepare_control('stop', self._inputs()))
        self._phase = 'stopped'

    async def _stop_native_model(self):
        record = self._closing_record(await self._journal.get_closing())
        if record is None:
            if self._closing_intent_id is not None:
                # A missing getter response does not cancel an original that
                # may still commit. In particular, warmup Stop must not turn
                # this uncertain permanent fence into a resumable pause.
                raise RuntimePending('original_closing_intent_unresolved')
            if self.runtime.state is None and not self.runtime.pending:
                # A normal pre-seeding Stop pauses collection and can resume.
                self._phase = 'stopped'
                return
            request_id = None if self._last_control is None else self._last_control['request_id']
            record = await self._begin_close('owner_stop', request_id)
        # Closing is permanent. Finish only this task's owned provider cleanup;
        # pending source bytes are retained for exact forensic/readback evidence.
        await self._feed.close()
        await self._verify_applied_terminal_originals(record)
        if self.runtime.pending:
            try:
                await self.runtime.reconcile()
            except (JournalExcluded, JournalRejected):
                pass
        await self._refresh_native_prefix()
        if self.runtime.state is not None and self.runtime.state.to_dict()['status'] == 'stopped':
            self._phase = 'stopped'
            return
        if (self.runtime.sequence, self.runtime.head_sha256) != (record['frozen_sequence'], record['frozen_sha256']):
            raise RuntimeRefused('native_closing_prefix_mismatch')
        if record.get('bundle_wire') is None:
            if not self._terminal_prepare_attempted:
                if self.runtime.state is None:
                    self._terminal_bundle = prepare_terminal(self.runtime, record['request_id'], self._feed.current_binding)
                else:
                    self._terminal_bundle = terminal_from_rescue(self.runtime, record['request_id'],
                        await self._get_rescue())
                self._terminal_prepare_attempted = True
                try:
                    record = self._closing_record(await self._journal.prepare_terminal(record['request_id'],
                        self._terminal_bundle.wire, self._terminal_bundle.sha256))
                except Exception:
                    record = self._closing_record(await self._journal.get_closing())
            else:
                record = self._closing_record(await self._journal.get_closing())
            if record is None or record.get('bundle_wire') is None:
                raise RuntimePending('original_terminal_preparation_unresolved')
        bundle = TerminalBundle(record['bundle_wire'])
        following = verify_terminal(self.runtime, bundle)
        if record['phase'] != 'applied':
            if not self._terminal_apply_attempted:
                self._terminal_apply_attempted = True
                try:
                    record = self._closing_record(await self._journal.apply_terminal(record['request_id'], bundle.sha256))
                except Exception:
                    record = self._closing_record(await self._journal.get_closing())
            else:
                record = self._closing_record(await self._journal.get_closing())
        if (record is None or record['phase'] != 'applied'
            or record.get('bundle_sha256') != bundle.sha256 or record.get('bundle_wire') != bundle.wire):
            raise RuntimePending('original_terminal_application_unresolved')
        head = await self._head()
        if (following.sequence, following.head_sha256) != (head['sequence'], head['sha256']):
            raise RuntimeRefused('native_terminal_head_mismatch')
        await self._verify_terminal_originals(bundle)
        self.runtime = following
        self._phase = 'stopped'

    async def start(self, owner, request_id):
        self._authorize(owner); acquisition.uuid(request_id)
        await self.initialize()
        async with self._control_lock:
            if self._closing or self.runtime.pending or (self._closing_intent_id is not None
                and self._closing_original is None):
                raise RuntimePending('paper_service_unavailable')
            if self._initialized and self.runtime.state is not None and self.runtime.state.to_dict()['status'] == 'stopped':
                raise RuntimeRefused('terminal_run_requires_new_run')
            if self._require_capacity_protocol:
                head = await self._head()
                if head['phase'] != 'open':
                    raise RuntimeRefused('terminal_run_requires_new_run')
                # Status is advisory. Sample the authenticated DB clock again
                # under the control lock, before writing a new warmup Start.
                if head['sequence'] == 0 and not self._start_window_ok(head):
                    if (self._last_control is not None and self._last_control['action'] == 'start'
                        and self._last_control['request_id'] == request_id):
                        current = self._control(await self._journal.latest_control())
                        if current == self._last_control:
                            return await self.status(owner)
                        raise RuntimePending('original_control_unresolved')
                    raise StartWindowRefused('finite_start_window_unavailable')
            stop_marker = self._stop_latch
            try:
                await self._journal.control(request_id, 'start')
                self._last_control = self._control(await self._journal.latest_control())
            except JournalClosing:
                # Capacity/deadline can win after the read-only head preflight.
                # This is known closed admission, not an unknown Start append.
                # Complete the retained closing original without inventing a
                # replacement Start or Stop identity.
                self._stop_requested, self._phase = True, 'pending'
                self._last_failure = 'native_closing_readback_unresolved'
                try:
                    original = self._closing_record(await self._journal.get_closing())
                except Exception:
                    raise RuntimePending('original_control_unresolved') from None
                if original is None:
                    self._phase, self._last_failure = 'pending', 'start_control_unresolved'
                    raise RuntimePending('original_control_unresolved') from None
                self._last_control = self._control(await self._journal.latest_control())
                self._stop_requested, self._phase = True, 'stopping'
                if self._initialized:
                    self._launch(self._stop_model)
                elif self._recovery_task is not None and self._recovery_task.done():
                    self._phase = 'pending'
                raise RuntimeRefused('terminal_run_requires_new_run') from None
            except Exception:
                self._phase, self._last_failure = 'pending', 'start_control_unresolved'
                raise RuntimePending('original_control_unresolved') from None
            self._stop_requested = self._last_control['action'] == 'stop' or stop_marker != self._stop_latch
            if self._initialized and not self._stop_requested:
                self._phase = 'warming_up' if self.runtime.state is None else 'running'
                self._launch(self._run)
        return await self.status(owner)

    async def stop(self, owner, request_id):
        self._authorize(owner); acquisition.uuid(request_id)
        await self.initialize()
        # Latch admission synchronously before the durable control write.
        self._stop_latch += 1
        self._stop_requested = True
        if self._initialized:
            self._phase = 'stopping'
        async with self._control_lock:
            try:
                if self._require_capacity_protocol and (self.runtime.state is not None or self.runtime.pending
                    or self._closing_intent_id is not None):
                    await self._begin_close('owner_stop', request_id)
                else:
                    await self._journal.control(request_id, 'stop')
                self._last_control = self._control(await self._journal.latest_control())
            except Exception:
                self._phase, self._last_failure = 'pending', 'stop_control_unresolved'
                raise RuntimePending('original_control_unresolved') from None
            finally:
                self._wake.set()
            if self._initialized:
                self._launch(self._stop_model)
            elif self._recovery_task is not None and self._recovery_task.done():
                # A closed admission fence does not make a partially verified
                # model safe to use. Exhausted recovery still needs an operator;
                # no background task is available to finish this model Stop.
                self._phase = 'pending'
        return await self.status(owner)

    @staticmethod
    def _start_window_ok(head, elapsed_us=0):
        remaining = head['expires_at_us'] - head['db_now_us']
        return FINITE_START_MIN_US + elapsed_us <= remaining <= FINITE_START_MAX_US

    def _operational(self):
        head, closing = self._native_head, self._closing_original
        # Only age a previous sample for display. Polling must not acquire a
        # native run lock. A local clock can never extend the DB's allowance.
        elapsed_us = (0 if self._head_sample_started_ns is None else
            max(0, time.monotonic_ns() - self._head_sample_started_ns + 999) // 1000)
        remaining_us = None if head is None else max(0, head['expires_at_us'] - head['db_now_us'] - elapsed_us)
        model_stopped = self._initialized and self.runtime.state is not None and self.runtime.state.to_dict()['status'] == 'stopped'
        terminal = closing is not None or (head is not None and head['phase'] != 'open') or model_stopped
        blocked = (not terminal and self._initialized and self._phase in ('idle', 'stopped')
            and head is not None and head['sequence'] == 0 and not self._start_window_ok(head, elapsed_us))
        recovery = None if self._recovery_budget is None else self._recovery_budget.to_dict()
        if recovery is not None:
            recovery['operator_required'] = (self._phase in ('pending', 'failed')
                and (not self._initialized or remaining_us == 0))
        return {'protocol': None if head is None else 18,
            'start_window_blocked': blocked,
            'can_start': self._initialized and not terminal and not blocked and not self.runtime.pending
                and self._closing_intent_id is None and not self._closing and self._phase in ('idle', 'stopped'),
            'terminal': terminal,
            'close_reason': None if closing is None else closing['reason'],
            'capacity': None if head is None else {'accounted_bytes': head['accounted_bytes'],
                'normal_limit': head['normal_limit'], 'reserve_bytes': head['reserve_bytes'],
                'remaining_bytes': max(0, head['normal_limit']-head['accounted_bytes'])},
            'credential_seconds_remaining': None if remaining_us is None else remaining_us // 1_000_000,
            'recovery': recovery}

    def _projection(self):
        if self.runtime.state is None:
            return None
        row = self.runtime.state.to_dict()
        accounts = {item['id']: item for item in row['accounts']}
        open_positions = [item for item in row['positions'] if not item['closed']]
        positions = {item['account_id']: item for item in open_positions}
        quote = row['source']['last_quote']
        price = None if quote is None else quote['price_decimal']
        total = _units(row['reserve'], CASH_SCALE)
        members = []
        for member in row['engine']['members']:
            account = accounts[member['id']]
            equity = _units(account['cash'], CASH_SCALE)
            position = positions.get(member['id'])
            if position is not None and price is not None:
                equity += _units(mark_value(EntryPlan.from_dict(position['entry']), price), CASH_SCALE)
            total += equity
            genome = member['genome']
            members.append({'id': member['id'], 'name': member['name'],
                'generation': genome['generation'], 'ema_fast': int(float.fromhex(genome['ema_fast'])),
                'ema_slow': int(float.fromhex(genome['ema_slow'])), 'cash': account['cash'],
                'initial_cash': account['initial_cash'], 'equity': _text(equity, CASH_SCALE),
                'num_trades': member['num_trades'], 'max_drawdown': member['max_drawdown'],
                'parent_ids': genome['parent_ids']})
        return {'status': row['status'], 'reserve_cash': row['reserve'],
            'total_equity': _text(total, CASH_SCALE), 'population': 8, 'asset': 'SOL/USD',
            'generation': row['engine']['generation'], 'members': members,
            'positions': open_positions, 'last_mark': quote,
            'risk': row['engine']['lifecycle']['risk'],
            'paper_fill': row['engine']['config']['paper_fill'],
            'valuation': 'reference_mark', 'real_money': False}

    async def status(self, owner):
        self._authorize(owner)
        await self.initialize()
        row = None if not self._initialized or self.runtime.state is None else self.runtime.state.to_dict()
        feed_status = self._feed.status() if hasattr(self._feed, 'status') else None
        return {'version': 6, 'owner_id': self.owner_id, 'run_id': self.run_id,
            'phase': self._phase, 'busy': (self._recovery_task is not None and not self._recovery_task.done())
                or (self._task is not None and not self._task.done()),
            'requires_reconciliation': self.runtime.pending or self._phase in {'pending', 'failed'},
            'sequence': self.runtime.sequence if self._initialized else 0,
            'latest_committed_sequence': self.runtime.sequence if self._initialized else 0,
            'recovery_sequence': self.runtime.sequence,
            'revision': None if row is None else row['revision'],
            'generation': 0 if row is None else row['engine']['generation'],
            'epoch': 0 if row is None else row['engine']['lifecycle']['search_epoch'],
            'last_request_id': None if self._last_control is None else self._last_control['request_id'],
            'last_failure': self._last_failure, 'warmup': feed_status,
            'projection': self._projection() if self._initialized else None,
            'operational': self._operational(),
            'profile': {'genes': ['ema_fast', 'ema_slow'], 'population': 8,
                'asset': 'SOL/USD', 'bar_seconds': 900, 'evaluation_seconds': 3600,
                'warmup_minutes': 915, 'interval_seconds': self._interval,
                'cost_assumptions': 'explicit_operator_uncalibrated_scenario',
                'stop_keeps_open_positions_recorded': True, 'real_money': False}}

    async def history(self, owner, after_sequence=0, limit=100):
        self._authorize(owner)
        await self.initialize()
        if not self._initialized:
            raise RuntimeRefused('paper_recovery_in_progress')
        if type(after_sequence) is not int or after_sequence < 0 or type(limit) is not int or not 1 <= limit <= 100:
            raise RuntimeRefused('invalid_history_page')
        if after_sequence > self.runtime.sequence:
            raise RuntimeRefused('invalid_history_page')
        rows = await self._journal.scan(after_sequence=after_sequence, limit=limit)
        records = []
        for entry in rows:
            envelope = entry.to_dict()
            if int(envelope['sequence']) > self.runtime.sequence:
                break
            if int(envelope['sequence']) != after_sequence+len(records)+1:
                raise RuntimeRefused('committed_history_gap')
            from ..research import numeric_wire
            candidate = numeric_wire.decode(envelope['candidate_wire'].encode('utf-8'))
            record = {'sequence': int(envelope['sequence']),
                'kind': candidate['transition']['evidence']['kind'], 'data': candidate['history']}
            if records and len(acquisition.canonical(records+[record])) > 192*1024:
                break
            records.append(record)
        next_sequence = after_sequence + len(records)
        return {'version': 6, 'owner_id': self.owner_id, 'run_id': self.run_id,
            'through_sequence': self.runtime.sequence, 'next_sequence': next_sequence,
            'has_more': next_sequence < self.runtime.sequence, 'records': records}

    async def close(self):
        self._closing = True
        self._wake.set()
        if self._recovery_task is not None:
            if not self._recovery_task.done():
                self._recovery_task.cancel()
            await asyncio.gather(self._recovery_task, return_exceptions=True)
        if self._task is not None:
            if not self._task.done():
                self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
        await self._feed.close()
        if hasattr(self._journal, 'close'):
            await self._journal.close()
