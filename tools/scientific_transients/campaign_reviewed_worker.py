"""Join a trusted live review consumer to isolated, ordered frame custody."""
from copy import deepcopy
from tools.pixinsight.local_pilot.broker import ProtocolError, require, opaque, encode
from tools.scientific_transients.campaign_custodian import Sequential
from tools.scientific_transients.campaign_triplet import CampaignTriplet
from tools.scientific_transients.campaign_review import review_subject
from tools.scientific_transients.confirmatory_campaign import fingerprint
from tools.scientific_transients.campaign_handoff import validate_handoff
from tools.scientific_transients.attempt_journal import write_new, read_json
from tools.scientific_transients.queue import fields, digest


class _Reviewed(Sequential):
    def _time_guard(self, ok, reason):
        if not ok and self._time_stop is None:
            self._time_stop = reason
        require(ok, reason)

    def _unconfirmed(self):
        super()._unconfirmed()
        # A transport may replace the original exception. Preserve only a
        # local guard code, never arbitrary exception text or an exit claim.
        if self._time_stop is None:
            return
        try:
            write_new(self.directory / 'review-time-stop.json', dict(
                reason=self._time_stop, ordinal=self._next,
                reviewConsumptionSha256=self.pins['review-consumed.json'],
                state=self.phase, implicitReplay=False, nativeStoppedAttested=False))
        except (OSError, ProtocolError):
            pass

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
        if self.window:
            self._time_guard(self.expiry - self.last > self.remaining_ms[self._next], 'WINDOW_REMAINING')

    def _check_clock(self):
        now = self.utc_ms()
        self._time_guard(type(now) is int and self.last <= now < self.expiry, 'REVIEW_TIME')
        self.last = now

    def _review_binding(self, ordinal):
        self._check()
        binding = dict(reviewConsumptionSha256=self.pins['review-consumed.json'],
                       subjectSha256=self.subject_sha)
        if self.window:
            binding.update(self.window, expiresMs=self.expiry)
        return binding

    def _spawn(self, directory):
        self._check()
        return super()._spawn(directory)


def run_planned(inputs, handoff, event, worker, *, service_activation_sha,
                window_policy_sha, overhead_ms, **options):
    """Protected caller entry. Never infer the timed mode from request fields."""
    require(service_activation_sha is not None and window_policy_sha is not None
            and overhead_ms is not None, 'WINDOW_CONFIG')
    return run_reviewed(inputs, handoff, event, worker, service_activation_sha=service_activation_sha,
                        window_policy_sha=window_policy_sha, overhead_ms=overhead_ms, **options)


def run_reviewed(inputs, handoff, event, worker, *, provider, consume, current_sha,
                 reserved_operations, review_ref, ledger_ref, utc_ms, clock, sleep,
                 native_launch_authorized=False, service_activation_sha=None,
                 window_policy_sha=None, overhead_ms=None):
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
    seq.window = {}
    if window_policy_sha is not None or overhead_ms is not None:
        require(service_activation_sha is not None and digest(window_policy_sha)
                and type(overhead_ms) is int and 0 < overhead_ms < 2**53, 'WINDOW_CONFIG')
        require(fingerprint(['DSG_S1_WINDOW_V1', ledger_ref, review_ref, seq.subject_sha,
                             service_activation_sha, overhead_ms]) == window_policy_sha, 'WINDOW_POLICY')
        snapshots = []
        timeouts = []
        required = overhead_ms
        for i, plan in enumerate(seq.plans):
            plan.verify()
            require(plan.sha == subject['frames'][i]['operatorPlanSha256']
                    and fingerprint(plan.value) == plan.sha, 'WINDOW_PLAN')
            snapshots.append(encode(plan.value))
            if i < 2:
                timeouts.append(1000 * plan.value['timeoutSeconds'])
                required += timeouts[-1]
        # Freeze the time still needed before the third launch. The initial
        # overhead covers the entire sequence and cannot be charged per frame.
        seq.remaining_ms = (sum(timeouts), timeouts[1], 0)
        require(required < 2**53, 'WINDOW_RANGE')
        seq.window = dict(windowPolicySha256=window_policy_sha, requiredMs=required)
        intent.update(seq.window)
    pin = write_new(seq.directory / 'review-intent.json', intent)
    start = utc_ms()
    require(type(start) is int and start > 0, 'REVIEW_CLOCK')
    args = (deepcopy(subject), review_ref, ledger_ref)
    if seq.window:
        args += (tuple(snapshots), overhead_ms, window_policy_sha)
    result = deepcopy(consume(*args))
    hashes = ('arbSha256', 'rqSha256', 'ownerSha256')
    extra = {'serviceActivationSha256'} if service_activation_sha is not None else set()
    fields(result, set(hashes) | extra | set(seq.window) | {'subjectSha256','reviewRef','ledgerRef','consumedMs',
            'expiresMs','admissionRequested','launchAuthorized','scientificValidation'})
    if extra:
        require(result['serviceActivationSha256'] == service_activation_sha, 'SERVICE_RECEIPT')
    require(result['subjectSha256'] == seq.subject_sha and result['reviewRef'] == review_ref
            and result['ledgerRef'] == ledger_ref and all(digest(result[k]) for k in hashes)
            and len({result[k] for k in hashes}) == 3 and result['launchAuthorized'] is False
            and result['admissionRequested'] is False and result['scientificValidation'] == 'NOT_VALIDATED'
            and type(result['consumedMs']) is int and type(result['expiresMs']) is int
            and start <= result['consumedMs'] < result['expiresMs'], 'REVIEW_CONSUMPTION')
    if seq.window:
        require(type(result['requiredMs']) is int
                and all(result[k] == v for k,v in seq.window.items()), 'WINDOW_RECEIPT')
    seq._time_stop = None
    seq.utc_ms, seq.last, seq.expiry = utc_ms, result['consumedMs'], result['expiresMs']
    seq.pins = {'review-intent.json':pin,
                'review-consumed.json':write_new(seq.directory / 'review-consumed.json', result)}
    seq._check()
    if seq.window:
        require(seq.expiry - seq.last > required, 'WINDOW_RECEIPT')
    return seq.run_worker(handoff, worker, native_launch_authorized=True,
                          custodian=provider, clock=clock, sleep=sleep)
