"""Bounded child progress and parent-side prefix evidence for the recovery probe.

The final result keeps the original schema and its own 64 KiB reserve. Progress
is a closed set of scalar fields. A snapshot can never establish acceptance.
"""
import json
import math
import time

MAX_SECONDS = 900
MAX_HEALTH = MAX_SECONDS // 5 + 1  # periodic requests and one final request
MAX_STATUS = MAX_SECONDS // 20
MAX_PROGRESS = 1 + 2 * MAX_HEALTH + MAX_STATUS + 1  # construction and verification
FRAME_BYTES = 448
RESULT_BYTES = 65536
MAX_STREAM = 262144
MAX_EVENTS = 512
HEALTH_BEGIN = 'health_request_begin'
HEALTH_END = 'health_request_complete'
STAGES = ('canonical_construction', 'service_recovery', HEALTH_BEGIN, HEALTH_END, 'final_verification')
FORMAT = 'recovery-progress-v2'
PREVIOUS_RUNTIME = 'a40ff2fefc4e46ba775c675c891df341687ef17f9c26238de024ddfd1707807e'
PREVIOUS_PACKAGE = '280991be94f37cd8ae1136a9471bafae3137c50449b6ee2189518018b4d0474e'


def require(ok):
    if not ok:
        raise ValueError('invalid_recovery_progress')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def uint(value, limit):
    require(type(value) is int and 0 <= value <= limit)
    return value


def microseconds(value):
    require(type(value) in (float, int) and math.isfinite(value) and 0 <= value <= MAX_SECONDS)
    return math.ceil(value * 1_000_000)


def validate(frame):
    require(type(frame) is dict and set(frame) == {
        'event', 'format', 'stage', 'elapsed_seconds', 'validated_counts',
        'health_attempts', 'health_successes', 'health_max_us', 'lag_max_us',
        'proof_pages', 'proof_active_us', 'proof_max_us', 'proof_total_us'})
    require(frame['format'] == FORMAT and frame['event'] == 'progress' and frame['stage'] in STAGES)
    microseconds(frame['elapsed_seconds'])
    counts = frame['validated_counts']
    require(type(counts) is dict and set(counts) == {
        'verified_entries', 'recipe_originals', 'retained_rolling_marks'})
    uint(counts['verified_entries'], 423)
    for name in ('recipe_originals', 'retained_rolling_marks'):
        uint(counts[name], 2**31 - 1)
    attempts = uint(frame['health_attempts'], MAX_HEALTH)
    successes = uint(frame['health_successes'], MAX_HEALTH)
    require(attempts - successes == int(frame['stage'] == HEALTH_BEGIN))
    if frame['stage'] == HEALTH_END:
        require(attempts > 0)
    uint(frame['proof_pages'], 423)
    require(frame['proof_pages'] <= counts['verified_entries'])
    if frame['proof_active_us'] is not None:
        uint(frame['proof_active_us'], MAX_SECONDS * 1_000_000)
    for name in ('health_max_us', 'lag_max_us', 'proof_max_us', 'proof_total_us'):
        uint(frame[name], MAX_SECONDS * 1_000_000)
    require(frame['proof_max_us'] <= frame['proof_total_us'])
    require(len(canonical(frame)) + 1 <= FRAME_BYTES)


class Progress:
    """Consume the probe's existing event arguments without forwarding rich context."""
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.active = None
        self.pages = 0
        self.longest = self.total = 0.0
        self.frames = 0
        self.entries = self.recipes = self.marks = 0
        self.attempts = self.successes = self.max_health = self.max_lag = 0

    def timed_restore(self, restore):
        """Wrap only the trial instance. Forward its exact arguments and checks."""
        async def measured(*args, **kwargs):
            require(self.active is None)
            self.active = self.clock()
            try:
                result = await restore(*args, **kwargs)
                duration = self.clock() - self.active
                self.pages += 1
                self.longest = max(self.longest, duration)
                self.total += duration
                return result
            finally:
                self.active = None
        return measured

    def frame(self, stage, elapsed, counts, observation=None):
        require(self.frames < MAX_PROGRESS)
        if stage in (HEALTH_BEGIN, HEALTH_END):
            attempt = observation['health_attempt']
            done = stage == HEALTH_END
            require(attempt['ordinal'] == counts['health_attempt_ordinal'] == self.successes + 1)
            require(attempt['outcome'] == ('validated_success' if done else 'awaiting'))
            require(self.attempts == self.successes + int(done))
            self.attempts = attempt['ordinal']
            if done:
                self.successes += 1
                self.max_health = max(self.max_health, microseconds(attempt['request_seconds']))
            require(self.successes == counts['validated_health_successes'])
            counts = attempt['context_after' if done else 'context_before']
            self.max_lag = max(self.max_lag, microseconds(counts['loop_lag'].get('max_lag_seconds', 0)))
        if stage != 'canonical_construction':
            self.entries = counts['verified_entries']
            self.recipes = counts['recipe_originals']
            self.marks = counts['retained_rolling_marks']
        row = {
            'event': 'progress', 'format': FORMAT, 'stage': stage, 'elapsed_seconds': elapsed,
            'validated_counts': {'verified_entries': self.entries, 'recipe_originals': self.recipes,
                                 'retained_rolling_marks': self.marks},
            'health_attempts': self.attempts, 'health_successes': self.successes,
            'health_max_us': self.max_health, 'lag_max_us': self.max_lag,
            'proof_pages': self.pages, 'proof_max_us': microseconds(self.longest),
            'proof_total_us': microseconds(self.total),
            'proof_active_us': None if self.active is None else microseconds(self.clock()-self.active),
        }
        validate(row)
        self.frames += 1
        return row


def snapshot(events, *, incomplete_tail=False):
    """Use complete records only. Persist this in the bound process receipt."""
    latest = None
    high = frames = attempts = successes = max_health = max_lag = 0
    previous = 0
    result_seen = False
    for event in events:
        require(not result_seen)
        if event['event'] == 'result':
            result_seen = True
            continue
        validate(event)
        require(latest is None or latest['stage'] != 'final_verification')
        require(latest is None or event['stage'] != 'canonical_construction')
        if latest:
            for key in ('proof_pages', 'proof_max_us', 'proof_total_us'):
                require(latest[key] <= event[key])
        frames += 1
        require(frames <= MAX_PROGRESS and event['elapsed_seconds'] >= previous)
        previous = event['elapsed_seconds']
        high = max(high, event['validated_counts']['verified_entries'])
        attempts += int(event['stage'] == HEALTH_BEGIN)
        successes += int(event['stage'] == HEALTH_END)
        require(attempts == event['health_attempts'] and successes == event['health_successes'])
        require(event['health_max_us'] >= max_health and event['lag_max_us'] >= max_lag)
        max_health, max_lag = event['health_max_us'], event['lag_max_us']
        latest = event
    return {'format': FORMAT, 'progress_frames': frames, 'latest_progress': latest,
            'highest_observed_entries': high if latest else None,
            'active_health_ordinal': attempts if attempts > successes else None,
            'incomplete_tail': incomplete_tail, 'result_seen': result_seen,
            'progress_suppression_enabled': False,
            'observed_prefix_only': True}


def process_snapshot(events, stdout):
    # Diagnostic failure must never skip the supervisor's finally/cleanup path.
    try:
        require(stdout.count(b'\n') == len(events))
        return snapshot(events, incomplete_tail=bool(stdout and not stdout.endswith(b'\n')))
    except (KeyError, TypeError, ValueError, OverflowError):
        return {'format': FORMAT, 'invalid_progress': True, 'observed_prefix_only': True}


def verify_snapshot(events, stored):
    expected = snapshot(events)
    require(canonical(expected) == canonical(stored))
    require(expected['result_seen'] and expected['latest_progress'] is not None)
    require(events[0]['stage'] == 'canonical_construction')
    require(expected['active_health_ordinal'] is None)
    counts = expected['latest_progress']
    require(counts['stage'] == 'final_verification')
    require(counts['health_successes'] > 0)
    require(counts['proof_active_us'] is None and counts['proof_pages'] == 423)
    require(counts['health_successes'] == events[-1]['http']['health_samples'])
    require(counts['health_max_us'] == microseconds(events[-1]['http']['max_health_seconds']))
    require(counts['validated_counts']['verified_entries'] == events[-1]['validated_counts']['verified_entries'])
