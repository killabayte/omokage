"""Omokage · Local, versioned memory for Kurama projects and personal cases."""
from contextlib import contextmanager
from datetime import datetime, timezone, date
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class MemoryInputError(ValueError):
    """An operator-facing error containing no input data."""


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def setting(suffix):
    """Prefer current settings and retain both earlier names for existing users."""
    for prefix in ("OMOKAGE", "KUEBIKO", "KIOKU"):
        key = f"{prefix}_{suffix}"
        if key in os.environ:
            return os.environ[key]
    return None


def password():
    fd = setting("KEY_FD")
    if fd:
        if int(fd) < 3:
            raise MemoryInputError("Use a separate passphrase descriptor >= 3")
        with os.fdopen(os.dup(int(fd)), "rb") as stream:
            secret = stream.readline(4097).rstrip(b"\r\n")
    else:
        if not sys.stderr.isatty():
            raise MemoryInputError("Use a private terminal or OMOKAGE_KEY_FD")
        secret = getpass.getpass("Omokage passphrase: ").encode()
    if not 12 <= len(secret) <= 4096:
        raise MemoryInputError("Expected 12 to 4096 passphrase bytes")
    return secret


def label(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value):
        raise MemoryInputError("Use an opaque alphanumeric identifier")
    return value


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise MemoryInputError("Expected nonempty text")
    return value.strip()


def vault_home(*, project=False):
    configured = setting("HOME")
    if configured is not None:
        if not configured:
            raise MemoryInputError("Specify a nonempty vault directory")
        return Path(configured).expanduser()
    base = Path.home()/".local/state"
    locations = [base/name for name in ("omokage", "kuebiko", "kioku")]
    if project:
        return locations[0]
    existing = [path for path in locations if os.path.lexists(path/"vault.sqlite")]
    if len(existing) > 1:
        raise MemoryInputError("Multiple vaults found. Select one with OMOKAGE_HOME")
    return existing[0] if existing else locations[0]


@contextmanager
def vault(scope, secret, initialize=False, *, project=False, readonly=False):
    """Serialize updates. Only ciphertext and opaque scope names reach SQLite."""
    label(scope)
    home = vault_home(project=project)
    if initialize:
        home.mkdir(mode=0o700, parents=True, exist_ok=True)
    if home.is_symlink() or home.stat().st_mode & 0o077 or home.stat().st_uid != os.getuid():
        raise MemoryInputError("OMOKAGE_HOME must be a private directory you own (0700)")
    db = home/("projects.sqlite" if project else "vault.sqlite")
    if db.is_symlink():
        raise MemoryInputError("Refusing linked database")
    mode = "ro" if readonly else ("rwc" if initialize else "rw")
    conn = sqlite3.connect(db.absolute().as_uri() + "?mode=" + mode, uri=True,
                           timeout=10, isolation_level=None)
    try:
        conn.execute("BEGIN" if readonly else "BEGIN IMMEDIATE")
        if initialize:
            conn.execute("CREATE TABLE IF NOT EXISTS scopes (name TEXT PRIMARY KEY, salt BLOB, payload BLOB)")
        row = conn.execute("SELECT salt,payload FROM scopes WHERE name=?", (scope,)).fetchone()
        if bool(row) == initialize:
            raise MemoryInputError("Scope already exists" if row else "Unknown scope. Initialize it first.")
        salt = row[0] if row else os.urandom(16)
        key = hashlib.scrypt(secret, salt=salt, n=2**16, dklen=32, r=8, p=1, maxmem=128*1024**2)
        cipher = AESGCM(key)
        # V1 authenticated data is part of the on-disk format, independent of branding.
        aad = (("omokage-project-v1/" if project else "kioku-v1/")+scope).encode()
        try:
            raw = cipher.decrypt(row[1][:12], row[1][12:], aad) if row else None
        except InvalidTag:
            raise MemoryInputError("Wrong passphrase or damaged vault") from None
        empty = {"facts": {}} if project else {"cases": {}, "facts": {}}
        state = json.loads(raw) if raw is not None else empty
        yield state
        if readonly:
            return
        encoded = json.dumps(state, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
        if raw != encoded:
            nonce = os.urandom(12)
            conn.execute("INSERT OR REPLACE INTO scopes VALUES(?,?,?)",
                         (scope, salt, nonce+cipher.encrypt(nonce, encoded, aad)))
        conn.commit()
    finally:
        conn.close()


def remember(state, data, today):
    key = label(data["key"])
    expires = date.fromisoformat(data["expires"]) if data.get("expires") else None
    if expires and expires < today:
        raise MemoryInputError("New fact is already expired")
    versions = state["facts"].setdefault(key, [])
    item = dict(value=text(data["value"]), source=text(data["source"]), recorded=stamp(),
                confirmed=data.get("confirmed") is True, expires=str(expires) if expires else None,
                version=len(versions)+1)
    versions.append(item)
    return {"key": key, "version": len(versions), "confirmed": item["confirmed"]}


def valid(item, today):
    return item["confirmed"] and (not item["expires"] or date.fromisoformat(item["expires"]) >= today)


def recall(state, query, today):
    words = query.casefold().split()
    result = {}
    for key, versions in state["facts"].items():
        row = versions[-1]
        if valid(row, today) and all(w in (key+" "+row["value"]).casefold() for w in words):
            result[key] = row
    return result


# Project memory is an opt-in, local interface. The operator owns the key.
READERS = frozenset({"shinobi", "shogun", "niten"})
MAX_FACTS = 5
MAX_BYTES = 4096


def fields(data, required):
    if not isinstance(data, dict) or data.keys() != set(required):
        raise MemoryInputError("Check the required and allowed fields for this operation")


def revision(number, minimum=1):
    if type(number) is not int or number < minimum:
        raise MemoryInputError("Expected an integer revision")
    return number


def latest(state, key, version):
    rows = state["facts"].get(label(key), [])
    if not rows or rows[-1]["version"] != revision(version):
        raise MemoryInputError("Missing or superseded revision")
    return rows[-1]


def propose(state, data, today):
    fields(data, ("key", "base", "value", "source", "readers", "expires"))
    key = label(data["key"])
    rows = state["facts"].get(key, [])
    if revision(data["base"], 0) != len(rows):
        raise MemoryInputError("Stale base revision. Review the current history")
    readers = data["readers"]
    if (not isinstance(readers, list) or not readers or len(readers) > len(READERS)
            or not all(isinstance(r, str) and r in READERS for r in readers)
            or len(set(readers)) != len(readers)):
        raise MemoryInputError("Choose distinct readers from shinobi, shogun and niten")
    expires = date.fromisoformat(data["expires"])
    if expires < today:
        raise MemoryInputError("Proposal has expired")
    value, source = text(data["value"]), text(data["source"])
    if len(value.encode()) > 1024 or len(source.encode()) > 256:
        raise MemoryInputError("Use a short fact and an opaque source reference")
    row = dict(value=value, source=source, version=len(rows)+1, recorded=stamp(),
               readers=sorted(readers), expires=str(expires), status="pending")
    state["facts"].setdefault(key, []).append(row)
    return {"key": key, "version": row["version"], "status": row["status"]}


def decide(state, data, today, action):
    fields(data, ("key", "version"))
    key = data["key"]
    row = latest(state, key, data["version"])
    if action == "confirm":
        if row["status"] != "pending" or row["expires"] < str(today):
            raise MemoryInputError("Only a current, pending proposal can be confirmed")
        row["status"] = "confirmed"
        row["confirmed_at"] = stamp()
    elif action == "revoke":
        if row["status"] == "revoked":
            raise MemoryInputError("Revision already revoked")
        row["status"] = "revoked"
        row["revoked_at"] = stamp()
    else:
        raise MemoryInputError("Unknown decision")
    return {"key": key, "version": row["version"], "status": row["status"]}


def packet(state, scope, data, today):
    fields(data, ("reader", "versions"))
    reader, versions = data["reader"], data["versions"]
    if not isinstance(reader, str) or reader not in READERS:
        raise MemoryInputError("This reader cannot receive project memory")
    if not isinstance(versions, dict) or not 1 <= len(versions) <= MAX_FACTS:
        raise MemoryInputError("Select one to five exact revisions")
    items = []
    for key in sorted(versions):
        row = latest(state, key, versions[key])
        if (row["status"] != "confirmed" or row["expires"] < str(today)
                or reader not in row["readers"]):
            raise MemoryInputError("Selected memory is unavailable for this reader")
        items.append({k: row[k] for k in ("value", "source", "version", "expires")} | {"key": key})
    payload = dict(schema="omokage.context.v1", scope=label(scope), reader=reader, facts=items)
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    if len(canonical) > MAX_BYTES:
        raise MemoryInputError("Context is too large. Select fewer facts")
    return {"payload": payload, "sha256": hashlib.sha256(canonical).hexdigest()}


def find(state, data, today):
    """Shortlist current revisions for local review. Never an automatic context feed."""
    fields(data, ("query",))
    words = text(data["query"]).casefold().split()
    matches = []
    for key, rows in sorted(state["facts"].items()):
        row = rows[-1]
        if row["status"] != "confirmed" or row["expires"] < str(today):
            continue
        if all(word in (key+" "+row["value"]).casefold() for word in words):
            matches.append({"key": key, "version": row["version"], "expires": row["expires"]})
            if len(matches) > 10:
                break
    return {"matches": matches[:10], "truncated": len(matches) > 10}


def project_action(state, scope, action, data, today):
    if action == "find":
        return find(state, data, today)
    if action == "propose":
        return propose(state, data, today)
    if action in ("confirm", "revoke"):
        return decide(state, data, today, action)
    if action == "context":
        return packet(state, scope, data, today)
    if action == "check":
        fields(data, ("reader", "versions", "sha256"))
        result = packet(state, scope, {"reader": data["reader"], "versions": data["versions"]}, today)
        if result["sha256"] != data["sha256"]:
            raise MemoryInputError("Context changed. Review the inputs again")
        return {"current": True}
    raise MemoryInputError("Unknown project memory operation")


def impact(state, key):
    """Report pinned revisions only. No case titles or fact values leave the vault."""
    key = label(key)
    if key not in state["facts"]:
        raise MemoryInputError("Unknown fact")
    return [{"case": ident, "version": case["facts"][key]}
            for ident, case in sorted(state["cases"].items()) if key in case.get("facts", {})]


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise MemoryInputError("Duplicate JSON field")
        result[key] = value
    return result


def main():
    import argparse
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scope", help="opaque local scope identifier")
    p.add_argument("--project", action="store_true", help="use the independent project store")
    common = ("init", "history")
    personal = ("remember", "recall", "impact")
    project = ("propose", "confirm", "revoke", "find", "context", "check")
    p.add_argument("action", choices=common + personal + project)
    a = p.parse_args()
    if a.action not in common + (project if a.project else personal):
        p.error("Operation unavailable in this store. Check --project")
    try:
        data = {} if a.action == "init" else json.load(sys.stdin, object_pairs_hook=unique_keys)
        if not isinstance(data, dict):
            raise MemoryInputError("Expected a JSON object")
        readonly = a.action in ("history", "recall", "impact", "find", "context", "check")
        with vault(a.scope, password(), a.action == "init", project=a.project, readonly=readonly) as state:
            today = date.today()
            if a.action == "init":
                result = {"initialized": True}
            elif a.action == "history":
                fields(data, ("key",))
                result = state["facts"][label(data["key"])]
            elif a.project:
                result = project_action(state, a.scope, a.action, data, today)
            elif a.action == "remember":
                result = remember(state, data, today)
            elif a.action == "impact":
                fields(data, ("key",))
                result = impact(state, data["key"])
            else:
                result = recall(state, text(data["query"]), today)
        print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    except MemoryInputError as exc:
        p.error(str(exc))
    except (OSError, KeyError, TypeError, ValueError, sqlite3.Error, RecursionError, OverflowError):
        p.error("Could not complete the operation. Check input, scope and local vault")


if __name__ == "__main__":
    main()
