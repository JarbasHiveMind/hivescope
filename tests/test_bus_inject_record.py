"""A ``bus_inject`` record stands for a message on the agent bus, nothing less."""
import pytest
from ovos_bus_client.message import Message

from hivescope import TopologyBuilder
from hivescope.assertions import assert_policy_denied
from hivescope.scenarios import chain_topology

SPEAK, UTTERANCE = "speak", "recognizer_loop:utterance"


@pytest.fixture
def nodes():
    topology = TopologyBuilder()
    master = topology.add_master("M0")
    satellite = topology.add_satellite("S0", master, allowed_types=[SPEAK])
    topology.start_all()
    yield master, satellite
    topology.stop_all()


def injected(master):
    return [(r.msg_type, r.peer) for r in master.recorder.snapshot()
            if r.direction == "bus_inject"]


def test_a_denied_message_has_no_record(nodes):
    master, satellite = nodes
    satellite.send(Message(UTTERANCE, {"utterances": ["hello"]}))

    assert_policy_denied(master, satellite, UTTERANCE, deny_code="acl_disallowed_type")
    assert master.agent_protocol.last_injected(UTTERANCE) is None
    assert injected(master) == []


def test_a_message_that_found_no_agent_bus_has_no_record(nodes):
    master, satellite = nodes

    def unreachable(client=None):
        raise ConnectionError("agent bus is down")

    get_bus = master.agent_protocol.get_bus
    master.agent_protocol.get_bus = unreachable
    satellite.send(Message(SPEAK, {"utterance": "lost"}))
    master.agent_protocol.get_bus = get_bus

    assert injected(master) == []


def test_an_admitted_message_is_recorded_before_the_agent_gets_it(nodes):
    master, satellite = nodes
    at_the_agent = []

    def on_speak(message):
        at_the_agent.append(injected(master))
        client = master.hm_protocol.clients[satellite.peer]
        master.hm_protocol.get_bus(client).emit(Message("agent.reply"))

    master.agent_protocol.bus.on(SPEAK, on_speak)
    satellite.send(Message(SPEAK, {"utterance": "hello"}))

    assert injected(master) == [(SPEAK, satellite.peer)]
    records, = at_the_agent
    assert records == [(SPEAK, satellite.peer)]

    recorded = master.recorder.received(SPEAK, direction="bus_inject")[0].payload
    assert recorded.data == {"utterance": "hello"}
    assert recorded.context["source"] == satellite.peer
    assert master.agent_protocol.last_injected("agent.reply") is not None


def test_the_chain_preset_delivers_an_utterance_to_the_relay():
    topology = chain_topology()
    topology.start_all()
    try:
        relay, satellite = topology.get_relay("R0"), topology.get_satellite("S0")
        satellite.send(Message(UTTERANCE, {"utterances": ["hello"]}))

        assert injected(relay.listener) == [(UTTERANCE, satellite.peer)]
        delivered = relay.listener.agent_protocol.last_injected(UTTERANCE)
        assert delivered.data == {"utterances": ["hello"]}
    finally:
        topology.stop_all()
