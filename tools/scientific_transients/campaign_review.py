"""Build the review subject for a registered triplet. No admission or launch."""
from tools.pixinsight.local_pilot.broker import require, opaque
from tools.scientific_transients.campaign_handoff import validate_handoff
from tools.scientific_transients.campaign_triplet import CampaignTriplet
from tools.scientific_transients.confirmatory_campaign import fingerprint
from tools.scientific_transients.queue import fields, digest


def review_subject(triplet, handoff, event, *, current_sha, reserved_operations):
    """Correlate the trusted caller's R4 snapshot and Owner event with local bytes.

    Input hashes are correlation evidence only. Signers must independently verify
    provenance, freshness and the live registry before accepting any proposal.
    """
    require(type(triplet) is CampaignTriplet and triplet.phase == 'REGISTERED',
            'SCOPE_REGISTERED_REQUIRED')
    require(digest(current_sha) and type(reserved_operations) is frozenset
            and reserved_operations and all(opaque(op) for op in reserved_operations),
            'SCOPE_REGISTRY')
    proposal = triplet.owner_proposal()
    data = validate_handoff(handoff)
    request = proposal['request']
    fields(event, {'kind', 'request', 'recordedUTC', 'authority', 'previous',
                   'facts', 'actorRef', 'sha256'})
    require(event['kind'] == 'DISPATCH_INTENT'
            and event['authority'] == 'AUTHENTICATED_OWNER_REQUEST'
            and event['sha256'] == data['intentSha256']
            and fingerprint({k: v for k, v in event.items() if k != 'sha256'}) == event['sha256']
            and event['request'] == dict(request, queueNamespaceSha256=data['queueNamespaceSha256'])
            and fingerprint(event['facts']) == fingerprint(dict(
                context=triplet.context, queueProjectionPerformed=False, launchAuthorized=False)),
            'SCOPE_OWNER_INTENT')
    require(data['planRef'] == proposal['planRef']
            and all(data[k] == request[k] for k in ('workerId', 'rootId', 'contextSha256', 'archiveSha256')),
            'SCOPE_HANDOFF')
    frames = []
    for i, plan in enumerate(triplet.plans):
        job = data['jobs'][i]
        value = plan.value
        require(value['operationRef'] not in reserved_operations, 'SCOPE_RESERVED_OPERATION')
        require(job['jobId'] == value['jobId'] and job['requestId'] == value['jobId'][4:]
                and job['bindingRef'] == value['binding']['bindingRef']
                and job['bindingSha256'] == fingerprint(value['binding'])
                and job['inputSha256'] == triplet.context['frames'][i]['sha256'], 'SCOPE_JOB')
        frames.append(dict(ordinal=i, operationRef=value['operationRef'],
                           reservationRef=value['reservationRef'], operatorPlanSha256=plan.sha,
                           manifestSha256=value['manifestSha256'],
                           requestSelectionSha256=job['requestSelectionSha256']))
    subject = dict(protocol='DSG_BKL051_TRIPLET_REVIEW_V1', milestone='BKL-051',
                   currentSha256=current_sha, reservedOperationsSha256=fingerprint(sorted(reserved_operations)),
                   selectionSha256=triplet.selection_sha, proposalSha256=proposal['proposalSha256'],
                   handoffSha256=data['handoffSha256'], intentSha256=data['intentSha256'],
                   frames=frames, launchAuthorized=False, scientificValidation='NOT_VALIDATED')
    return dict(subject, subjectSha256=fingerprint(subject))
