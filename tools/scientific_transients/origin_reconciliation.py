"""Offline reconciliation of captured S1 observations after an uncertain dispatch.

Caller authenticates the independent permit pin and the source of each observation.
No access to storage, no approval, no retry and no replacement of missing objects.
"""
import json

from .origin_evidence import compare_origin
from .origin_inspection import fields, fingerprint, opaque, require, digest
from .origin_redemption import _utc, _validated_permit
from .origin_storage import _sha


def inspect_spent(binding, requests, *, journal_name, permit_bytes, permit_sha256,
                  spent, primary, recovery):
    """Use a captured spent record even when the dispatch response is missing.

    Observations are (key, generation, bytes). Missing state copies are None.
    The permit interval applies to the recorded proposal, not inspection time.
    """
    permit, start, end = _validated_permit(journal_name, permit_bytes, permit_sha256)
    fields(binding, {'primary', 'backup', 'stateRef', 'originSha256'})
    names = (binding['primary'], binding['backup'], journal_name)
    require(all(type(n) is str and n for n in names) and len(set(names)) == 3
            and opaque(binding['stateRef']) and digest(binding['originSha256'])
            and fingerprint(binding) == permit['bindingSha256'], 'SPENT_BINDING')
    require(type(spent) is tuple and len(spent) == 3, 'SPENT_OBSERVATION')
    key, generation, raw = spent
    require(type(key) is str and key == 's1-development-spent/v1/' + permit['bindingSha256']
            and type(generation) is int and generation > 0
            and type(raw) is bytes and 0 < len(raw) <= 4096, 'SPENT_OBSERVATION')
    record = json.loads(raw.decode('ascii'))
    fields(record, {'permitSha256', 'bindingSha256', 'recordedUTC', 'snapshotSha256'})
    require(json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False)
            .encode('ascii') == raw and record['permitSha256'] == permit_sha256
            and record['bindingSha256'] == permit['bindingSha256']
            and start <= _utc(record['recordedUTC']) < end, 'SPENT_RECORD')
    result = compare_origin(primary, recovery, requests, state_ref=binding['stateRef'],
                            worker_id=permit['workerId'], owner_ref=permit['ownerRef'],
                            origin_sha256=binding['originSha256'], recorded_utc=record['recordedUTC'])
    require(result['expectedSha256'] == record['snapshotSha256'], 'SPENT_SNAPSHOT')
    return dict(result, spentGeneration=generation, spentSha256=_sha(raw),
                permitSha256=permit_sha256, bindingSha256=permit['bindingSha256'],
                recordedUTC=record['recordedUTC'], manualReviewRequired=True)
