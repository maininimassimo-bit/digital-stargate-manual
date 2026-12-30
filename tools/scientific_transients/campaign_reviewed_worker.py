"""Join a trusted live review consumer to isolated, ordered frame custody."""
from copy import deepcopy
from tools.pixinsight.local_pilot.broker import require, opaque
from tools.scientific_transients.campaign_custodian import Sequential
from tools.scientific_transients.campaign_triplet import CampaignTriplet
from tools.scientific_transients.campaign_review import review_subject
from tools.scientific_transients.campaign_handoff import validate_handoff
from tools.scientific_transients.attempt_journal import write_new, read_json
from tools.scientific_transients.queue import fields, digest


class _Reviewed(Sequential):
    def _release_evidence(self):
        pins = super()._release_evidence()
        pins.update({self.directory / name: pin for name, pin in self.pins.items()})
        return pins

    def _custody_evidence(self):
        super()._custody_evidence()
        self._records()

    def _records(self):
        for name, pin in self.pins.items():
            require(read_json(self.directory / name)[1] == pin, 'REVIEW_RECORD_CHANGED')

    def _complete(self, intent_sha):
        self._records()
        return super()._complete(intent_sha)

    def _check(self):
        self._records()
        self._check_clock()

    def _entry_evidence(self):
        # Evidence I/O may outlive the review. Only gate new entries here,
        # never the exit observation or release of an existing lease.
        super()._entry_evidence()
        self._check_clock()

    def _check_clock(self):
        now = self.utc_ms()
        require(type(now) is int and self.last <= now < self.expiry, 'REVIEW_TIME')
        self.last = now

    def _review_binding(self, ordinal):
        self._check()
        return dict(reviewConsumptionSha256=self.pins['review-consumed.json'],
                    subjectSha256=self.subject_sha)

    def _spawn(self, directory):
        self._check()
        return super()._spawn(directory)


def run_reviewed(inputs, handoff, event, worker, *, provider, consume, current_sha,
                 reserved_operations, review_ref, ledger_ref, utc_ms, clock, sleep,
                 native_launch_authorized=False, service_activation_sha=None):
    """consume must synchronously verify and commit, never read a saved receipt.

    The provider must independently enforce the live registry and check
    expiry at admission and start. Do not interrupt exit handling on expiry.
    """
    require(native_launch_authorized is True and callable(consume) and provider is not None
            and opaque(review_ref) and opaque(ledger_ref) and callable(clock) and callable(sleep),
            'REVIEW_DEPENDENCIES')
    inputs = tuple(inputs)
    handoff = validate_handoff(handoff)
    reviewed = CampaignTriplet.reopen_registered(*inputs)
    subject = review_subject(reviewed, handoff, event, current_sha=current_sha,
                             reserved_operations=reserved_operations)
    seq = _Reviewed.reopen_registered(*inputs)
    require(seq.selection_sha == reviewed.selection_sha, 'REVIEW_SELECTION')
    seq.subject_sha = subject['subjectSha256']
    intent = dict(subjectSha256=seq.subject_sha, reviewRef=review_ref, ledgerRef=ledger_ref,
                  implicitRetry=False)
    if service_activation_sha is not None:
        require(digest(service_activation_sha), 'SERVICE_ACTIVATION')
        intent['serviceActivationSha256'] = service_activation_sha
    pin = write_new(seq.directory / 'review-intent.json', intent)
    start = utc_ms()
    require(type(start) is int and start > 0, 'REVIEW_CLOCK')
    result = deepcopy(consume(deepcopy(subject), review_ref, ledger_ref))
    hashes = ('arbSha256', 'rqSha256', 'ownerSha256')
    extra = {'serviceActivationSha256'} if service_activation_sha is not None else set()
    fields(result, set(hashes) | extra | {'subjectSha256','reviewRef','ledgerRef','consumedMs',
            'expiresMs','admissionRequested','launchAuthorized','scientificValidation'})
    if extra:
        require(result['serviceActivationSha256'] == service_activation_sha, 'SERVICE_RECEIPT')
    require(result['subjectSha256'] == seq.subject_sha and result['reviewRef'] == review_ref
            and result['ledgerRef'] == ledger_ref and all(digest(result[k]) for k in hashes)
            and len({result[k] for k in hashes}) == 3 and result['launchAuthorized'] is False
            and result['admissionRequested'] is False and result['scientificValidation'] == 'NOT_VALIDATED'
            and type(result['consumedMs']) is int and type(result['expiresMs']) is int
            and start <= result['consumedMs'] < result['expiresMs'], 'REVIEW_CONSUMPTION')
    seq.utc_ms, seq.last, seq.expiry = utc_ms, result['consumedMs'], result['expiresMs']
    seq.pins = {'review-intent.json':pin,
                'review-consumed.json':write_new(seq.directory / 'review-consumed.json', result)}
    seq._check()
    return seq.run_worker(handoff, worker, native_launch_authorized=True,
                          custodian=provider, clock=clock, sleep=sleep)
