"""Private, read-only S1 incident capture. Caller holds exclusive custody."""
from .confirmatory_campaign import LIMIT
from .origin_inspection import fields, fingerprint, require, opaque, digest
from .origin_reconciliation import inspect_spent
from .origin_redemption import _validated_permit
from .origin_storage import _sha


def _observe(bucket, key, limit):
    def metadata(blob):
        require(blob.name == key and type(blob.generation) is int and blob.generation > 0
                and type(blob.size) is int and 0 < blob.size <= limit, 'CAPTURE_METADATA')
        return blob.generation, blob.size

    current = bucket.get_blob(key, timeout=30, retry=None)
    if current is None:
        return None
    generation, size = metadata(current)
    raw = bucket.blob(key).download_as_bytes(
        if_generation_match=generation, raw_download=True, timeout=120, retry=None)
    require(type(raw) is bytes and len(raw) == size, 'CAPTURE_SIZE')
    latest = bucket.blob(key)
    latest.reload(if_generation_match=generation, timeout=30, retry=None)
    require(metadata(latest) == (generation, size), 'CAPTURE_CHANGED')
    return key, generation, raw


def capture_spent(primary, backup, journal, binding, requests, *, permit_bytes, permit_sha256):
    """Return private observations and comparison. Never log the raw evidence.

    Authenticate the handles and independent permit pin before calling.
    Only current objects are observed. There is no cross-object transaction.
    """
    fields(binding, {'primary', 'backup', 'stateRef', 'originSha256'})
    spec = binding.copy()
    permit, _, _ = _validated_permit(journal.name, permit_bytes, permit_sha256)
    names = (primary.name, backup.name, journal.name)
    require(all(type(n) is str and n for n in names) and len(set(names)) == 3
            and names[:2] == (spec['primary'], spec['backup'])
            and opaque(spec['stateRef']) and digest(spec['originSha256'])
            and fingerprint(spec) == permit['bindingSha256'], 'CAPTURE_BINDING')
    spent = _observe(journal, 's1-development-spent/v1/' + permit['bindingSha256'], 4096)
    args = dict(journal_name=journal.name, permit_bytes=permit_bytes,
                permit_sha256=permit_sha256, spent=spent)
    expected = inspect_spent(spec, requests, primary=None, recovery=None, **args)
    key = 'control/transient-confirmatory/' + spec['stateRef'] + '/state-v1.json'
    recovery_key = 'recovery/' + _sha(key.encode('ascii')) + '/' + expected['expectedSha256']
    copies = dict(primary=_observe(primary, key, LIMIT),
                  recovery=_observe(backup, recovery_key, LIMIT))
    report = inspect_spent(spec, requests, **copies, **args)
    return dict(report=report, observations=dict(spent=spent, **copies))


def capture_stable_spent(primary, backup, journal, binding, requests, *,
                         permit_bytes, permit_sha256):
    """Compare two complete private captures under one external custody interval.

    Equal observations cannot establish continuity or authorize another dispatch.
    """
    def collect():
        return capture_spent(primary, backup, journal, binding, requests,
                             permit_bytes=permit_bytes, permit_sha256=permit_sha256)

    first = collect()
    second = collect()
    require(first == second, 'CAPTURE_DIVERGED')
    return dict(first, matchingCaptures=2)
