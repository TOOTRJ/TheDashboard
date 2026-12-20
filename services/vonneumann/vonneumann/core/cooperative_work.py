"""Drive shared proof steps without changing their result or exception types.

Step generators yield ``None`` only at boundaries where their local work can be
paused. Their return value is the completed proof result. Synchronous callers
drain the same steps; recovery callers can schedule other tasks and check the
same cumulative budget between steps. Callers own validation and publication.
"""
from __future__ import annotations

import asyncio
from collections.abc import Callable, Generator
from typing import TypeVar

T = TypeVar('T')


def run_sync(work: Generator[None, None, T]) -> T:
    try:
        while True:
            try:
                boundary = next(work)
            except StopIteration as completed:
                return completed.value
            if boundary is not None:
                raise ValueError('proof_work_boundary_invalid')
    finally:
        work.close()


async def run_async(work: Generator[None, None, T], *,
                    check: Callable[[], None] | None = None) -> T:
    """Schedule at actual inner boundaries; close nested work on cancellation.

    ``check`` is synchronous and uses the caller's existing stopwatch/accounting.
    This driver neither starts a budget nor charges a native read a second time.
    A check after completion can reject a late result; callers must keep partial
    restored state private and publish only after all required work succeeds.
    """
    try:
        while True:
            if check is not None:
                check()
            try:
                boundary = next(work)
            except StopIteration as completed:
                if check is not None:
                    check()
                return completed.value
            if boundary is not None:
                raise ValueError('proof_work_boundary_invalid')
            if check is not None:
                check()
            await asyncio.sleep(0)
    finally:
        work.close()
