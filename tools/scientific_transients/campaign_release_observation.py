"""Inspect one reviewed S1 release intent against a locked R4 snapshot.

The provider supplies independent acquisition, parent, binding and ack pins.
None means proven absence only. A read failure must never become None.
No command, lease mutation, recovery permission or replay is provided.
"""
from datetime import datetime, timedelta
from hashlib import sha256
from uuid import UUID

from tools.pixinsight.local_pilot.broker import decode, opaque, require
from tools.scientific_transients.queue import digest, fields


def _record(raw, pin=None):
    require(type(raw) is bytes and 0 < len(raw) <= 1048576, 'SNAPSHOT_BYTES')
    if pin is not None:
        require(sha256(raw).hexdigest() == pin, 'SNAPSHOT_PIN')
    return decode(raw)


def _utc(value):
    require(type(value) is str and value.endswith('+00:00'), 'R4_TIME')
    dt = datetime.fromisoformat(value)
    require(dt.utcoffset() == timedelta(0) and dt.isoformat() == value, 'R4_TIME')
    return dt


def inspect_release(*, pins, intent, acquired, original, active, released):
    """Report observed records only, under the provider's exclusive lock."""
    fields(pins, {'acquired', 'original', 'binding', 'ack', 'operation', 'reservation'})
    require(all(digest(pins[k]) for k in ('acquired', 'original', 'binding', 'ack'))
            and opaque(pins['operation']), 'R4_PINS')
    rid = pins['reservation']
    require(type(rid) is str and UUID(rid).int and str(UUID(rid)) == rid, 'R4_RESERVATION')
    request = _record(intent)
    require(request == {k: pins[k] for k in ('binding', 'ack', 'reservation')}, 'RELEASE_INTENT')
    start = _record(acquired, pins['acquired'])
    fields(start, {'protocol', 'operation', 'reservation', 'milestone', 'startedUTC', 'coordinatorPid'})
    require(start['protocol'] == 'DSG_PI_SERIAL_V1' and start['milestone'] == 'BKL-051'
            and start['reservation'] == rid and start['operation'] == pins['operation'], 'R4_SCOPE')
    parent = _record(original, pins['original'])
    fields(parent, {'pid', 'creationFiletime', 'callerPid'})
    require(all(type(n) is int and n > 0 for n in (*parent.values(), start['coordinatorPid'])),
            'R4_PROCESS')
    started = _utc(start['startedUTC'])
    if released is None:
        require(type(active) is bytes and active == acquired, 'R4_HOLD_UNCONFIRMED')
        status = 'ACTIVE_RECORD_PRESENT'
    else:
        require(active is None, 'R4_CONFLICT')
        end = _record(released)
        fields(end, set(start) | {'parentExitCode', 'releasedUTC'})
        require(all(type(end[k]) is type(v) and end[k] == v for k, v in start.items())
                and type(end['parentExitCode']) is int and end['parentExitCode'] == 0
                and _utc(end['releasedUTC']) >= started, 'R4_RELEASE_UNCONFIRMED')
        status = 'RELEASE_RECORD_PRESENT'
    return dict(status=status, reservation=rid, replayAllowed=False, advanceAllowed=False,
                scientificValidation='NOT_VALIDATED')
