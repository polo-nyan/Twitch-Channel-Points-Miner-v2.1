# -*- coding: utf-8 -*-
"""Track whether Twitch GQL is answering, so /health can report an outage.

Twitch.post_gql_request() records one outcome per call. AnalyticsServer.health()
asks this tracker for the current state. Both run in the same process (the
analytics server is a thread), so a module-level tracker is enough.

"Sustained" means both conditions hold:
  * at least FAILURE_THRESHOLD calls in a row failed, and
  * the streak has lasted at least DEGRADE_AFTER_SECONDS.
One success ends the streak. A single blip, or a burst of failures that
recovers within the window, never degrades /health.

Stdlib only, so the tests load it without flask, pandas or requests.
"""

import threading
import time

FAILURE_THRESHOLD = 5
DEGRADE_AFTER_SECONDS = 600


class GQLHealth(object):
    __slots__ = [
        "failure_threshold",
        "degrade_after",
        "_clock",
        "_lock",
        "consecutive_failures",
        "first_failure_at",
        "last_success_at",
        "last_failure_at",
        "last_error",
    ]

    def __init__(
        self,
        failure_threshold=FAILURE_THRESHOLD,
        degrade_after=DEGRADE_AFTER_SECONDS,
        clock=time.time,
    ):
        self.failure_threshold = failure_threshold
        self.degrade_after = degrade_after
        self._clock = clock
        self._lock = threading.Lock()
        self.consecutive_failures = 0
        self.first_failure_at = None
        self.last_success_at = None
        self.last_failure_at = None
        self.last_error = None

    def record_success(self):
        with self._lock:
            self.consecutive_failures = 0
            self.first_failure_at = None
            self.last_success_at = self._clock()

    def record_failure(self, error=None):
        with self._lock:
            now = self._clock()
            if self.consecutive_failures == 0:
                self.first_failure_at = now
            self.consecutive_failures += 1
            self.last_failure_at = now
            if error is not None:
                # Class name plus a short message, never the request payload.
                self.last_error = f"{type(error).__name__}: {str(error)[:200]}"

    def is_degraded(self):
        with self._lock:
            return self._degraded_locked(self._clock())

    def _degraded_locked(self, now):
        if self.consecutive_failures < self.failure_threshold:
            return False
        return (now - self.first_failure_at) >= self.degrade_after

    def snapshot(self):
        """Plain dict for the /health body."""
        with self._lock:
            now = self._clock()
            return {
                "degraded": self._degraded_locked(now),
                "consecutive_failures": self.consecutive_failures,
                "failing_for_seconds": (
                    int(now - self.first_failure_at)
                    if self.first_failure_at is not None
                    else 0
                ),
                "seconds_since_success": (
                    int(now - self.last_success_at)
                    if self.last_success_at is not None
                    else None
                ),
                "last_error": self.last_error,
            }


def health_response(gql, uptime, streamer_count):
    """Return (body_dict, http_status) for /health.

    Degraded GQL answers 503 so the Docker HEALTHCHECK (urlopen raises on
    non-2xx) marks the container unhealthy during a sustained outage.
    """
    snap = gql.snapshot()
    degraded = snap["degraded"]
    body = {
        "status": "degraded" if degraded else "ok",
        "degraded": degraded,
        "uptime_seconds": uptime,
        "streamers_tracked": streamer_count,
        "gql": snap,
    }
    return body, (503 if degraded else 200)


# The process-wide tracker. Twitch.py writes, AnalyticsServer.py reads.
gql_health = GQLHealth()
