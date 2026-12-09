# -*- coding: utf-8 -*-
"""/health must degrade during a sustained Twitch GQL outage (t-124e97).

Twitch.py cannot be loaded here (CI installs only pytest + requests), so
FakeGQLClient below records outcomes with the same contract as
Twitch.post_gql_request: a RequestException or an HTTP 5xx is a failure,
anything else that parses is a success.
"""

import requests

from conftest import load_module

gql_health_module = load_module(
    "TwitchChannelPointsMiner.classes.GQLHealth",
    "TwitchChannelPointsMiner/classes/GQLHealth.py",
)
GQLHealth = gql_health_module.GQLHealth
health_response = gql_health_module.health_response


class FakeClock(object):
    def __init__(self):
        self.now = 1_000_000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class FakeGQLClient(object):
    """Stands in for Twitch.post_gql_request with a scripted transport."""

    def __init__(self, tracker):
        self.tracker = tracker
        self.mode = "ok"

    def post_gql_request(self, json_data):
        try:
            if self.mode == "down":
                raise requests.exceptions.ConnectionError("gql.twitch.tv unreachable")
            status = 502 if self.mode == "5xx" else 200
            if status >= 500:
                self.tracker.record_failure(RuntimeError(f"HTTP {status}"))
            else:
                self.tracker.record_success()
            return {"data": {}}
        except requests.exceptions.RequestException as e:
            self.tracker.record_failure(e)
            return {}


def make(threshold=5, window=600):
    clock = FakeClock()
    tracker = GQLHealth(failure_threshold=threshold, degrade_after=window, clock=clock)
    return clock, tracker, FakeGQLClient(tracker)


def test_fresh_tracker_is_healthy():
    _, tracker, _ = make()
    body, status = health_response(tracker, uptime=5, streamer_count=3)
    assert status == 200
    assert body["status"] == "ok"
    assert body["degraded"] is False
    assert body["streamers_tracked"] == 3


def test_sustained_outage_degrades_health():
    clock, tracker, client = make()
    client.mode = "down"
    for _ in range(10):
        client.post_gql_request({"operationName": "x"})
        clock.advance(61)
    body, status = health_response(tracker, uptime=900, streamer_count=1)
    assert status == 503
    assert body["status"] == "degraded"
    assert body["degraded"] is True
    assert body["gql"]["consecutive_failures"] == 10
    assert body["gql"]["failing_for_seconds"] >= 600
    assert body["gql"]["last_error"].startswith("ConnectionError")


def test_http_5xx_counts_as_failure():
    clock, tracker, client = make()
    client.mode = "5xx"
    for _ in range(6):
        client.post_gql_request({})
        clock.advance(120)
    assert tracker.is_degraded()


def test_many_failures_inside_window_stay_ok():
    """A burst shorter than the window is not an outage."""
    clock, tracker, client = make()
    client.mode = "down"
    for _ in range(50):
        client.post_gql_request({})
        clock.advance(5)  # 250 s total < 600 s
    assert not tracker.is_degraded()
    assert health_response(tracker, None, 0)[1] == 200


def test_long_but_sparse_failures_stay_ok():
    """Below the failure count the time alone does not degrade."""
    clock, tracker, client = make()
    client.mode = "down"
    for _ in range(4):
        client.post_gql_request({})
        clock.advance(600)
    assert not tracker.is_degraded()


def test_one_success_recovers():
    clock, tracker, client = make()
    client.mode = "down"
    for _ in range(10):
        client.post_gql_request({})
        clock.advance(120)
    assert tracker.is_degraded()
    client.mode = "ok"
    client.post_gql_request({})
    body, status = health_response(tracker, None, 0)
    assert status == 200
    assert body["gql"]["consecutive_failures"] == 0
    assert body["gql"]["seconds_since_success"] == 0


def test_streak_restarts_after_recovery():
    clock, tracker, client = make()
    client.mode = "down"
    for _ in range(10):
        client.post_gql_request({})
        clock.advance(120)
    client.mode = "ok"
    client.post_gql_request({})
    client.mode = "down"
    for _ in range(5):
        client.post_gql_request({})
        clock.advance(10)
    # 5 failures but only ~50 s into the new streak.
    assert not tracker.is_degraded()
