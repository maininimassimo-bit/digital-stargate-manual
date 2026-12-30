"""Private S1 inspection on an authorized host. No HTTP handler or write port."""
import copy
import re

from tools.pixinsight.local_pilot.broker import opaque, require
from tools.scientific_transients.confirmatory_campaign import LIMIT, fingerprint
from tools.scientific_transients.queue import fields, digest
from tools.scientific_transients.snapshot_overlap import compare_snapshot


def inspect_primary(primary_bucket, groups, binding, *, binding_sha256):
    """Use a trusted Cloud Storage bucket handle and independent approval pins.

    The caller authenticates the binding, client and primary bucket. This
    function neither discovers them nor takes credentials. All inputs private.
    """
    fields(binding, {'bucket', 'stateRef', 'workerId', 'ownerRef', 'generation',
                     'snapshotSha256', 'selectionSha256'})
    spec = copy.deepcopy(binding)
    generation = spec['generation']
    require(type(generation) is int and generation > 0
            and type(spec['bucket']) is str
            and re.fullmatch(r'[a-z0-9][a-z0-9._-]{1,220}[a-z0-9]', spec['bucket'])
            and primary_bucket.name == spec['bucket'], 'S1_PRIMARY_SOURCE')
    require(all(opaque(spec[k]) for k in ('stateRef', 'workerId', 'ownerRef'))
            and spec['workerId'] != spec['ownerRef']
            and all(digest(spec[k]) for k in ('snapshotSha256', 'selectionSha256'))
            and digest(binding_sha256) and fingerprint(spec) == binding_sha256,
            'S1_PRIMARY_BINDING')
    selection = copy.deepcopy(groups)
    require(fingerprint(selection) == spec['selectionSha256'], 'S1_SELECTION_PIN')
    key = 'control/transient-confirmatory/' + spec['stateRef'] + '/state-v1.json'

    def current():
        # A reloaded Blob may address an older version. Always use a new
        # unversioned handle, including for the conditional byte download.
        blob = primary_bucket.blob(key)
        blob.reload(if_generation_match=generation, timeout=30)
        require(blob.generation == generation and type(blob.size) is int
                and 0 < blob.size <= LIMIT, 'S1_PRIMARY_METADATA')
        return blob.size

    size = current()
    raw = primary_bucket.blob(key).download_as_bytes(
        if_generation_match=generation, raw_download=True, timeout=120)
    require(type(raw) is bytes and len(raw) == size, 'S1_PRIMARY_LENGTH')
    report = compare_snapshot(raw, selection, snapshot_sha256=spec['snapshotSha256'],
                              selection_sha256=spec['selectionSha256'],
                              state_ref=spec['stateRef'], worker_id=spec['workerId'],
                              owner_ref=spec['ownerRef'])
    require(current() == size, 'S1_PRIMARY_CHANGED')
    return dict(bindingSha256=binding_sha256, generation=generation, comparison=report)
