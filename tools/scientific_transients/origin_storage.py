"""Private trusted-worker port for a single authorized development origin.

No route or authorization provider. The caller must hold exclusive custody,
verify the full history and authenticate both accounts and storage handles.
"""
import datetime
import hashlib

from .confirmatory_campaign import ConfirmatoryCampaigns, require
from .development_origin import _checked_batch, _render
from .origin_inspection import inspect_origin


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _verify(bucket, key, generation, raw):
    def metadata():
        blob = bucket.blob(key)
        blob.reload(if_generation_match=generation, timeout=30, retry=None)
        require(type(blob.generation) is int and blob.generation == generation
                and type(blob.size) is int and blob.size == len(raw), 'ORIGIN_METADATA')

    metadata()
    data = bucket.blob(key).download_as_bytes(
        if_generation_match=generation, raw_download=True, timeout=120, retry=None)
    require(type(data) is bytes and data == raw, 'ORIGIN_READBACK')
    metadata()


def _create(bucket, key, raw):
    blob = bucket.blob(key)
    blob.cache_control = 'no-store'
    blob.upload_from_string(raw, content_type='application/octet-stream',
                            if_generation_match=0, timeout=120, retry=None)
    generation = blob.generation
    require(type(generation) is int and generation > 0, 'ORIGIN_GENERATION')
    _verify(bucket, key, generation, raw)
    return generation


def create_origin(primary, backup, binding, requests, *, binding_sha256,
                  worker_id, owner_ref, consume_once):
    """consume_once must durably redeem a verified mandate or fail closed.

    The provider receives the binding pin, authenticated worker and Owner IDs,
    proposed UTC stamp and exact byte digest. Only literal True permits writing.
    Any exception requires manual evidence reconciliation, never automatic retry.
    """
    require(worker_id != owner_ref and callable(consume_once), 'ORIGIN_AUTHORITY')
    require(type(binding) is dict, 'ORIGIN_SPEC')
    spec = binding.copy()
    inspect_origin(primary, backup, spec, binding_sha256=binding_sha256)

    class Empty:
        def get(self, key):
            return None, 0

    def no_jobs(*args):
        raise AssertionError('No job access')

    ledger = ConfirmatoryCampaigns(Empty(), spec['stateRef'], worker_id, owner_ref, no_jobs)
    batch = _checked_batch(ledger, requests, spec['originSha256'])
    state, _ = ledger._read()
    stamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
    raw = _render(ledger, state, batch, stamp)
    digest = _sha(raw)
    recovery = 'recovery/' + _sha(ledger.key.encode()) + '/' + digest
    require(consume_once(binding_sha256, worker_id, owner_ref, stamp, digest) is True,
            'ORIGIN_MANDATE')
    inspect_origin(primary, backup, spec, binding_sha256=binding_sha256)
    saved = _create(backup, recovery, raw)
    written = _create(primary, ledger.key, raw)
    _verify(backup, recovery, saved, raw)
    _verify(primary, ledger.key, written, raw)
    return dict(bindingSha256=binding_sha256, recordedUTC=stamp, snapshotSha256=digest,
                stateSha256=state['stateSha256'], generation=written,
                backupGeneration=saved, count=len(batch), retryAuthorized=False)
