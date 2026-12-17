"""Versioned duration extension of the existing native budget, no authority.

Duration must come from a separately reviewed and human-authorized scope.
Construction does not verify that scope. The existing fixed 180s type is intact.
"""
import datetime as dt
import time
from tools.pixinsight.local_pilot.broker import require
from tools.scientific_transients.native_run_budget import LiveNativeBudget,_monotonic,_wall


def duration_limit(*,allow_observed_dark=False):
    """Implementation bounds only; explicit opt-in never authenticates scope."""
    require(type(allow_observed_dark) is bool,'SCOPED_NATIVE_BUDGET_OBSERVED_OPT_IN')
    return 14400 if allow_observed_dark else 3600


class LiveScopedNativeBudget(LiveNativeBudget):
    """Reuse the original clock/expiration methods, with a fresh explicit origin.

No renewal/reset or persisted-state reconstruction. Default3600s and explicit
observed-dark14400s are implementation bounds, not consent or execution grants.
"""
    def __init__(self,seconds,*,allow_observed_dark=False,monotonic=time.monotonic,
                 wall=lambda:dt.datetime.now(dt.timezone.utc)):
        limit=duration_limit(allow_observed_dark=allow_observed_dark)
        require(type(seconds) is int and 1<=seconds<=limit,'SCOPED_NATIVE_BUDGET_DURATION')
        require(callable(monotonic) and callable(wall),'NATIVE_BUDGET_CLOCKS')
        self._observed_dark_duration=allow_observed_dark
        self._seconds=seconds;self._clock=monotonic;self._wall_clock=wall
        self._uncertain=False;self._mono_expired=False;self._wall_expired=False
        self._origin=_monotonic(monotonic());self._deadline=self._origin+seconds
        require(self._deadline-self._origin==seconds,'NATIVE_BUDGET_PRECISION')
        self._origin_wall=_wall(wall())
        self._wall_deadline=(self._origin_wall+dt.timedelta(seconds=seconds)).replace(microsecond=0)
        self._last_mono=self._origin;self._last_wall=self._origin_wall
        self.check()

    def diagnostic(self):
        value=super().diagnostic()
        value.update(protocol='DSG_SCOPED_NATIVE_BUDGET_V1',budgetSeconds=self._seconds,
                     durationConsentAuthenticated=False)
        return value
