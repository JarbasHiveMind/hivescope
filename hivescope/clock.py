"""A clock that a test moves by hand."""
import math
import sys
import threading
import time
from typing import List


class _Overlay:
    """A stand-in for a module, with a few names replaced."""

    def __init__(self, module, **names):
        self.__dict__.update(names)
        self._module = module

    def __getattr__(self, name):
        return getattr(self._module, name)


class _Timer:
    """``threading.Timer`` on a :class:`FakeClock`. It runs in ``advance()``."""

    def __init__(self, clock: "FakeClock", interval, function, args=None, kwargs=None):
        self.interval = interval
        self.daemon = False
        self._clock = clock
        self._call = lambda: function(*(args or []), **(kwargs or {}))

    def start(self) -> None:
        self.due = round(self._clock._elapsed + self.interval, 6)
        self._clock.timers.append(self)

    def cancel(self) -> None:
        if self in self._clock.timers:
            self._clock.timers.remove(self)

    def is_alive(self) -> bool:
        return self in self._clock.timers


class FakeClock:
    """Replaces the clock of hivemind-core and hivemind-bus-client.

    ::

        with FakeClock() as clock:
            ...
            clock.advance(30)

    Inside the block time stands still for each module of the two packages
    that reads ``time.time()``, ``time.monotonic()`` or ``threading.Timer``.
    :meth:`advance` moves it, and runs the timers that become due, in order,
    on the calling thread. Waits on an ``Event``, a ``Queue`` or an event loop
    still take real time.
    """

    PACKAGES = ("hivemind_core", "hivemind_bus_client")

    def __init__(self):
        self.timers: List[_Timer] = []
        self._elapsed = 0.0
        # whole numbers, so that a difference of two readings is not rounded
        self._time = float(math.ceil(time.time()))
        self._monotonic = float(math.ceil(time.monotonic()))
        self._replaced: list = []

    def time(self) -> float:
        return self._time + self._elapsed

    def monotonic(self) -> float:
        return self._monotonic + self._elapsed

    def advance(self, seconds: float) -> None:
        """Move the clock forward and run each timer at the time it is due."""
        end = round(self._elapsed + seconds, 6)
        while True:
            due = min(self.timers, key=lambda t: t.due, default=None)
            if due is None or due.due > end:
                break
            self.timers.remove(due)
            self._elapsed = due.due
            due._call()
        self._elapsed = end

    def __enter__(self) -> "FakeClock":
        fakes = {
            "time": (time, _Overlay(time, time=self.time, monotonic=self.monotonic)),
            "threading": (threading, _Overlay(
                threading, Timer=lambda *a, **kw: _Timer(self, *a, **kw))),
        }
        for name, module in list(sys.modules.items()):
            if name.split(".")[0] in self.PACKAGES:
                for attribute, (real, fake) in fakes.items():
                    if vars(module).get(attribute) is real:
                        setattr(module, attribute, fake)
                        self._replaced.append((module, attribute, real))
        return self

    def __exit__(self, *exc) -> None:
        for module, attribute, real in self._replaced:
            setattr(module, attribute, real)
        self._replaced.clear()
        self.timers.clear()
