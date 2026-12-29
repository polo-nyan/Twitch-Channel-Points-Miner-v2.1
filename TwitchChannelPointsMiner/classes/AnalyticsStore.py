"""Per-streamer analytics history: ``<name>.json`` plus an append-only journal.

Every points event used to rewrite the whole ``<name>.json``, so the disk load
grew with the length of the history. Now an event appends one line to
``<name>.json.journal``. The journal is folded into ``<name>.json`` when it has
grown to a fraction of that file, and once after a restart.

``<name>.json`` keeps its layout, so older versions can still read it. They do
not see events that are still in the journal.

The journal consists of segments: a line ``{"journal": <id>}`` starts one, and
its events follow. <name>.json names the last segment folded into it, so the
events up to there are never counted twice, and those after it are never lost.
"""

import json
import logging
import os
import time
import uuid
from threading import Lock

logger = logging.getLogger(__name__)

# Fold when the journal is larger than both FOLD_MIN_BYTES and 1/FOLD_FRACTION
# of the history file: rewrites stay rare however large the history gets.
FOLD_MIN_BYTES = 64 * 1024
FOLD_FRACTION = 8

# After a failed fold (disk full, damaged <name>.json), try again after this
# time instead of on every event.
FOLD_RETRY_SECONDS = 600

# A journal that cannot be folded and is larger than this is logged as an error
# (about 14,000 events).
JOURNAL_WARN_BYTES = 1024 * 1024

# Key in <name>.json holding the id of the last segment folded into it. The
# journal can outlive the fold when the process dies before removing it, or
# when removing it fails.
_FOLDED_KEY = "_folded_journal"

# Guards all files. The writer threads and the dashboard share one process.
_lock = Lock()
# Files whose journal ends in an open segment of this process.
_ready = set()
# File -> time.monotonic() before which no new fold is tried.
_retry_at = {}


def _journal_path(path):
    return path + ".journal"


def _read_bytes(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except FileNotFoundError:
        return b""


def _parse_journal(raw, folded):
    """Return (last segment id, entries, damaged).

    Entries are (key, entry) pairs from after the segment ``folded``. With a
    damaged line in the journal they are all entries: the line may have been a
    header, so where a segment ends is not certain.
    """
    segment, entries, every, damaged = None, [], [], 0
    for line in raw.split(b"\n"):
        if not line:
            continue
        try:
            row = json.loads(line)
            if "journal" in row:
                if segment is not None and segment == folded:
                    entries = []
                segment = row["journal"]
            else:
                entries.append((row["k"], row["d"]))
                every.append(entries[-1])
        except (ValueError, KeyError, TypeError):
            damaged += 1  # e.g. the process died in the middle of this write
    if damaged:
        logger.warning("Skipping %d damaged lines in an analytics journal", damaged)
        return segment, every, True
    if segment is not None and segment == folded:
        entries = []
    return segment, entries, False


def _merge(base_raw, journal_raw):
    """Return (history without the marker, id of the last segment)."""
    data = json.loads(base_raw)
    if not isinstance(data, dict):
        return data, None  # some other state file in the same folder
    folded = data.pop(_FOLDED_KEY, None)
    segment, entries, damaged = _parse_journal(journal_raw, folded)
    if damaged:
        # Folded events are recognised by their content instead (they have a
        # timestamp in milliseconds).
        known = {
            key: {json.dumps(row, sort_keys=True) for row in data.get(key, [])}
            for key in {key for key, _ in entries}
        }
        entries = [
            (key, entry)
            for key, entry in entries
            if json.dumps(entry, sort_keys=True) not in known[key]
        ]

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
    return data, segment


def _sync_folder(path):
    """Make a rename in the folder of ``path`` permanent, where that works."""
    try:
        fd = os.open(os.path.dirname(path) or ".", os.O_RDONLY)
    except OSError:
        return  # Windows
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def _write_history(path, data, segment=None):
    if segment is not None:
        data = {_FOLDED_KEY: segment, **data}
    temp_path = path + ".temp"
    with open(temp_path, "w") as f:
        # dumps, not dump: dump writes in tiny pieces and is much slower.
        f.write(json.dumps(data, separators=(",", ":")))
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp_path, path)
    _sync_folder(path)


def _fold(path):
    journal = _journal_path(path)
    data, segment = _merge(_read_bytes(path), _read_bytes(journal))
    _write_history(path, data, segment)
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
    """Fold the journal; after a failure, not again for a while.

    Appending goes on in a new segment whenever the journal is still there,
    because the fold may have failed after it wrote <name>.json.
    """
    if time.monotonic() < _retry_at.get(path, 0):
        return
    _ready.discard(path)
    try:
        _fold(path)
        _retry_at.pop(path, None)
    except (OSError, ValueError):
        _retry_at[path] = time.monotonic() + FOLD_RETRY_SECONDS
        journal = _journal_path(path)
        logger.warning("Could not fold %s", journal, exc_info=True)
        size = os.path.getsize(journal) if os.path.isfile(journal) else 0
        if size > JOURNAL_WARN_BYTES:
            logger.error(
                "%s has grown to %.1f MB because its events cannot be moved to "
                "%s. No events are lost. Check that this file is valid JSON and "
                "that both files can be written and deleted.",
                journal,
                size / 1e6,
                path,
            )


def append(path, key, entry):
    """Add one entry to the list ``key`` of a streamer's history."""
    journal = _journal_path(path)
    line = json.dumps({"k": key, "d": entry}, separators=(",", ":")) + "\n"
    with _lock:
        if not os.path.isfile(path):
            # The dashboard lists streamers by their <name>.json.
            _write_history(path, {})

        if path not in _ready and os.path.isfile(journal):
            _try_fold(path)
        if path not in _ready or not os.path.isfile(journal):
            # The empty line ends a half line of an interrupted write.
            line = "\n" + json.dumps({"journal": uuid.uuid4().hex}) + "\n" + line

        _ready.discard(path)  # until the write is complete
        with open(journal, "ab") as f:
            f.write(line.encode())
            f.flush()
            size = f.tell()
        _ready.add(path)

        if size > max(FOLD_MIN_BYTES, os.path.getsize(path) // FOLD_FRACTION):
            _try_fold(path)
