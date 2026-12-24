"""InMemoryClientDatabase behaves as a real database plugin.

Each case runs on both, with one expected result, so that a test that passes
on the in-memory database does not hide a failure of a real one.
"""
import copy

import pytest
from hivemind_plugin_manager.database import Client, KeyInUseError
from hivemind_sqlite_database import SQLiteDB

from hivescope.database import InMemoryClientDatabase


class SqliteClients:
    """The methods of hivemind-core's ClientDatabase, on the SQLite plugin."""

    def __init__(self):
        self.db = SQLiteDB()
        self.get_client_by_id = self.db.get_client_by_id
        self.get_client_by_api_key = self.db.get_client_by_api_key
        self.touch_client = self.db.touch_item
        self.refresh = self.db.refresh
        self.update_item = self.db.update_item

    def add_client(self, name, key, allowed_types=None):
        self.db.insert_item(Client(0, key, name=name, allowed_types=allowed_types or []))

    def get_clients_by_name(self, name):
        return self.db.search_by_value("name", name)

    def delete_client(self, key):
        return self.db.delete_item(self.db.get_client_by_api_key(key))

    def edit_client(self, client_id, change, api_key=None):
        old = self.db.get_client_by_id(client_id)
        if old is None or api_key not in (None, old.api_key):
            return None
        new = copy.deepcopy(old)
        change(new)
        assert self.db.replace_item_if_unchanged(old, new)
        return new

    def __iter__(self):
        return iter(self.db)


@pytest.fixture(params=[InMemoryClientDatabase, SqliteClients])
def db(request, tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    db = request.param()
    db.add_client("a", "k1", allowed_types=["t"])
    db.add_client("b", "k2")
    return db


def _live(db):
    return [(c.client_id, c.api_key, c.name, c.allowed_types, c.last_seen)
            for c in db if c.api_key != "revoked"]


A, B = (1, "k1", "a", ["t"], -1), (2, "k2", "b", [], -1)


def _set(**fields):
    return lambda client: client.__dict__.update(fields)


@pytest.mark.parametrize("change, api_key, rows", [
    (_set(name="new"), None, [(1, "k1", "new", ["t"], -1), B]),
    (_set(name="new"), "k1", [(1, "k1", "new", ["t"], -1), B]),
    (_set(name="new"), "other", [A, B]),
    (_set(name="new", last_seen=77.0), None, [(1, "k1", "new", ["t"], -1), B]),
    (_set(last_seen=77.0), None, [A, B]),
    (_set(api_key="k3"), None, [(1, "k3", "a", ["t"], -1), B]),
    (_set(api_key="revoked"), None, [B]),
    (lambda c: c.allowed_types.append("u"), None, [(1, "k1", "a", ["t", "u"], -1), B]),
])
def test_edit_client(db, change, api_key, rows):
    assert (db.edit_client(1, change, api_key) is None) == (api_key == "other")
    assert _live(db) == rows


@pytest.mark.parametrize("fields, error", [
    ({"client_id": 9}, ValueError),
    ({"client_id": 2}, ValueError),
    ({"api_key": "k2"}, KeyInUseError),
])
def test_an_edit_that_is_refused_stores_nothing(db, fields, error):
    with pytest.raises(error):
        db.edit_client(1, _set(name="new", **fields))
    assert _live(db) == [A, B]


def test_edit_client_without_such_a_row(db):
    assert db.edit_client(9, _set(name="new")) is None
    assert _live(db) == [A, B]


@pytest.mark.parametrize("client_id, api_key, touched", [
    (1, "k1", True), (1, "k2", False), (9, "k1", False),
])
def test_touch_client(db, client_id, api_key, touched):
    assert db.touch_client(client_id, api_key, 9.0) is touched
    assert _live(db) == [A[:4] + (9.0,) if touched else A, B]


def test_an_edit_keeps_the_last_seen_of_a_touch(db):
    db.touch_client(1, "k1", 9.0)
    db.edit_client(1, _set(name="new", last_seen=1.0))
    assert _live(db) == [(1, "k1", "new", ["t"], 9.0), B]


READS = [
    lambda db: db.get_client_by_id(1),
    lambda db: db.get_client_by_api_key("k1"),
    lambda db: db.get_clients_by_name("a")[0],
    lambda db: db.refresh(1),
    lambda db: next(iter(db)),
    lambda db: db.edit_client(1, _set(description="d")),
]


@pytest.mark.parametrize("read", READS)
def test_a_read_is_a_copy(db, read):
    client = read(db)

    db.edit_client(1, _set(name="new"))
    db.touch_client(1, "k1", 9.0)
    assert (client.name, client.last_seen) == ("a", -1)

    client.name = "local"
    client.allowed_types.append("local")
    client.metadata["local"] = 1
    assert _live(db) == [(1, "k1", "new", ["t"], 9.0), B]
    assert db.get_client_by_id(1).metadata == {}


def test_the_store_does_not_keep_the_object_of_a_writer(db):
    types = ["t"]
    db.add_client("c", "k3", allowed_types=types)
    types.append("local")
    client = db.get_client_by_id(1)
    client.name = "new"
    db.update_item(client)
    client.name = "local"
    assert _live(db) == [(1, "k1", "new", ["t"], -1), B, (3, "k3", "c", ["t"], -1)]


def test_update_item_replaces_the_row_with_the_same_id(db):
    client = db.get_client_by_id(1)
    client.api_key = "k3"
    db.update_item(client)
    assert db.get_client_by_api_key("k1") is None
    assert _live(db) == [(1, "k3", "a", ["t"], -1), B]


def test_the_id_of_a_revoked_client_is_not_used_again(db):
    assert db.delete_client("k2")
    db.add_client("c", "k2")
    assert _live(db) == [A, (3, "k2", "c", [], -1)]


def test_the_store_does_not_keep_an_object_of_a_change(db):
    types, metadata = ["x"], {"list": [1]}
    saved = db.edit_client(1, _set(allowed_types=types, metadata=metadata))
    for held in (types, metadata["list"], saved.allowed_types, saved.metadata["list"]):
        held.append("local")
    row = db.get_client_by_id(1)
    assert (row.allowed_types, row.metadata) == (["x"], {"list": [1]})


def test_update_item_does_not_keep_nested_metadata(db):
    client = db.get_client_by_id(1)
    client.metadata = {"list": [1]}
    db.update_item(client)
    client.metadata["list"].append("local")
    assert db.get_client_by_id(1).metadata == {"list": [1]}


def test_update_item_with_the_key_of_another_client_keeps_both(db):
    client = db.get_client_by_id(2)
    client.api_key = "k1"
    db.update_item(client)
    assert _live(db) == [A, (2, "k1", "b", [], -1)]
    assert db.get_client_by_api_key("k1").client_id == 1


def test_the_id_after_an_update_item_with_a_higher_id(db):
    db.update_item(Client(7, "k7", name="g"))
    db.add_client("c", "k3")
    assert _live(db) == [A, B, (7, "k7", "g", [], -1), (8, "k3", "c", [], -1)]
