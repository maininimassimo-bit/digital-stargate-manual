"""Private, offline triage before S1 registration. No authorization decisions."""
import hashlib

from tools.pixinsight.local_pilot.broker import opaque, require
from tools.scientific_transients.confirmatory_campaign import (
    ConfirmatoryCampaigns, LIMIT, fingerprint,
)
from tools.scientific_transients.queue import digest, fields


def compare_snapshot(raw, groups, *, snapshot_sha256, selection_sha256,
                     state_ref, worker_id, owner_ref):
    """Compare independently pinned inputs with every recorded witness.

    Supply exact private registry bytes and trusted pins separately. The
    selection is 59 ordered triples of exposureRef, sha256 and metadataSha256
    dictionaries. No invented witness, frame ID, uncertainty or time status.
    A miss cannot establish separation from unregistered or renamed inputs.
    """
    require(type(raw) is bytes and 0 < len(raw) <= LIMIT and digest(snapshot_sha256)
            and hashlib.sha256(raw).hexdigest() == snapshot_sha256, 'S1_SNAPSHOT_BYTES')
    require(type(groups) is list and len(groups) == 59 and
            all(type(g) is list and len(g) == 3 for g in groups), 'S1_SELECTION_SIZE')
    keys = ('exposureRef', 'sha256', 'metadataSha256')
    candidates = [frame for group in groups for frame in group]
    for frame in candidates:
        fields(frame, set(keys))
        require(opaque(frame['exposureRef']) and digest(frame['sha256'])
                and digest(frame['metadataSha256']), 'S1_SELECTION_IDENTITY')
    require(all(len({f[k] for f in candidates}) == 177 for k in keys),
            'S1_SELECTION_REUSE')
    require(digest(selection_sha256) and fingerprint(groups) == selection_sha256,
            'S1_SELECTION_PIN')

    class Snapshot:
        def get(self, key):
            require(key == 'control/transient-confirmatory/' + state_ref + '/state-v1.json',
                    'S1_SNAPSHOT_KEY')
            return raw, None

    def no_jobs(*args):
        raise AssertionError('No job access')

    ledger = ConfirmatoryCampaigns(Snapshot(), state_ref, worker_id, owner_ref, no_jobs)
    state, _ = ledger._read()
    require(bool(state['inputs']), 'S1_EMPTY_SNAPSHOT')
    records = [row['request'] for row in state['inputs']]
    frozen = set()
    for plan in state['plans']:
        if plan['frozenUTC'] is None:
            continue
        refs = plan['request']['inputWitnessRefs']
        require(type(refs) is list and len(refs) == 59 and all(opaque(r) for r in refs)
                and len(set(refs)) == 59, 'S1_FROZEN_REFS')
        frozen.update(refs)
    require(frozen <= {r['witnessRef'] for r in records}, 'S1_FROZEN_INPUT_MISSING')

    def summarize(selected):
        frames = [f for row in selected for f in row['frames']]
        seen = {k: {f[k] for f in frames} for k in keys}
        hits = [{k for k in keys if f[k] in seen[k]} for f in candidates]
        return dict(records=len(selected), matchingCandidates=sum(map(bool, hits)),
                    byKey={k: sum(k in hit for hit in hits) for k in keys})

    counts = {p: summarize([r for r in records if r['purpose'] == p])
              for p in ('DEVELOPMENT', 'SYNTHETIC', 'CONFIRMATORY_RESERVED_REAL')}
    counts['FROZEN'] = summarize([r for r in records if r['witnessRef'] in frozen])
    counts['ALL'] = summarize(records)
    return dict(snapshotSha256=snapshot_sha256, selectionSha256=selection_sha256,
                counts=counts, frameRefsCompared=False, authenticated=False,
                separationEstablished=False, freezeAuthorized=False)
