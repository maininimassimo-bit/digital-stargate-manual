"""Private comparison of retained S1 origin bytes. No storage or retry port."""
import hashlib

from .confirmatory_campaign import ConfirmatoryCampaigns, LIMIT, require, utc
from .development_origin import _checked_batch, _render


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def compare_origin(primary, recovery, requests, *, state_ref, worker_id, owner_ref,
                   origin_sha256, recorded_utc):
    """Compare two observations to the exact expected initial ledger image.

    Each observation is None or (object key, positive generation, bytes).
    A timestamp inferred from an observed copy is a hypothesis, never a pin.
    The caller verifies the bucket identities and provenance separately.
    """
    class Empty:
        def get(self, key):
            return None, 0

    def no_jobs(*args):
        raise AssertionError('No job access')

    ledger = ConfirmatoryCampaigns(Empty(), state_ref, worker_id, owner_ref, no_jobs)
    batch = _checked_batch(ledger, requests, origin_sha256)
    require(utc(recorded_utc).isoformat() == recorded_utc, 'ORIGIN_TIMESTAMP')
    state, _ = ledger._read()
    expected = _render(ledger, state, batch, recorded_utc)
    prefix = 'recovery/' + _sha(ledger.key.encode()) + '/'

    def inspect(observation, backup):
        if observation is None:
            return dict(status='UNOBSERVED')
        require(type(observation) is tuple and len(observation) == 3, 'ORIGIN_OBSERVATION')
        key, generation, raw = observation
        require(type(key) is str and type(generation) is int and generation > 0
                and type(raw) is bytes and 0 < len(raw) <= LIMIT, 'ORIGIN_OBSERVATION')
        digest = _sha(raw)
        location = prefix + digest if backup else ledger.key
        require(key == location, 'ORIGIN_LOCATION')
        return dict(status='MATCH' if raw == expected else 'DIFFERENT',
                    generation=generation, sha256=digest)

    return dict(primary=inspect(primary, False), recovery=inspect(recovery, True),
                expectedSha256=_sha(expected), originSha256=origin_sha256,
                acknowledgementVerified=False, historyReconciled=False, retryAuthorized=False,
                writeAuthorized=False)
