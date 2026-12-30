"""Internal worker port. Never infer first use from a missing object."""
import copy

from .confirmatory_campaign import (LIMIT, ConfirmatoryCampaigns, digest, encode,
                                    fingerprint, require, utc, validate_inputs)


def initialize_development(ledger, requests, *, expected_origin_sha256):
    """Caller must authenticate worker and authorize a fresh, never-used key.

    Require an independently reconciled history, including retired registries.
    Any ambiguous failure requires inspection. No retry or rollback here.
    """
    batch = _checked_batch(ledger, requests, expected_origin_sha256)
    state, generation = ledger._read()
    require(type(generation) is int and generation == 0 and state['stateSha256'] is None,
            'ORIGIN_EXISTS')
    raw = _render(ledger, state, batch, ledger.clock().isoformat())
    written = ledger.store.put(ledger.key, raw, 0)
    require(type(written) is int and written > 0, 'ORIGIN_UNCONFIRMED')
    actual, current = ledger.store.get(ledger.key)
    require(type(current) is int and current == written and actual == raw, 'ORIGIN_UNCONFIRMED')
    return {'stateSha256': state['stateSha256'], 'generation': written, 'count': len(batch)}


def _checked_batch(ledger, requests, expected_origin_sha256):
    require(type(ledger) is ConfirmatoryCampaigns, 'ORIGIN_LEDGER')
    require(type(requests) is list and 1 <= len(requests) <= 441, 'ORIGIN_CAPACITY')
    batch = copy.deepcopy(requests)
    for item in batch:
        validate_inputs(item)
        require(item['purpose'] == 'DEVELOPMENT', 'ORIGIN_PURPOSE')
    require(len({item['witnessRef'] for item in batch}) == len(batch), 'ORIGIN_DUPLICATE')
    scope = {'protocol': 'S1_DEVELOPMENT_ORIGIN_V1', 'key': ledger.key,
             'workerId': ledger.worker_id, 'ownerRef': ledger.owner_ref, 'requests': batch}
    require(digest(expected_origin_sha256) and fingerprint(scope) == expected_origin_sha256,
            'ORIGIN_PIN')
    return batch


def _render(ledger, state, batch, stamp):
    utc(stamp)
    for item in batch:
        ledger._append_input(state, item, stamp)
    state['lastRecordedUTC'] = stamp
    state['stateSha256'] = fingerprint({k: v for k, v in state.items() if k != 'stateSha256'})
    raw = encode(state)
    require(len(raw) <= LIMIT, 'CAMPAIGN_STORAGE_LIMIT')
    return raw
