"""
In-memory ClientDatabase that avoids any plugin loading or disk I/O.
Implements the same public interface as hivemind_core.database.ClientDatabase
so it can be passed directly to HiveMindListenerProtocol.
"""
import copy
import threading
from typing import Callable, Iterable, Iterator, List, Optional

from hivemind_plugin_manager.database import Client, KeyInUseError


class InMemoryClientDatabase:
    """Drop-in replacement for ClientDatabase backed by a plain dict."""

    def __init__(self):
        self._clients: dict[int, Client] = {}  # keyed by client_id
        # Monotonic client_id source. It must NOT be derived from the size of
        # the dict: delete_client() really removes rows, so `len + 1` reuses a
        # live id after a delete-then-add and makes get_client_by_id ambiguous
        # (the TTL cache refresh on the admission hot path then resolves the
        # wrong client).
        self._next_id: int = 0
        # The loopback event loop reads this store from its own thread while
        # the test thread writes it, so every access to ``_clients`` and
        # ``_next_id`` takes the lock. As with a database plugin, each read
        # returns a copy: a change reaches the store only through a write.
        self._lock = threading.RLock()

    # --- write API ---

    def add_client(self,
                   name: str,
                   key: str = "",
                   admin: bool = False,
                   intent_blacklist: Optional[List[str]] = None,
                   skill_blacklist: Optional[List[str]] = None,
                   message_blacklist: Optional[List[str]] = None,
                   allowed_types: Optional[List[str]] = None,
                   password: Optional[str] = None,
                   can_escalate: bool = True,
                   can_propagate: bool = True,
                   can_broadcast: bool = True) -> bool:
        """Add a client, or update the client that already holds ``key``.

        Field semantics on update (they match hivemind-core's ClientDatabase):

        - An empty ``password`` is IGNORED, not cleared. Use
          :meth:`update_item` with an explicit ``Client`` to clear it.
        - ``allowed_types`` is overwritten whenever it is not ``None``, so
          passing ``[]`` really does revoke a previous whitelist.

        Raises ``ValueError`` for the key ``revoked``, the mark of a revoked
        client.
        """
        if key == "revoked":
            raise ValueError("'revoked' is not an access key, it marks a revoked client")
        with self._lock:
            return self._add_client_locked(
                name, key, admin, intent_blacklist, skill_blacklist,
                message_blacklist, allowed_types, password,
                can_escalate, can_propagate, can_broadcast)

    def _add_client_locked(self, name, key, admin, intent_blacklist,
                           skill_blacklist, message_blacklist, allowed_types,
                           password, can_escalate, can_propagate,
                           can_broadcast) -> bool:
        existing = next(self._rows_with_key(key), None)
        if existing:
            if name:
                existing.name = name
            if intent_blacklist is not None:
                if intent_blacklist:
                    existing.metadata["intent_blacklist"] = list(intent_blacklist)
                else:
                    existing.metadata.pop("intent_blacklist", None)
            if skill_blacklist is not None:
                if skill_blacklist:
                    existing.metadata["skill_blacklist"] = list(skill_blacklist)
                else:
                    existing.metadata.pop("skill_blacklist", None)
            # message_blacklist is removed from the data model (hivemind-core is
            # whitelist-only via allowed_types); accepted for API compat, ignored.
            if allowed_types is not None:
                existing.allowed_types = list(allowed_types)
            existing.is_admin = admin
            if password:
                existing.password = password
            existing.can_escalate = can_escalate
            existing.can_propagate = can_propagate
            existing.can_broadcast = can_broadcast
            return True

        # Per-client OVOS ACL blacklists live in Client.metadata now; the old
        # top-level skill_/intent_blacklist kwargs are deprecated and
        # message_blacklist is removed (hivemind-core is whitelist-only).
        metadata = {}
        if skill_blacklist:
            metadata["skill_blacklist"] = list(skill_blacklist)
        if intent_blacklist:
            metadata["intent_blacklist"] = list(intent_blacklist)

        self._next_id += 1
        client = Client(
            api_key=key,
            name=name,
            client_id=self._next_id,
            is_admin=admin,
            allowed_types=list(allowed_types or []),
            password=password,
            can_escalate=can_escalate,
            can_propagate=can_propagate,
            can_broadcast=can_broadcast,
            metadata=metadata,
        )
        self._clients[client.client_id] = client
        return True

    def update_item(self, client: Client) -> bool:
        """Store ``client`` in the row with its id. As in a database plugin,
        nothing refuses an access key that another row holds."""
        with self._lock:
            self._clients[client.client_id] = copy.deepcopy(client)
            self._next_id = max(self._next_id, client.client_id)
        return True

    def _rows(self) -> List[Client]:
        """The stored objects, by id. Call it with the lock held."""
        return sorted(self._clients.values(), key=lambda c: c.client_id)

    def _rows_with_key(self, api_key: str) -> Iterator[Client]:
        return (c for c in self._rows() if c.api_key == api_key)

    def edit_client(self, client_id: int, change: Callable[[Client], None],
                    api_key: Optional[str] = None) -> Optional[Client]:
        """Call ``change`` with the client while no other thread can write.

        Returns the client, or None when there is no such client or when it
        does not hold ``api_key``. ``last_seen`` is not written, see
        :meth:`touch_client`. Raises ``KeyInUseError`` when ``change`` gives
        it the access key of another client, and ``ValueError`` when
        ``change`` gives it another ``client_id``.
        """
        with self._lock:
            client = self._clients.get(client_id)
            if client is None or api_key not in (None, client.api_key):
                return None
            new = copy.deepcopy(client)
            change(new)
            if new.client_id != client_id:
                raise ValueError("an edit must not change the client_id")
            new.last_seen = client.last_seen
            if new.api_key == "revoked":
                del self._clients[client_id]  # as delete_client does
                return new
            if new.api_key != client.api_key and any(self._rows_with_key(new.api_key)):
                raise KeyInUseError(f"client {client_id} was not changed: "
                                    f"another client holds its new access key")
            self._clients[client_id] = copy.deepcopy(new)
            return new

    def touch_client(self, client_id: int, api_key: str, last_seen: float) -> bool:
        """Set ``last_seen``. Returns False when no such client holds ``api_key``."""
        with self._lock:
            client = self._clients.get(client_id)
            if client is None or client.api_key != api_key:
                return False
            client.last_seen = last_seen
            return True

    def delete_client(self, key: str) -> bool:
        """Revoke a key: each row that holds it is removed, so later lookups
        return None."""
        with self._lock:
            rows = list(self._rows_with_key(key))
            for row in rows:
                del self._clients[row.client_id]
            return bool(rows)

    # --- read API ---

    def get_client_by_api_key(self, api_key: str) -> Optional[Client]:
        with self._lock:
            return copy.deepcopy(next(self._rows_with_key(api_key), None))

    def get_client_by_id(self, client_id: int) -> Optional[Client]:
        """Look a client up by its numeric ``client_id``.

        Part of the ClientDatabase read API: ``resolve_user`` on the
        admission hot path caches the resolved row and, once its TTL
        lapses, re-reads it via ``client_id`` (``refresh`` → this method).
        Without it the cached re-lookup raises and the policy chain fails
        closed with POLICY_ERROR, so the *second* message a satellite
        sends on a long-lived connection (e.g. a second utterance ~16 s
        after the first) is denied "user lookup failed".
        """
        with self._lock:
            return copy.deepcopy(self._clients.get(client_id))

    def refresh(self, client_id: int) -> Optional[Client]:
        """Re-read a single client record (mirrors AbstractDB.refresh)."""
        return self.get_client_by_id(client_id)

    def get_clients_by_name(self, name: str) -> List[Client]:
        with self._lock:
            return [copy.deepcopy(c) for c in self._rows() if c.name == name]

    def total_clients(self) -> int:
        with self._lock:
            return len(self._clients)

    # --- lifecycle ---

    def sync(self):
        pass  # nothing to reload from disk

    def __enter__(self):
        return self

    def __exit__(self, _type, value, traceback):
        pass  # nothing to commit

    def __iter__(self) -> Iterable[Client]:
        with self._lock:
            return iter(copy.deepcopy(self._rows()))

    def __len__(self) -> int:
        with self._lock:
            return len(self._clients)
