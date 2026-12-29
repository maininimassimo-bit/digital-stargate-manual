"""Read-only collision screen for a proposed S1 registry. No authorization."""
import hashlib
import re

from tools.pixinsight.local_pilot.broker import opaque, require
from tools.scientific_transients.confirmatory_campaign import fingerprint
from tools.scientific_transients.queue import fields, digest


def inspect_origin(primary, backup, binding, *, binding_sha256):
    """Use trusted, authenticated bucket handles and an independent binding pin.

    A prefix hit is a reason to stop, even if it is only an orphaned backup.
    Absence is limited to retained versions in these two non-atomic views.
    """
    fields(binding, {'primary', 'backup', 'stateRef', 'originSha256'})
    spec = dict(binding)
    require(opaque(spec['stateRef']) and digest(spec['originSha256'])
            and digest(binding_sha256) and fingerprint(spec) == binding_sha256,
            'S1_ORIGIN_BINDING')
    require(all(type(spec[k]) is str and
                re.fullmatch(r'[a-z0-9][a-z0-9._-]{1,220}[a-z0-9]', spec[k])
                for k in ('primary', 'backup'))
            and spec['primary'] != spec['backup']
            and primary.name == spec['primary'] and backup.name == spec['backup'],
            'S1_ORIGIN_BUCKETS')
    key = 'control/transient-confirmatory/' + spec['stateRef'] + '/state-v1.json'
    recovery = 'recovery/' + hashlib.sha256(key.encode()).hexdigest() + '/'
    for bucket, prefix in ((primary, key), (backup, recovery)):
        for mode in ('versions', 'soft_deleted'):
            # No delimiter. Follow pagination even after an empty first page.
            blobs = bucket.list_blobs(prefix=prefix, timeout=30, retry=None, **{mode: True})
            for _ in blobs:
                require(False, 'S1_ORIGIN_COLLISION')
    return dict(bindingSha256=binding_sha256, viewsChecked=4, collisionObserved=False,
                firstUseEstablished=False, historyReconciled=False, writeAuthorized=False)
