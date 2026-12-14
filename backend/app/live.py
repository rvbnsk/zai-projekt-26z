"""In-process fan-out of new measurements to Server-Sent Events subscribers.

Works within a single server process, which is how the API is deployed.
"""

import asyncio

# Each subscriber is an open SSE connection: its event loop and its queue of measurements.
_subscribers: set[tuple[asyncio.AbstractEventLoop, asyncio.Queue]] = set()


def subscribe() -> tuple[asyncio.AbstractEventLoop, asyncio.Queue]:
    subscriber = (asyncio.get_running_loop(), asyncio.Queue())
    _subscribers.add(subscriber)
    return subscriber


def unsubscribe(subscriber: tuple[asyncio.AbstractEventLoop, asyncio.Queue]):
    _subscribers.discard(subscriber)


def publish(measurement: dict):
    """Sends a measurement to every subscriber; safe to call from the threads that run sync endpoints."""
    for loop, queue in list(_subscribers):
        loop.call_soon_threadsafe(queue.put_nowait, measurement)
