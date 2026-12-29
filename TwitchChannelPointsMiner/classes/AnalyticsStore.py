"""Per-streamer analytics history: ``<name>.json`` plus an append-only journal.

Every points event used to rewrite the whole ``<name>.json``, so the disk load
grew with the length of the history. Now an event appends one line to
``<name>.json.journal``. The journal is folded into ``<name>.json`` when it has
grown to a fraction of that file, and once after a restart.

``<name>.json`` keeps its layout, so older versions can still read it. They do
not see events that are still in the journal.
"""

import json
import logging
import os
import uuid
from threading import Lock

logger = logging.getLogger(__name__)

# Fold when the journal is larger than both FOLD_MIN_BYTES and 1/FOLD_FRACTION
# of the history file: rewrites stay rare however large the history gets.
FOLD_MIN_BYTES = 64 * 1024
FOLD_FRACTION = 8

# Key in <name>.json holding the id of the last journal folded into it. If the
# process dies between writing <name>.json and removing the journal, the id
# shows that the journal's events are already in the file.
_FOLDED_KEY = "_folded_journal"

# Guards all files. The writer threads and the dashboard share one process.
_lock = Lock()
# Files whose journal this process has checked and can append to.
_ready = set()


def _journal_path(path):
    return path + ".journal"


def _read_bytes(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return b""


def _parse_journal(raw):
    """Return (journal id, [(key, entry), ...]), skipping damaged lines."""
    journal_id, entries = None, []
    for line in raw.split(b"\n"):
        if not line:
            continue
        try:
            row = json.loads(line)
            if "journal" in row:
                journal_id = row["journal"]
            else:
                entries.append((row["k"], row["d"]))
        except (ValueError, KeyError, TypeError):
            # The process died in the middle of this write.
            logger.warning("Skipping a damaged line in an analytics journal")
    return journal_id, entries


def _merge(base_raw, journal_raw):
    """Return (history without the marker, journal id)."""
    data = json.loads(base_raw)
    if not isinstance(data, dict):
        return data, None  # some other state file in the same folder
    folded = data.pop(_FOLDED_KEY, None)
    journal_id, entries = _parse_journal(journal_raw)
    if journal_id is not None and journal_id == folded:
        return data, journal_id

    touched = set()
    for key, entry in entries:
        rows = data.setdefault(key, [])
        # Only after running an older version in between, which adds to the
        # history file and leaves the journal alone.
        if rows and rows[-1].get("x", 0) > entry.get("x", 0):
            touched.add(key)
        rows.append(entry)
    for key in touched:
        data[key].sort(key=lambda row: row.get("x", 0))
    return data, journal_id


def _write_history(path, data, journal_id=None):
    if journal_id is not None:
        data = {_FOLDED_KEY: journal_id, **data}
    temp_path = path + ".temp"
    with open(temp_path, "w") as f:
        # dumps, not dump: dump writes in tiny pieces and is much slower.
        f.write(json.dumps(data, separators=(",", ":")))
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp_path, path)


def _fold(path):
    journal = _journal_path(path)
    data, journal_id = _merge(_read_bytes(path), _read_bytes(journal))
    _write_history(path, data, journal_id)
    os.remove(journal)


def load(path):
    """Return the full history of one streamer.

    Raises FileNotFoundError or json.JSONDecodeError for <name>.json, like
    opening and parsing the file directly.
    """
    with _lock:
        with open(path, "rb") as f:
            base_raw = f.read()
        journal_raw = _read_bytes(_journal_path(path))
    return _merge(base_raw, journal_raw)[0]


def _try_fold(path):
    try:
        _fold(path)
        return True
    except (OSError, ValueError):
        logger.warning("Could not fold %s", _journal_path(path), exc_info=True)
        return False


def append(path, key, entry):
    """Add one entry to the list ``key`` of a streamer's history."""
    journal = _journal_path(path)
    line = json.dumps({"k": key, "d": entry}, separators=(",", ":"))
    with _lock:
        if not os.path.isfile(path):
            # The dashboard lists streamers by their <name>.json.
            _write_history(path, {})

        if path not in _ready:
            # First write since the start, or something failed before: the
            # journal may be folded already or end in half a line.
            if not os.path.isfile(journal) or _try_fold(path):
                _ready.add(path)
            else:
                line = "\n" + line  # keep clear of a half line

        try:
            with open(journal, "ab") as f:
                if f.tell() == 0:
                    line = json.dumps({"journal": uuid.uuid4().hex}) + "\n" + line
                f.write(line.encode() + b"\n")
                f.flush()
                size = f.tell()
        except OSError:
            _ready.discard(path)
            raise

        if path in _ready and size > max(
            FOLD_MIN_BYTES, os.path.getsize(path) // FOLD_FRACTION
        ):
            # If this fails, the event is still safe in the journal.
            if not _try_fold(path):
                _ready.discard(path)
