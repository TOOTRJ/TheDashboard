"""Immutable source recipes reconstructed through public original-byte parsers.

Recipe digests and original database rows are inputs to an authenticated reader,
not substitutes for that authentication.  No state object is reconstructed by
casting a database dictionary into one of the kernel's sealed source classes.
"""
from __future__ import annotations

import asyncio
import hashlib
from dataclasses import asdict, dataclass

from ..market import provider_acquisition_v3 as acquisition
from ..market import provider_derivation_v3 as derivation
from ..market import prospective_source_v3 as source
from .prospective_runtime import RuntimeRefused, _encoded, _decoded
from .cooperative_work import run_sync, run_async

FORMAT = 'dashboard-prospective-source-recipe-v1'
MAX_RECIPE_BYTES = 8 * 1024 * 1024


def _require(condition):
    if not condition:
        raise RuntimeRefused('invalid_original_source_recipe')


@dataclass(frozen=True, slots=True)
class SourceRecipe:
    wire: bytes

    def __post_init__(self):
        run_sync(self.validate_steps())

    def validate_steps(self):
        value = yield from self.to_dict_steps()
        _require(type(value) is dict and set(value) == {'format', 'kind', 'sha256', 'inputs'}
            and value['format'] == FORMAT and value['kind'] in {'mark', 'history', 'series'})
        acquisition.digest(value['sha256'])
        return value

    @classmethod
    def parse_steps(cls, wire):
        # Validate through exactly the constructor's proof, without draining it
        # synchronously inside a cooperative caller.
        recipe = object.__new__(cls)
        object.__setattr__(recipe, 'wire', wire)
        yield from recipe.validate_steps()
        return recipe

    def to_dict_steps(self):
        wire = self.wire
        value = yield from acquisition.read_json_steps(wire, MAX_RECIPE_BYTES, exact=True)
        _require(self.wire == wire)
        return value

    def to_dict(self):
        return run_sync(self.to_dict_steps())

    @property
    def kind(self):
        return self.to_dict()['kind']

    @property
    def sha256(self):
        return self.to_dict()['sha256']


def _recipe_steps(kind, artifact, inputs):
    artifact_wire = artifact.wire
    digest = hashlib.sha256(artifact_wire).hexdigest()
    wire = yield from acquisition.canonical_steps({'format': FORMAT, 'kind': kind,
        'sha256': digest, 'inputs': inputs})
    recipe = yield from SourceRecipe.parse_steps(wire)
    _require(artifact.wire == artifact_wire)
    return recipe


def mark_recipe_steps(price, genesis, block_time, binding, clock, reference):
    """Preserve all three original capsule wires, including original raw bodies."""
    observed = derivation.derive_observation(price, genesis, block_time, binding, clock,
        observation_id=reference.observation_id)
    acquisition.require(type(reference) is source.RecordReference)
    capsules = tuple((item, item.wire, item.raw_body) for item in (price, genesis, block_time))
    supplied_binding, supplied_clock, supplied_reference = binding, clock, reference
    binding_pin, clock_pin, reference_pin = asdict(binding), asdict(clock), asdict(reference)
    binding = acquisition.IssuerBinding(**binding_pin)
    clock = acquisition.ClockBound(**clock_pin)
    reference = source.RecordReference(**reference_pin)
    yield
    mark = yield from source.capture_mark_steps(observed, reference)
    data = asdict(binding)
    data['endpoint_bindings'] = [list(pair) for pair in binding.endpoint_bindings]
    inputs = {'binding': data, 'clock': _encoded(asdict(clock)),
        'reference': _encoded(asdict(reference)),
        'capsules': [wire.decode('utf-8') for _, wire, _ in capsules]}
    recipe = yield from _recipe_steps('mark', mark, inputs)
    _require(all(item.wire == wire and item.raw_body == body for item, wire, body in capsules)
        and asdict(supplied_binding) == binding_pin and asdict(supplied_clock) == clock_pin
        and asdict(supplied_reference) == reference_pin)
    return mark, recipe


def history_recipe_steps(marks, reference, *, previous=None):
    """Retain the exact complete inventory plus its original completion clock."""
    marks = tuple(marks)
    acquisition.require(type(reference) is source.SealReference
        and all(type(mark) is source.SourceMark for mark in marks)
        and (previous is None or type(previous) is source.SampledHistory))
    mark_pins = tuple((mark, mark.wire) for mark in marks)
    mark_digests = [hashlib.sha256(wire).hexdigest() for _, wire in mark_pins]
    supplied_reference = reference
    reference_pin = asdict(reference)
    reference = source.SealReference(**reference_pin)
    previous_wire = None if previous is None else previous.wire
    previous_digest = None if previous_wire is None else hashlib.sha256(previous_wire).hexdigest()
    frozen = yield from source.freeze_records_steps(marks, reference)
    history = yield from source.derive_sampled_history_steps(frozen, previous=previous,
        expected_previous_sha256=previous_digest)
    recipe = yield from _recipe_steps('history', history, {
        'marks': mark_digests, 'reference': _encoded(asdict(reference)),
        'previous_history_sha256': previous_digest})
    _require(all(mark.wire == wire for mark, wire in mark_pins)
        and asdict(supplied_reference) == reference_pin
        and (previous is None or previous.wire == previous_wire))
    return history, recipe


def series_recipe_steps(history):
    acquisition.require(type(history) is source.SampledHistory)
    history_wire = history.wire
    history_digest = hashlib.sha256(history_wire).hexdigest()
    series = yield from source.derive_close_series_steps(history, expected_history_sha256=history_digest)
    recipe = yield from _recipe_steps('series', series, {'history_sha256': history_digest})
    _require(history.wire == history_wire)
    return series, recipe


def mark_recipe(price, genesis, block_time, binding, clock, reference):
    return run_sync(mark_recipe_steps(price, genesis, block_time, binding, clock, reference))


def history_recipe(marks, reference, *, previous=None):
    return run_sync(history_recipe_steps(marks, reference, previous=previous))


def series_recipe(history):
    return run_sync(series_recipe_steps(history))


class SourceRecipeReader:
    """Scope-pinned original reconstruction with bounded caller-managed retention.

    Async resolutions serialize on this reader. A sync/cooperative resolution,
    clear, or retain attempted during active work refuses rather than confusing
    a concurrent dependency with a cycle or evicting an in-flight proof.
    """
    def __init__(self, owner_id, run_id, read_original):
        acquisition.uuid(owner_id); acquisition.uuid(run_id)
        self.owner_id, self.run_id = owner_id, run_id
        self._read_original = read_original
        self._cache, self._cache_pins, self._active = {}, {}, set()
        self._resolve_lock = asyncio.Lock()

    def clear_cache(self):
        _require(not self._active)
        self._cache.clear(); self._cache_pins.clear()

    def retain(self, dependencies):
        """Release derived objects while keeping all original recipes durable."""
        _require(not self._active and type(dependencies) is set)
        self._cache = {key: value for key, value in self._cache.items() if key in dependencies}
        self._cache_pins = {key: value for key, value in self._cache_pins.items() if key in dependencies}

    @property
    def cached_count(self):
        return len(self._cache)

    def __call__(self, kind, sha256):
        return run_sync(self.resolve_steps(kind, sha256))

    def _discard_new(self, retained):
        self._cache = {key: value for key, value in self._cache.items() if key in retained}
        self._cache_pins = {key: value for key, value in self._cache_pins.items() if key in retained}

    async def resolve_async(self, kind, sha256, *, check=None):
        async with self._resolve_lock:
            retained = set(self._cache)
            try:
                artifact = await run_async(self.resolve_steps(kind, sha256), check=check)
                _require(artifact.wire == self._cache_pins[kind, sha256][0])
                return artifact
            except BaseException:
                # Includes the driver's final check after generator completion.
                self._discard_new(retained)
                raise

    def resolve_steps(self, kind, sha256):
        _require(not self._active)
        retained = set(self._cache)
        try:
            return (yield from self._resolve_steps(kind, sha256))
        except BaseException:
            # A cancelled/failed root proof publishes no new derived cache.
            self._discard_new(retained)
            raise

    def _resolve_steps(self, kind, sha256):
        _require(kind in {'mark', 'history', 'series'})
        acquisition.digest(sha256)
        key = kind, sha256
        original = self._read_original(kind, sha256)
        _require(type(original) is bytes)
        if key in self._cache:
            artifact = self._cache[key]
            artifact_wire, recipe_wire = self._cache_pins[key]
            _require(artifact.wire == artifact_wire and original == recipe_wire)
            return artifact
        _require(key not in self._active)
        self._active.add(key)
        try:
            recipe = yield from SourceRecipe.parse_steps(original)
            value = yield from recipe.to_dict_steps()
            _require((value['kind'], value['sha256']) == key)
            inputs = value['inputs']
            _require(type(inputs) is dict)
            if kind == 'mark':
                _require(set(inputs) == {'binding', 'clock', 'reference', 'capsules'})
                binding_data = dict(inputs['binding'])
                binding_data['endpoint_bindings'] = tuple(tuple(pair) for pair in binding_data['endpoint_bindings'])
                binding = acquisition.IssuerBinding(**binding_data)
                _require((binding.owner_id, binding.run_id) == (self.owner_id, self.run_id)
                    and type(inputs['capsules']) is list and len(inputs['capsules']) == 3)
                capsules = []
                for raw in inputs['capsules']:
                    capsules.append((yield from acquisition.decode_capsule_steps(raw.encode('utf-8'), binding)))
                    yield
                artifact, replay = yield from mark_recipe_steps(*capsules, binding,
                    acquisition.ClockBound(**_decoded(inputs['clock'])),
                    source.RecordReference(**_decoded(inputs['reference'])))
            elif kind == 'history':
                _require(set(inputs) == {'marks', 'reference', 'previous_history_sha256'}
                    and type(inputs['marks']) is list and len(inputs['marks']) <= 5000)
                previous = inputs['previous_history_sha256']
                previous = None if previous is None else (yield from self._resolve_steps('history', previous))
                marks = []
                for digest in inputs['marks']:
                    marks.append((yield from self._resolve_steps('mark', digest)))
                    yield
                reference = source.SealReference(**_decoded(inputs['reference']))
                _require((reference.owner_id, reference.run_id) == (self.owner_id, self.run_id))
                artifact, replay = yield from history_recipe_steps(marks, reference, previous=previous)
            else:
                _require(set(inputs) == {'history_sha256'})
                history = yield from self._resolve_steps('history', inputs['history_sha256'])
                artifact, replay = yield from series_recipe_steps(history)
            _require(artifact.sha256 == sha256 and replay.wire == recipe.wire
                and self._read_original(kind, sha256) == original)
            self._cache[key] = artifact
            self._cache_pins[key] = artifact.wire, original
            return artifact
        finally:
            self._active.remove(key)


class SourceRecipeStore:
    """Async durable recipe operations plus the pure model's synchronous reader.

    The SQL journal owns authentication, immutable insert and readback.  This
    facade only caches originals that it has read back and checked byte for byte.
    Inventory pages can be smaller than requested; an empty page ends the scan.
    """
    def __init__(self, journal, owner_id, run_id):
        self._journal = journal
        self._wires, self._order, self._sequence = {}, {}, 0
        self._lock = asyncio.Lock()
        self._recovery_budget = None
        self.reader = SourceRecipeReader(owner_id, run_id,
            lambda kind, sha256: self._wires[(kind, sha256)])

    def set_recovery_budget(self, budget):
        self._recovery_budget = budget

    def _check(self):
        if self._recovery_budget is not None:
            self._recovery_budget.check()

    async def restore(self):
        async with self._lock:
            while True:
                if self._recovery_budget is not None:
                    self._recovery_budget.check()
                rows = await self._journal.artifact_inventory(after_sequence=self._sequence, limit=100)
                if self._recovery_budget is not None:
                    self._recovery_budget.check(pages=1, bytes=sum(len(row['wire']) for row in rows))
                if not rows:
                    break
                for row in rows:
                    # SQL identity allocation is global and nontransactional;
                    # rolled-back inserts or another scoped run may leave gaps.
                    sequence, original = row['sequence'], row['wire']
                    key = row['kind'], row['sha256']
                    _require(type(sequence) is int and sequence > self._sequence)
                    recipe = await run_async(SourceRecipe.parse_steps(original), check=self._check)
                    value = await run_async(recipe.to_dict_steps(), check=self._check)
                    _require((value['kind'], value['sha256']) == key
                        and (key not in self._wires or self._wires[key] == recipe.wire))
                    self._wires[key], self._order[key] = recipe.wire, sequence
                    self._sequence = sequence
                    await asyncio.sleep(0)

    async def put(self, kind, sha256, wire):
        recipe = await run_async(SourceRecipe.parse_steps(wire), check=self._check)
        value = await run_async(recipe.to_dict_steps(), check=self._check)
        _require((value['kind'], value['sha256']) == (kind, sha256))
        original = await self._journal.put_artifact(kind, sha256, wire)
        _require(type(original) is bytes and original == wire)
        old = self._wires.get((kind, sha256))
        _require(old is None or old == original)
        self._wires[kind, sha256] = original
        return original

    async def get(self, kind, sha256):
        original = await self._journal.get_artifact(kind, sha256)
        if original is None:
            return None
        recipe = await run_async(SourceRecipe.parse_steps(original), check=self._check)
        value = await run_async(recipe.to_dict_steps(), check=self._check)
        _require((value['kind'], value['sha256']) == (kind, sha256))
        old = self._wires.get((kind, sha256))
        _require(old is None or old == original)
        self._wires[kind, sha256] = original
        return original

    async def scan(self, kind):
        _require(kind in {'mark', 'history', 'series'})
        await self.restore()
        keys = sorted((key for key in self._wires if key[0] == kind),
            key=lambda key: self._order.get(key, 2**63))
        return [(digest, self._wires[(role, digest)]) for role, digest in keys]
