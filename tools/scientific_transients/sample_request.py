"""Prepare the Owner comparison from separately retained worker acknowledgements.

No network, state access, registration, review, freeze or execution.
The caller supplies the approved order and model pins independently.
"""
from tools.pixinsight.local_pilot.broker import opaque, require
from tools.scientific_transients.confirmatory_campaign import fingerprint, utc, validate_inputs
from tools.scientific_transients.queue import digest, fields


def build_request(records, *, ordered_refs, algorithm_sha256, contract_sha256):
    """Return a sample-preflight payload. Record integrity is not authentication."""
    require(type(records) is list and len(records) == 59 and
            type(ordered_refs) is list and len(ordered_refs) == 59 and
            all(opaque(ref) for ref in ordered_refs) and len(set(ordered_refs)) == 59,
            'CAMPAIGN_FIXED_SAMPLE')
    require(digest(algorithm_sha256) and digest(contract_sha256), 'CAMPAIGN_PREFLIGHT_PINS')
    pins = {}
    for row in records:
        fields(row, {'request', 'recordedUTC', 'sha256', 'evidenceOrigin'})
        require(row['evidenceOrigin'] == 'AUTHENTICATED_WORKER_REPORTED_NOT_ATTESTED',
                'CAMPAIGN_WORKER_ORIGIN')
        utc(row['recordedUTC'])
        request = row['request']
        validate_inputs(request)
        ref = request['witnessRef']
        require(request['purpose'] == 'CONFIRMATORY_RESERVED_REAL', 'CAMPAIGN_INPUT_PURPOSE')
        require(ref in ordered_refs and ref not in pins, 'CAMPAIGN_FIXED_SAMPLE')
        pin = fingerprint(request)
        require(row['sha256'] == pin, 'CAMPAIGN_PREFLIGHT_WITNESS_MISMATCH')
        pins[ref] = pin
    return {'algorithmSha256': algorithm_sha256, 'contractSha256': contract_sha256,
            'inputWitnessRefs': ordered_refs.copy(),
            'witnessSha256s': [pins[ref] for ref in ordered_refs]}
