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


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "streamer.json")


def restart():
    store._ready.clear()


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


def test_crash_between_fold_and_journal_removal_adds_nothing_twice(path, monkeypatch):
    store.append(path, "series", point(1))
    monkeypatch.setattr(store.os, "remove", lambda p: None)
    store._fold(path)
    monkeypatch.undo()
    assert os.path.isfile(path + ".journal")
    assert xs(path) == [1]
    restart()
    store.append(path, "series", point(2))
    assert xs(path) == [1, 2]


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

    def no_space(*args):
        raise OSError("disk full")

    store.append(path, "series", point(0))
    with monkeypatch.context() as m:
        m.setattr(store, "_write_history", no_space)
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
