"""The clock of core and of the client moves only when the test says so."""
import threading
import time

import hivemind_bus_client.protocol as client_protocol
import hivemind_core.protocol as core_protocol
import pytest
from hivemind_bus_client.message import HiveMessage, HiveMessageType
from ovos_bus_client.message import Message

from hivescope import FakeClock, Link, RawServer, SatelliteNode


def test_time_stands_still_until_advance():
    with FakeClock() as clock:
        wall, monotonic = core_protocol.time.time(), core_protocol.time.monotonic()
        assert core_protocol.time.time() == wall
        clock.advance(2.5)
        assert core_protocol.time.time() - wall == pytest.approx(2.5)
        assert core_protocol.time.monotonic() - monotonic == pytest.approx(2.5)
        assert core_protocol.time.strftime is time.strftime
    assert core_protocol.time is time and client_protocol.threading is threading


def test_timers_run_in_order_at_the_time_they_are_due():
    ran = []
    with FakeClock() as clock:
        def note(name):
            ran.append((name, clock.monotonic() - start))

        start = clock.monotonic()
        timer = client_protocol.threading.Timer
        timer(3, note, args=("late",)).start()
        timer(1, note, args=("early",)).start()
        cancelled = timer(2, note, args=("never",))
        cancelled.start()
        cancelled.cancel()
        clock.advance(2)
        assert ran == [("early", pytest.approx(1))]
        clock.advance(2)
    assert ran == [("early", pytest.approx(1)), ("late", pytest.approx(3))]


@pytest.mark.clause("AGENT-1/5/6")
def test_a_query_times_out_without_a_wait():
    server = RawServer()
    sat = SatelliteNode.create("S0")
    timeouts = []
    sat.internal_bus.on("hive.query.timeout", timeouts.append)
    began = time.monotonic()
    try:
        with FakeClock() as clock:
            sat.connect(server, link=Link())
            server.handshake()
            sat.send(HiveMessage(HiveMessageType.QUERY, payload=HiveMessage(
                HiveMessageType.BUS, payload=Message(
                    "recognizer_loop:utterance", {"utterances": ["anyone?"]}))))
            clock.advance(sat.slave_protocol.query_timeout - 1)
            assert timeouts == []
            clock.advance(1)
            assert len(timeouts) == 1
    finally:
        sat.cleanup()
        server.cleanup()
    assert time.monotonic() - began < sat.slave_protocol.query_timeout
