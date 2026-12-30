"""One-shot redemption of an independently pinned S1 development permit."""
import datetime as dt
import json

from .origin_inspection import opaque, digest, require, fields
from .origin_storage import _create, _sha


def _utc(value):
    require(type(value) is str and value.endswith('+00:00'), 'PERMIT_UTC')
    instant = dt.datetime.fromisoformat(value)
    require(instant.isoformat() == value, 'PERMIT_UTC')
    return instant


def _validated_permit(journal_name, permit_bytes, trusted_sha256):
    require(type(permit_bytes) is bytes and len(permit_bytes) <= 4096
            and digest(trusted_sha256) and _sha(permit_bytes) == trusted_sha256, 'PERMIT_PIN')
    permit = json.loads(permit_bytes.decode('ascii'))
    fields(permit, {'protocol', 'bindingSha256', 'workerId', 'ownerRef', 'journal',
                    'historySha256', 'notBefore', 'expires'})
    require(json.dumps(permit, sort_keys=True, separators=(',', ':'), allow_nan=False)
            .encode('ascii') == permit_bytes, 'PERMIT_ENCODING')
    require(permit['protocol'] == 'S1_DEVELOPMENT_CREATE_ONCE_V1'
            and digest(permit['bindingSha256']) and digest(permit['historySha256'])
            and opaque(permit['workerId']) and opaque(permit['ownerRef'])
            and permit['ownerRef'] != permit['workerId']
            and type(permit['journal']) is str and permit['journal']
            and permit['journal'] == journal_name, 'PERMIT_SCOPE')
    start, end = _utc(permit['notBefore']), _utc(permit['expires'])
    require(start < end, 'PERMIT_INTERVAL')
    return permit, start, end


def redemption_provider(journal, permit_bytes, *, trusted_sha256):
    """Only trusted worker configuration may provide the pin and append-only journal."""
    permit, start, end = _validated_permit(journal.name, permit_bytes, trusted_sha256)

    def consume(binding, worker, owner, stamp, snapshot):
        require((binding, worker, owner) == (permit['bindingSha256'], permit['workerId'],
                                            permit['ownerRef'])
                and digest(snapshot) and journal.name == permit['journal'], 'PERMIT_MISMATCH')
        proposed = _utc(stamp)
        require(start <= proposed <= dt.datetime.now(dt.timezone.utc) < end, 'PERMIT_TIME')
        record = dict(permitSha256=trusted_sha256, bindingSha256=binding,
                      recordedUTC=stamp, snapshotSha256=snapshot)
        raw = json.dumps(record, sort_keys=True, separators=(',', ':')).encode('ascii')
        # Renewing the permit must not reopen an already consumed binding.
        _create(journal, 's1-development-spent/v1/' + binding, raw)
        require(proposed <= dt.datetime.now(dt.timezone.utc) < end, 'PERMIT_TIME')
        return True

    return consume
