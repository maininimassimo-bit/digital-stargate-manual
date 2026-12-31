"""Single private S1 development dispatch. Never expose as a generic write port."""
import json
import secrets

from .origin_inspection import digest, fields, require, fingerprint
from .origin_owner import approved_provider
from .origin_storage import create_origin, _sha


def dispatch(primary, backup, approvals, journal, *, binding, requests, history_bytes,
             evidence_bytes, permit_bytes, config, config_sha256, worker_token):
    """Trusted service inputs only. External exclusive custody must span this call."""
    fields(config, {'protocol', 'workerId', 'ownerRef', 'workerSha256', 'bindingSha256',
                    'historySha256', 'permitSha256', 'approvals', 'journal', 'generation'})
    cfg = config.copy()
    require(digest(config_sha256) and fingerprint(cfg) == config_sha256
            and cfg['protocol'] == 'S1_DEVELOPMENT_DISPATCH_V1', 'DISPATCH_CONFIG')
    require(digest(worker_token) and digest(cfg['workerSha256'])
            and secrets.compare_digest(_sha(worker_token.encode('ascii')), cfg['workerSha256']),
            'DISPATCH_WORKER')
    names = (primary.name, backup.name, approvals.name, journal.name)
    require(all(type(n) is str and n for n in names) and len(set(names)) == 4
            and names[2:] == (cfg['approvals'], cfg['journal']), 'DISPATCH_STORES')
    require(type(history_bytes) is bytes and len(history_bytes) <= 4096
            and _sha(history_bytes) == cfg['historySha256'], 'DISPATCH_HISTORY')
    decision = json.loads(history_bytes.decode('ascii'))
    fields(decision, {'protocol', 'bindingSha256', 'ownerRef', 'evidenceSha256', 'decision'})
    require(json.dumps(decision, sort_keys=True, separators=(',', ':'), allow_nan=False)
            .encode('ascii') == history_bytes
            and decision['protocol'] == 'S1_HISTORY_DECISION_V1'
            and decision['bindingSha256'] == cfg['bindingSha256']
            and decision['ownerRef'] == cfg['ownerRef'] and digest(decision['evidenceSha256'])
            and decision['decision'] == 'FIRST_USE_CONFIRMED', 'DISPATCH_FIRST_USE')
    require(type(evidence_bytes) is bytes and len(evidence_bytes) > 0
            and _sha(evidence_bytes) == decision['evidenceSha256'], 'DISPATCH_EVIDENCE')
    consume = approved_provider(approvals, journal, permit_bytes,
                                approvals_name=cfg['approvals'], permit_pin=cfg['permitSha256'],
                                generation=cfg['generation'], history_pin=cfg['historySha256'])
    return create_origin(primary, backup, binding, requests,
                         binding_sha256=cfg['bindingSha256'], worker_id=cfg['workerId'],
                         owner_ref=cfg['ownerRef'], consume_once=consume)
