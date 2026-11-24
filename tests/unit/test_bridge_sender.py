"""A fatal Kafka handle must leave every unacknowledged row available for replay."""

import sqlite3
from unittest.mock import Mock

import pytest
from confluent_kafka import KafkaError, KafkaException

from emtra_common.config import load_cloud
from services.bridge.__main__ import Sender
from services.bridge.core import Outbox


@pytest.mark.parametrize("failure", ["produce", "poll", "error_cb", "flush"])
def test_sender_replays_only_unconfirmed_rows(failure):
    outbox = Outbox(sqlite3.connect(":memory:"))
    ids = ["one", "two", "three", "four"]
    for mid in ids:
        outbox.add(mid, "emtra.arrivals.v1", "19:0", mid.encode())
    outbox.mark_sent = Mock(wraps=outbox.mark_sent)
    old, new = Mock(), Mock()
    factory = Mock(side_effect=[old, new])
    sender = Sender(load_cloud().bridge, outbox, "unused", producer_factory=factory)
    fatal = KafkaError(KafkaError.INVALID_PRODUCER_EPOCH, fatal=True)
    pending = []

    def produce(topic, key, value, on_delivery):
        if failure == "produce" and value == b"three":
            pending.pop(0)(None, None)
            raise KafkaException(KafkaError(KafkaError._FATAL))
        pending.append(on_delivery)

    def poll(timeout):
        pending.pop(0)(None, None)
        if failure == "error_cb":
            factory.call_args.args[0]["error_cb"](fatal)
        elif failure == "poll":
            raise KafkaException(fatal)
        elif failure == "flush":
            pending.pop(0)(KafkaError(KafkaError._MSG_TIMED_OUT), None)

    old.produce.side_effect = produce
    old.poll.side_effect = poll
    old.flush.side_effect = KafkaException(fatal)
    sender.step(0)
    if failure == "flush":
        sender.step(0)

    old.purge.assert_called_once_with(blocking=False)
    assert factory.call_count == 2 and sender.producer_restarts == 1
    assert (sender.handed_upto, sender.in_flight) == (0, 0)
    assert [r.msg_id for r in outbox.pending(10)] == ids[1:]
    sender.step(0)
    retried = new.produce.call_args_list
    assert [call.kwargs["value"].decode() for call in retried] == ids[1:]
    assert outbox.depth() == 3  # enqueueing on the replacement is still not a confirmation
    for call in retried:
        call.kwargs["on_delivery"](None, None)
    sender.step(0)
    assert outbox.depth() == sender.in_flight == 0
    assert [mid for call in outbox.mark_sent.call_args_list for mid in call.args[0]] == ids
