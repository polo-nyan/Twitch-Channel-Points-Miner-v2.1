# -*- coding: utf-8 -*-
"""The per-streamer analytics history: appends, folding and crash recovery."""

import json
import os
import threading

import pytest

from conftest import load_module

store = load_module(
    "TwitchChannelPointsMiner.classes.AnalyticsStore",
    "TwitchChannelPointsMiner/classes/AnalyticsStore.py",
)


@pytest.fixture(autouse=True)
def fresh_process(monkeypatch):
    monkeypatch.setattr(store, "_ready", set())
    monkeypatch.setattr(store, "_retry_at", {})


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "streamer.json")


def restart():
    store._ready.clear()
    store._retry_at.clear()


def point(x):
    return {"x": x, "y": x * 10, "z": "Watch"}


def xs(path, key="series"):
    return [row["x"] for row in store.load(path)[key]]


def write_old_format(path, count):
    with open(path, "w") as f:
        json.dump({"series": [point(i) for i in range(count)]}, f, indent=4)


def test_first_event_creates_the_file_the_dashboard_lists(path):
    store.append(path, "series", point(1))
    assert os.path.isfile(path)
    assert store.load(path) == {"series": [point(1)]}


def test_event_does_not_rewrite_the_history(path):
    write_old_format(path, 5000)
    before = os.stat(path)
    store.append(path, "series", point(5000))
    store.append(path, "annotations", {"x": 5001, "label": {"text": "é"}})
    after = os.stat(path)
    assert (after.st_ino, after.st_mtime_ns) == (before.st_ino, before.st_mtime_ns)
    assert os.path.getsize(path + ".journal") < 300
    assert xs(path) == list(range(5001))
    assert store.load(path)["annotations"] == [{"x": 5001, "label": {"text": "é"}}]


def test_journal_is_folded_when_it_has_grown(path, monkeypatch):
    monkeypatch.setattr(store, "FOLD_MIN_BYTES", 500)
    folds = []
    real_fold = store._fold
    monkeypatch.setattr(store, "_fold", lambda p: (folds.append(p), real_fold(p)))
    for i in range(300):
        store.append(path, "series", point(i))
    assert 1 < len(folds) < 40
    assert xs(path) == list(range(300))
    assert "_folded_journal" not in store.load(path)
    # An older version reads the file directly.
    with open(path) as f:
        assert [r["x"] for r in json.load(f)["series"]][:3] == [0, 1, 2]


def test_restart_folds_and_continues(path):
    store.append(path, "series", point(1))
    restart()
    store.append(path, "series", point(2))
    with open(path) as f:
        assert json.load(f)["series"] == [point(1)]
    assert xs(path) == [1, 2]


def fail(*args):
    raise OSError("disk full")


def keep_journal(monkeypatch):
    """The fold writes <name>.json, but cannot remove the journal."""
    real_remove = os.remove

    def remove(target):
        if str(target).endswith(".journal"):
            raise OSError("not permitted")
        real_remove(target)

    monkeypatch.setattr(store.os, "remove", remove)


def test_crash_between_fold_and_journal_removal_adds_nothing_twice(path, monkeypatch):
    store.append(path, "series", point(1))
    with monkeypatch.context() as m:
        keep_journal(m)
        with pytest.raises(OSError):
            store._fold(path)
    assert os.path.isfile(path + ".journal")
    assert xs(path) == [1]
    restart()
    store.append(path, "series", point(2))
    assert xs(path) == [1, 2]


@pytest.mark.parametrize("retry_seconds", [0, 600])
def test_events_after_a_fold_that_kept_the_journal_are_not_lost(
    path, monkeypatch, retry_seconds
):
    monkeypatch.setattr(store, "FOLD_MIN_BYTES", 10)
    monkeypatch.setattr(store, "FOLD_RETRY_SECONDS", retry_seconds)
    with monkeypatch.context() as m:
        keep_journal(m)
        for i in range(1, 6):
            store.append(path, "series", point(i))
            assert xs(path) == list(range(1, i + 1))
    restart()
    store.append(path, "series", point(6))
    assert xs(path) == [1, 2, 3, 4, 5, 6]


def test_events_after_a_crash_and_a_failed_fold_are_not_lost(path, monkeypatch):
    store.append(path, "series", point(1))
    with monkeypatch.context() as m:
        keep_journal(m)
        with pytest.raises(OSError):
            store._fold(path)
    restart()
    with monkeypatch.context() as m:
        m.setattr(store, "_write_history", fail)
        store.append(path, "series", point(2))
        store.append(path, "series", point(3))
        assert xs(path) == [1, 2, 3]
    restart()
    store.append(path, "series", point(4))
    assert xs(path) == [1, 2, 3, 4]
    runs = store._parse_journal(store._read_bytes(path + ".journal"))
    assert [entries for _, entries in runs] == [[("series", point(4))]]


@pytest.mark.parametrize("damaged_line", [0, 1, 2, 3])
def test_damaged_journal_after_a_fold_that_kept_it(path, monkeypatch, damaged_line):
    store.append(path, "series", point(1))
    store.append(path, "series", point(2))
    with monkeypatch.context() as m:
        keep_journal(m)
        store.append(path, "series", point(2.5))
        with pytest.raises(OSError):
            store._fold(path)
        restart()
        m.setattr(store, "_write_history", fail)
        store.append(path, "series", point(3))
    journal = path + ".journal"
    # lines: header A, 1, 2, 2.5, header B, 3
    zero_line(journal, [0, 1, 3, 4][damaged_line])

    assert xs(path) == [1, 2, 2.5, 3]
    with monkeypatch.context() as m:
        keep_journal(m)
        for _ in range(2):  # folding again must not add anything twice
            with pytest.raises(OSError):
                store._fold(path)
            assert xs(path) == [1, 2, 2.5, 3]
    restart()
    store.append(path, "series", point(4))
    assert xs(path) == [1, 2, 2.5, 3, 4]


def zero_line(journal, index):
    with open(journal, "rb") as f:
        lines = [line for line in f.read().split(b"\n") if line]
    lines[index] = b"\0" * len(lines[index])
    with open(journal, "wb") as f:
        f.write(b"\n".join(lines) + b"\n")


@pytest.mark.parametrize("damaged_header", [0, 2])
def test_equal_event_in_the_same_second_survives_damage(
    path, monkeypatch, damaged_header
):
    """An event after the fold equals one before it (header A, 1, header B, 1)."""
    store.append(path, "series", point(1))
    with monkeypatch.context() as m:
        keep_journal(m)
        with pytest.raises(OSError):
            store._fold(path)
        restart()
        m.setattr(store, "_write_history", fail)
        store.append(path, "series", point(1))
    zero_line(path + ".journal", damaged_header)
    assert xs(path) == [1, 1]
    with monkeypatch.context() as m:
        keep_journal(m)
        for _ in range(2):
            with pytest.raises(OSError):
                store._fold(path)
            assert xs(path) == [1, 1]


def test_cut_off_last_event_needs_no_comparison(path, monkeypatch):
    write_old_format(path, 10)
    store.append(path, "series", point(10))
    store._fold(path)
    store.append(path, "series", point(11))
    with open(path + ".journal", "ab") as f:
        f.write(b'{"k":"series","d":{"x"')
    compared = []
    real_drop = store._drop_known
    monkeypatch.setattr(
        store,
        "_drop_known",
        lambda data, done, unsure: compared.extend(unsure) or real_drop(data, done, unsure),
    )
    assert xs(path) == list(range(12))
    restart()
    store.append(path, "series", point(12))
    assert xs(path) == list(range(13))
    assert compared == []


def test_large_journal_that_cannot_be_folded_is_logged(path, monkeypatch, caplog):
    monkeypatch.setattr(store, "FOLD_MIN_BYTES", 10)
    monkeypatch.setattr(store, "FOLD_RETRY_SECONDS", 0)
    monkeypatch.setattr(store, "JOURNAL_WARN_BYTES", 300)
    with open(path, "w") as f:
        f.write("")
    errors = []
    for i in range(20):
        store.append(path, "series", point(i))
        errors = [r for r in caplog.records if r.levelname == "ERROR"]
        assert bool(errors) == (os.path.getsize(path + ".journal") > 300)
    assert "has grown to" in errors[0].getMessage()


def test_failed_fold_is_not_tried_on_every_event(path, monkeypatch):
    monkeypatch.setattr(store, "FOLD_MIN_BYTES", 10)
    with open(path, "w") as f:
        f.write("")  # damaged history: every fold fails
    tries = []
    real_fold = store._fold
    monkeypatch.setattr(store, "_fold", lambda p: (tries.append(p), real_fold(p)))
    for i in range(20):
        store.append(path, "series", point(i))
    assert len(tries) == 1
    with open(path, "w") as f:
        f.write("{}")
    assert xs(path) == list(range(20))


def test_half_written_line_loses_only_that_event(path):
    store.append(path, "series", point(1))
    with open(path + ".journal", "a") as f:
        f.write('{"k":"series","d":{"x":2')
    assert xs(path) == [1]
    restart()
    store.append(path, "series", point(3))
    assert xs(path) == [1, 3]


def test_failed_fold_keeps_the_events(path, monkeypatch):
    monkeypatch.setattr(store, "FOLD_MIN_BYTES", 10)
    store.append(path, "series", point(0))
    with monkeypatch.context() as m:
        m.setattr(store, "_write_history", fail)
        for i in range(1, 4):
            store.append(path, "series", point(i))
    assert xs(path) == [0, 1, 2, 3]
    store.append(path, "series", point(4))
    assert xs(path) == [0, 1, 2, 3, 4]


def test_rows_added_by_an_older_version_end_up_in_time_order(path):
    write_old_format(path, 2)
    store.append(path, "series", point(2))
    with open(path) as f:
        data = json.load(f)
    data["series"].append(point(3))
    with open(path, "w") as f:
        json.dump(data, f)
    assert xs(path) == [0, 1, 2, 3]


def test_damaged_or_missing_history_raises_like_before(path):
    with pytest.raises(FileNotFoundError):
        store.load(path)
    with open(path, "w") as f:
        f.write('{"series": [')
    with pytest.raises(json.JSONDecodeError):
        store.load(path)


def test_reading_while_writing_never_misses_events(path, monkeypatch):
    monkeypatch.setattr(store, "FOLD_MIN_BYTES", 200)
    total = 400
    store.append(path, "series", point(0))
    errors = []

    def read():
        seen = 0
        while seen < total:
            rows = xs(path)
            if rows != list(range(len(rows))) or len(rows) < seen:
                errors.append(rows)
                return
            seen = len(rows)

    reader = threading.Thread(target=read)
    reader.start()
    for i in range(1, total):
        store.append(path, "series", point(i))
    reader.join(60)
    assert not reader.is_alive()
    assert errors == []
