# Private campaign input archive

This local adapter retains the exact bytes supporting a three-frame campaign
input witness. It does not send a request, start PixInsight, create a job or
authenticate an Owner. It preserves the existing campaign input contract.

The private source JSON has exactly `protocol`, `witness` and `files`.
`protocol` is `DSG_CAMPAIGN_INPUT_SOURCE_V1`; `witness` contains `witnessRef`,
`purpose`, `correlationRef` and the three existing campaign frame records.
Each file record contains `role`, `frameRef`, `path`, `sha256`, `bytes`.
Paths are relative to an existing private source directory. Every frame needs
IMAGE, METADATA and BANDPASS records whose hashes match its witness fields.
Reported complete calibration, uncertainty or time states additionally require
CALIBRATION_PROOF, UNCERTAINTY_PROOF or TIME_PROOF files respectively.

Proof presence and byte integrity do **not** attest the contents. This adapter
does not parse image formats, validate calibration, establish UTC, determine
null truth or prove independence. Arbitrary synthetic bytes used in its tests
are not valid astronomical images. Unknown scientific states remain unknown.
Owner review and all scientific acceptance gates remain separate.

Run from the repository root with private paths and a previously recorded
SHA-256 of the exact source JSON:

```text
python -m tools.scientific_transients.campaign_input_archive prepare --source-root SOURCE --manifest MANIFEST --sha256 SOURCE_SHA256 --archive-root ARCHIVE
python -m tools.scientific_transients.campaign_input_archive export --directory ARCHIVE/WITNESS_REF --sha256 ARCHIVE_SHA256 --output NEW_PRIVATE_OUTPUT
```

Both roots must already exist and must not overlap. Preparation creates a new
witness directory exclusively, retains the original manifest and copies all
referenced files without conversion. The printed hash pins `archive.json`;
retain that hash outside the archive. Export rechecks the pinned index,
manifest and every retained file before writing a new minimized witness JSON.
Its `reportSha256` identifies the actual private source manifest. Original
paths and proof bytes stay private; export alone never transmits anything.

Failures preserve partial files and an opaque failure receipt. Existing
witness directories and output files cannot be overwritten. There is no
implicit resume, retry, deletion or cleanup. Operators must keep source and
archive directories quiescent while preparing or verifying. These checks do
not protect against a privileged actor rewriting both artifacts and their
externally retained hash. Shared metadata or bandpass bytes do not establish
independent exposures or independent scientific controls.

Every inspection reports `NOT_VALIDATED`, zero qualified controls and no
execution authorization. This increment addresses byte provenance only;
it does not complete R02, R09, the full uncertainty model or the milestone.

## Owner preflight before plan creation

When a campaign registry is configured, the existing authenticated Owner can
POST to `/v1/transient-analysis/campaigns/sample-preflight`. Send a JSON object
with exactly four fields. Supply `algorithmSha256` and `contractSha256` for the
intended model and rules, plus two ordered arrays of length 59. Each distinct
`inputWitnessRefs` entry must identify a registered witness. Its corresponding
`witnessSha256s` entry must match the fingerprint of the entire registered input
request, including reportSha256. Image hashes alone are insufficient.

Prepare the payload offline with
`tools.scientific_transients.sample_request.build_request(records, ordered_refs=refs, algorithm_sha256=algorithm, contract_sha256=contract)`.
Use the 59 private worker registration responses as returned by the campaign
service. Supply the intended order and model pins separately. The helper
recomputes each request fingerprint and rejects missing, duplicate, foreign
or non-confirmatory records. It makes no network calls. A self-consistent
record can still be forged. Only the authenticated Owner comparison checks
the pins against the registered state. Keep records and payload private.

This read-only comparison checks the current snapshot against development,
synthetic and previously frozen observations. It uses the same sample blockers
as the plan and returns the selection, registry and input review fingerprints.
A missing registry state or mismatched input fails the request. The scope is
limited to registered records. An empty blocker list cannot attest that all
historical inputs were registered or prove independent controls. No scientific
decision, freeze, plan creation, job or execution authorization follows.
A later freeze reevaluates the sample against the then-current registry.

## DECam primary header check

For DECam campaign inputs use the following export after preparation.

```text
python -m tools.scientific_transients.campaign_input_archive export-decam --directory ARCHIVE/WITNESS_REF --sha256 ARCHIVE_SHA256 --output NEW_PRIVATE_OUTPUT
```

Each METADATA snapshot must contain exactly the original primary header through
the block containing END, including FITS padding. The reader accepts a limited
DECam primary header profile up to 1 MiB. It checks INSTRUME, positive EXPNUM
and the matching eight-digit number in the DTACQNAM acquisition filename.
For exposureRef use the first 32 lowercase hex digits of SHA-256 over compact
ASCII JSON such as `["DECam","exposure","966216"]`, with the decimal number
as a string without leading zeroes. Re-encoding changes image hashes but must
preserve this exposure identity. All three identities must be distinct.

The generic export remains available for other formats. The check is local
and does not authenticate instrument provenance or enforce registry policy.
A legacy reference needs separate reconciliation before comparing samples.

## Private overlap check before registration

Use the offline function `tools.scientific_transients.snapshot_overlap.compare_snapshot`
only with a privately retained registry snapshot. Obtain the raw byte SHA-256,
registry location, worker and Owner identifiers through trusted custody.
Verify the location separately. The snapshot body does not bind the storage key.
Pass the unmodified bytes as `raw`. Pass `groups` as 59 ordered lists of three
objects with exactly `exposureRef`, `sha256` (image) and `metadataSha256`
(primary header). Pin the ordered groups separately with the campaign
`fingerprint` function. Do not send the selection, credentials or registry
contents to a public repository.

```python
report = compare_snapshot(
    raw, groups, snapshot_sha256=snapshot_pin, selection_sha256=selection_pin,
    state_ref=state_ref, worker_id=worker_id, owner_ref=owner_ref,
)
```

Each key counts matching candidate frames once. The combined count is the
union, including partial matches. Frozen records also appear under their
original purpose. Never add those counts together. Investigate every match
privately before proceeding. No frame references are inferred. Missing records,
alternate exposure identifiers and later changes can invalidate a negative
result. The function cannot authenticate a snapshot, approve a sample or
replace the authenticated Owner preflight. It has no network or write port.

### Reading the pinned primary on an authorized host

The optional Python adapter `tools.scientific_transients.primary_overlap.inspect_primary`
uses a caller-provided Google Cloud Storage Bucket. Use only a trusted client
for the approved primary bucket with read access to the exact state object.
Do not use a backup, an alternate endpoint or a requester-supplied bucket.
Obtain the private binding and its independent campaign fingerprint through
authenticated custody. The binding is a dictionary with exactly these fields.

* `bucket`, `stateRef`, `workerId`, `ownerRef` identify the authorized source.
* `generation` is the positive integer generation of the live object.
* `snapshotSha256` covers the complete stored bytes, distinct from the ledger's
  internal state digest.
* `selectionSha256` is the campaign fingerprint of the ordered groups above.

```python
result = inspect_primary(primary_bucket, groups, binding, binding_sha256=approved_pin)
```

The adapter checks the current generation before and after the conditional
download. It returns aggregate comparisons and pins only. Treat them as private.
If the generation changes or the read fails, stop and inspect the source before
considering another attempt. The result is specific to the inspected generation.
No live IAM verification, deployment, registry modification or sample approval
is implied by a successful local test.

## Development history before a reserved batch

`development_origin.initialize_development` is an internal port tested in
memory. It has no HTTP route. A missing live object cannot establish first use.
Before any real call, reconcile the complete development history including
retired registries and recovery copies. Require independent authorization for
a never-used key, bind the primary and backup buckets separately from the
origin pin, authenticate the worker and enforce distinct Owner and worker
identities. Stop if any of these facts is unknown.

The trusted pin covers the S1_DEVELOPMENT_ORIGIN_V1 protocol, object key,
workerId, ownerRef and ordered requests. Only 1 to 441 development triplets
are accepted, leaving room for 59 reserved triplets. Never invent triplets
to fill gaps. The single generation-zero write requires an exact byte and
generation readback. Inspect both stores on any ambiguity, including loss of
the acknowledgement. Never retry automatically. A successful write proves
neither completeness of history nor sample independence.

### Checking for an existing origin

On an authorized host, `origin_inspection.inspect_origin` accepts trusted
read-only primary and recovery bucket handles plus an independently pinned
binding with `primary`, `backup`, `stateRef` and `originSha256`. The latter
identifies the exact ordered development history and identities described
above. Verify it against that history separately before acting.

For each destination the inspector lists retained versions and temporarily
deleted objects separately. It stops on the first prefix collision or API
failure. An orphaned recovery copy also requires investigation. The four
views are not atomic and cannot rule out purged history or other archives.
The result never authorizes a write. Keep the binding and report private.

### After an interrupted initialization

Stop further attempts. Preserve the original ordered requests, independently
pinned origin fingerprint, worker and Owner binding, clock evidence, and all
observed object versions from both authenticated buckets. Record failed reads
separately. Never infer absence from an error.

Use the offline `origin_evidence.compare_origin` with the primary and recovery
observations and original requests. Each observation is a tuple of object key,
positive integer generation and exact bytes. Use `None` for an unobserved copy.
Supply `state_ref`, `worker_id`, `owner_ref`, `origin_sha256` and `recorded_utc`
as keyword arguments. The last argument is the initial UTC timestamp in
Python isoformat with +00:00. A timestamp taken from a copy is only a hypothesis.

The comparator reconstructs the initial bytes in memory and checks the primary
key and content-addressed recovery path. Compare each relevant version.
MATCH means identical bytes for this hypothesis. DIFFERENT can indicate a
later generation, a competing write or a wrong timestamp. UNOBSERVED gives
no evidence of absence. Even two matches cannot distinguish a lost response
from an acknowledged write. Verify storage provenance, version history and
acknowledgement independently. No result authorizes a retry, repair or freeze.

### Single-use origin storage adapter

`origin_storage.create_origin` is an internal worker port without an HTTP
route, production credential or mandate implementation. Keep it disconnected
until the authenticated worker has exclusive custody across both stores and
the Owner has authorized the exact binding after historical reconciliation.
The caller supplies trusted bucket handles and identities. The deployment
must prevent concurrent writers and deletions. Listings cannot provide a
transaction across buckets or prove that a key has never been used.

The trusted `consume_once` provider must validate and durably consume the
independently issued authorization for this binding and these identities.
Persist the proposed timestamp and byte digest with that decision **before**
returning true. Reject expired, replayed or uncertain decisions. A callback
return value alone cannot authenticate a decision. Never accept this provider,
the independent pins or the storage handles from the requesting client.

The adapter checks both prefixes before and after redemption. It uses
generation zero and disables SDK retries for creation. It verifies the
recovery copy before attempting the primary, then verifies both again.
Failures can leave either an orphan or two matching copies. Preserve the
mandate record and inspect the evidence as above. Never release custody on
the assumption that an exception means nothing was written.

### Redemption journal

Pass `origin_redemption.redemption_provider` as a factory for the trusted
worker callback. The authenticated Owner channel must separately pin the
exact permit bytes after approving the historical evidence digest. Keep
the permit alongside that evidence. The digest check alone does not
authenticate an issuer. No route or production issuer is enabled.

Use compact sorted ASCII JSON with protocol S1_DEVELOPMENT_CREATE_ONCE_V1,
bindingSha256, workerId, ownerRef, journal (bucket name), historySha256,
notBefore and expires (Python UTC isoformat with +00:00). The binding pins
both stores and the exact development batch. Require a trusted UTC clock.
Validity covers redemption through readback. A timeout or expiry during
redemption may leave the binding consumed without any scientific copy.

Provision one fixed, independent, append-only journal across workers and
renewals. Require conditional create and read, forbid deletion, overwrite,
lifecycle expiry and journal substitution. Generation zero on the fixed
binding key serializes redemption only while that record remains live.
Keep exclusive custody across the data stores separately. On any failure
inspect the journal and both stores before making any operational decision.

### Owner approval and worker handoff

`origin_owner.publish_approval` reuses the portal Google identity verifier.
Only the bearer token and the explicit decision (action
`APPROVE_S1_DEVELOPMENT_ORIGIN` and permitSha256) may come from the caller.
Pin the OAuth audience, verified account to ownerRef mapping, approved
history digest, exact permit and bucket identities independently. The
token authenticates an account. It is not a signature over the permit.
Never persist it. The private adapter exposes no route. Any future portal
integration must retain origin checks and display the exact proposal.

Only the Owner service may create approval objects. Give the worker
read-only access to that separate immutable store. Supply the returned
generation via a trusted handoff to `origin_owner.approved_provider`.
It rechecks the exact bytes at that generation before journal consumption.
Use distinct stores for approvals, journal, recovery and primary data.
Enforce these permissions and immutability outside this code. A changed
generation, damaged approval or uncertain publication requires inspection.
Local tests substitute the identity verifier and storage. Live IAM,
historical reconciliation and production authorization remain external.

### Single worker dispatch

Use only `origin_worker.dispatch` for the integrated development path.
It accepts no caller-supplied redemption function. The authenticated worker
must use a dedicated random 64-character lowercase hex bearer and an
independently protected configuration fingerprint. Never expose the bearer,
bucket handles, configuration or its pin in the request body or logs.
Pin the worker and Owner references, bearer digest, approval store and
generation, journal, permit, history and storage binding in the configuration.
All four stores must be distinct.

An independent history review must reconcile live, retired, deleted and
potentially purged registries before issuing the decision. Retain the
evidence package separately. Use compact sorted ASCII JSON with protocol
S1_HISTORY_DECISION_V1, bindingSha256, ownerRef, evidenceSha256 and decision
FIRST_USE_CONFIRMED. The permit and deployment both pin those exact bytes.
No listing or local test produces a historical clearance. A digest ties the
decision to evidence but cannot establish its truth.

The private dispatch caller must now supply the exact nonempty reviewed
package as keyword-only `evidence_bytes`. Retrieve it through the trusted
custody channel, with size and access controls before loading it. Do not
grant the worker additional storage permissions. Keep the bytes out of
logs and public reports. No decoding, newline conversion, decompression
or repacking is performed. Dispatch compares SHA-256 with evidenceSha256
before any object operations. A missing or mismatched package stops the
call without consuming the permit. A match does not close gaps in history.

This private entry point is disconnected from the running service. It
requires trusted deployment, exclusive custody, independently verified IAM
and controlled access to the underlying helpers. It does not acquire a
distributed lock or enable cloud operations by itself.

### Lost dispatch response

Keep custody and stop all writes. Preserve the original binding, ordered
development requests, independently pinned permit bytes, and authenticated
observations from the journal, primary and recovery buckets. Each observation
is a tuple of object key, positive integer generation and exact stored bytes.
Capture the bucket identity and provenance separately. Never infer the
permit pin from the journal or use a new namespace to retry.

Use origin_reconciliation.inspect_spent offline with the journal observation
and both snapshot observations. Pass None for an unobserved snapshot. If the
journal is unavailable, stop for manual investigation. The check rebuilds
the expected snapshot using the recorded proposal time, including after
permit expiry. It compares each copy independently. UNOBSERVED can mean a
failed read. DIFFERENT requires investigation. Even two MATCH results leave
acknowledgement and historical clearance unresolved. Preserve the original
evidence on every exception. All outcomes require manual review and none
authorize another dispatch, repair or registration.

For private collection under exclusive custody, origin_capture.capture_spent
accepts externally authenticated primary, backup and journal handles along
with the binding, ordered requests, permit bytes and independent permit pin.
It reads the current journal first and reconstructs the expected recovery
key before reading either state copy. Each observed object is bounded and
read against its generation with an additional metadata check. A missing
journal or any read error stops collection. A missing current snapshot
is UNOBSERVED. Reads are separate and do not establish a common instant.

The result includes raw private observations for restricted evidence storage.
Never print the result, return it from a public endpoint or commit it to Git.
Preserve the independent provenance and original object versions separately.
This helper cannot attest IAM, detect historical purges, or issue approvals.

For a repeatability check, call `origin_capture.capture_stable_spent` with
the same arguments under a single uninterrupted custody interval. It compares
two full captures including keys, generations, bytes and missing observations.
A generation change alone fails the check. A read error propagates without
retry. On agreement the private result includes `matchingCaptures=2`.
Two equal reads can both miss a snapshot or an intervening change. Preserve
independent evidence and require manual review even when both copies match.

### Three-job correlation before dispatch

`campaign_handoff.make_handoff` accepts trusted common identifiers and
three ordered job records. Each request, binding reference, binding digest
and input digest must be distinct within the triplet. Keep the resulting
record private. Its self-hash detects inconsistency, not substitution.

`inspect_remote` requires an independently authenticated read-only transport
and a handoff verified against the trusted plan. It compares all three
technical projections in order and stops on a mismatch. A match means each
projection was queued, unrevoked and unconsumed at its own read time.
These reads do not constitute an atomic snapshot. Never infer freshness
at reservation time, restore a lease, or launch from this result. This
module installs no endpoint and does not activate campaign dispatch.

### Isolated campaign queue

The private queue methods require the isolated capacity profile and the
exact in-process object installed by trusted composition. The caller must
authenticate the plan, namespace, admission and origin against the registry.
The object is not a network credential. No such composition is enabled here.

Each namespace, intent digest and frame ordinal permits one projected job.
Repeating an identical projection returns a view without a lease. An ordinary
job and a campaign job cannot share a binding in either creation order.
The generic claim and reservation paths refuse protected jobs. A repeated
identical campaign reservation requires reconciliation and never reissues
the lease. Keep the queue store private and integrity protected.

### Trusted registry and queue composition

Construct `CampaignQueue(campaigns, queue)` only in an isolated trusted
process using the same store object, worker identity and dedicated campaign
capacity profile. Pin both registry keys and the external storage identity
independently. The namespace digest covers logical keys, worker and Owner,
not the physical backend. Never change the composition during use.

Resolve historical admissions with their original configuration before
switching. The first namespace write checks every plan for open admissions
inside the registry compare-and-swap. It does not adopt historical intents.
Do not use the adapter as a migration or first-use approval.

Prepare a dispatch from the frozen context, then project its three ordered
jobs. Registry admission and queue reservation are separate writes. On any
unknown result stop and retain the evidence. A read receipt cannot authorize
a retry. Unreserved closure requires the exact cancelled, never-attempted
queue record. After reservation use the matching terminal job and independent
stop evidence. A reported stop is not proof of process exit.

The HTTP handler exposes campaign queue routes only when explicitly passed
a CampaignQueue bound to its campaign registry and transient queue. The Owner
can inspect review receipts and dispatch contexts, prepare dispatch intents,
project jobs, inspect receipts and close unreserved jobs. Only the transient
worker can reserve once and report frame closures. Both roles can read the
technical context through their respective authenticated routes. The legacy
worker credential grants neither role.

Offline tests use loopback HTTP, in-memory storage and synthetic evidence.
The default handler leaves these routes disabled. This change does not deploy
the service, request R4 admission, launch native software or accept science.

### Sequential triplet worker

Use the local configuration digest to pin the dispatch context, archive and
three ordered operator plans. The worker CLI separates local preflight and
preparation from authenticated registration. Export an Owner proposal only
after all three registration acknowledgements are retained. The Owner must
project the jobs separately and provide the matching handoff. Preserve the
entire operation directory after any uncertain result. Never retry by
changing identifiers or deleting records.

The standalone CLI refuses run-worker even with the launch flag. Offline
tests explicitly inject a mock supervisor. A callable is a dependency of the
trusted caller, not proof of R4 admission. No operational R4 adapter is
provided here. Each frame requires a complete measurement receipt, a matching
owned process with zero exit code and a stored closure acknowledgement before
advancing. Three technical completions grant zero scientific acceptances.

Before reviewing a registered triplet, reopen it with `reopen_registered`.
Pass the authenticated Owner dispatch event, the matching worker handoff,
the independently pinned CURRENT digest and the complete set of reserved
operation IDs to `campaign_review.review_subject`. The output binds all three
operator plans to their respective manifests and job selections. Keep this
private correlation record with the review. Recompute it on fresh inputs and
compare the entire subject before signing. This offline function cannot
authenticate the source, prove freshness, acquire a lock or grant admission.

### Offline S1 signature inspection

Pass canonical bytes from the Python broker encoder to `inspectReviews` in
`campaign_review_chain.mjs`. Supply the independently recomputed subject
digest, a pinned S1 trust digest, the expected review reference and a trusted
UTC clock in milliseconds. Use four distinct Ed25519 SPKI public keys for
ARB, RQ, Owner and supervisor. The last key is reserved for supervision and
cannot replace a reviewer. F06 receipts are outside this scope.

RQ binds the complete signed ARB packet. Owner binds both signed reviews
to the same subject and permits submission only within the half-open interval
from issue to expiry. Inspection is repeatable. It does not certify key
provenance, enforce a maximum mandate lifetime, consume a reference, request
R4 admission or authorize launch. Production requires independent key
attestation, live policy and time checks, single-use custody and an R4 adapter.
The tests generate ephemeral keys and exercise no operational signing service.

For service enrollment, `possessionChallenge` produces canonical bytes for
one role. `inspectPossession` verifies all four signed packets against the
same independently pinned enrollment context. The context binds the host,
CURRENT digest, S1 trust digest, issue and expiry times, challenge nonce and
one service SID and worker digest per role. Supply canonical bytes and an
independently observed context. The caller must attest the installed service
identities and code, generate a fresh nonce and prevent reuse. A valid proof
shows possession of signing keys only. It cannot establish where signing
occurred. No F06 enrollment is accepted as S1 authority. This verifier is
separate from review consumption and never provisions a service.

### Single-use custody in an isolated local replica

`campaign_custody.mjs` verifies the signed packets inside an immediate SQLite
transaction. The review, subject, intent, selection, handoff, signed Owner
packet and six operation/reservation identifiers occupy twelve unique slots.
All workers must use one trusted local database, pre-provisioned with the
schema in the tests. Pin the file identity and ledger reference externally.
Protect its directory, schema and history from replacement, deletion and
rollback. Never use a network share or separate per-worker copies.

Expiry or a collision detected before commit rolls back the transaction.
Expiry during commit can leave all slots spent with a failed readback.
Once committed, all slots stay spent. Stop on any uncertainty and
inspect independently before further action. Never recreate the database or
retry automatically. A successful return grants no R4 admission. Hardware
power loss, privileged rollback, operational service isolation and the
production link to R4 remain unqualified.

### Sequential custody adapter

The worker-only `campaign_custodian.Sequential` requires a trusted provider
for each ordered plan. The provider must acquire the exact operation, keep
the original handles, check liveness on each transition and attest the
matching exit and closure. The adapter checks the lease, correlates the
retained closure with the transport response and records a release before
advancing. Unknown outcomes stop the sequence without automatic release.
Preserve the complete directory and independently reconcile both registries.

The Windows replica used an isolated registry, three harmless Python
witnesses and simulated measurements. No provider for the canonical registry
is installed by this module. The adapter does not verify signed mandates or
consume the SQLite ledger. Production must bind those controls to the live
provider before requesting the first lease. Neither a test provider nor
the caller's launch flag establishes authority.

### Reviewed worker boundary

`campaign_reviewed_worker.run_reviewed` recomputes the subject from a
pristine registered package. A trusted caller supplies the live consumer,
the independent pins, the clock and a custody provider. Persist the review
intent before calling the consumer. Only accept its direct response after
signature verification and atomic consumption. A previously saved receipt
must never be used as the consumer. Each frame binds both the reviewed
subject and the retained consumption digest. Check time before requesting
custody and before spawning. Expiry must not interrupt controlled shutdown.
The provider remains responsible for enforcing time and authorization inside
its own critical section. Lost responses or altered evidence require
independent reconciliation. The local replica uses ephemeral signatures and
an isolated registry. No production trust or admission is provisioned.

The worker retains digests of the custody intent, acquisition, stop evidence,
closure intent and acknowledgement, release intent and final release for
each frame. It rechecks the available records, including review records,
after provider acknowledgement verification before requesting release,
and again after release before advancing. A mismatch stops the sequence.
An error after the provider acts cannot undo a release. Inspect both
registries before recovery.

On local fixed Windows volumes the client holds read handles that deny
write and delete sharing for the pinned review and custody files, including
previous releases. The interval starts before acknowledgement verification
and ends after recording the release. Ancestors are held against deletion.
The client rejects reparse points, multiple links, duplicate file identities
and records outside 1 byte to 1 MiB. It checks reopened identities and hashes
before and after acknowledgement verification and on normal context exit.
This addresses ordinary conflicting opens. It provides no protection against
existing writable mappings or privileged interference. Other platforms run
offline byte checks only. The provider must still protect the registry and
enforce the binding under its exclusive lock. This grants no R4 admission.

### Lost release response

For an unresolved local release intent, `campaign_release_observation.inspect_release`
compares a supplied snapshot with independently retained acquisition and original
parent byte hashes, operation, reservation, binding and acknowledgement. The
caller must check the registry and lock identities, hold the exclusive lock,
verify those trusted inputs and read the records consistently. Only proven
absence of a file may be passed as `None`. Abort on any other read error.
An exact active record or a consistent zero-exit release can be reported.
The result describes records only. It cannot prove live process state or
authenticate the release by itself. Any conflict requires inspection.
Neither outcome permits replay, local receipt synthesis or advancing the triplet.

### S1 service review consumption (offline integration)

`consumeServiceReviews` requires a separately provisioned, rollback-protected
`DSG_S1_SERVICE_CONSUMPTION_V1` ledger. The original consumer rejects that
protocol and the service consumer rejects the original ledger. Never use a
second ledger to resubmit an existing campaign. The protected caller must
select the service consumer exclusively and maintain a single authoritative
history, including reconciliation of any previous stores.

The trusted observer must supply the live service identities, worker hashes,
fresh challenge, current manifest and reserved operation list. An independent
authority must pin the SHA-256 of the canonical JSON object with protocol
`DSG_BKL051_S1_SERVICE_SCOPE_V1`, ledgerRef, reviewRef, subjectSha256,
contextSha256, trustSha256 and proofSetSha256. Never compute the expected pin
from an incoming request. The transaction verifies all four possession proofs
and the ARB, RQ and Owner chain. It consumes the nonce, context, proof set and
activation alongside the twelve review claims. The earlier expiry applies.
The service caller must supply that independent digest to `run_reviewed`
as `service_activation_sha`. Intent and consumption records both retain it.
The historical and service receipt formats are mutually exclusive.

For reconciliation, call `inspectServiceClaims` only with a protected,
quiescent DELETE-mode ledger, its independently verified file identity and
the original trusted review and service inputs. Keep the path and its
ancestors protected throughout the read. The read-only transaction uses the
recorded consumption time to verify historical signatures and checks the
exact set of 16 identifiers, including any conflicting review or Owner rows.
The result describes matching rows only. It cannot prove freshness, ledger
continuity, time-budget compliance, process exit or the state of R4.
Missing, partial or conflicting records require separate investigation.
No result or error permits replay, receipt reconstruction, launch or release.

The fixture uses ephemeral keys and synthetic service identities. It cannot
attest the live Windows token, authorize deployment or grant R4 admission.
The provider must check the live configuration again at admission and start.

During reviewed worker dispatch, a local clock or remaining-budget rejection
can be hidden by a generic transport failure. After attempting to record
`unconfirmed.json`, the worker tries to create `review-time-stop.json` once.
The diagnostic binds the zero-based frame ordinal to the consumption receipt
digest. `REVIEW_TIME` covers an invalid clock value, a backward step or expiry.
`WINDOW_REMAINING` indicates insufficient time for the remaining launch budget.
Neither the presence nor absence of this file proves process exit or permits
retry, admission or release. Preserve conflicting records for reconciliation.

For a timed service triplet the protected caller must select
`consumePlannedServiceReviews(input, plans, overheadMs, policySha256)`
exclusively. Pass three original Buffer snapshots in frame order after
full Python OperatorPlan validation. Keep them protected through dispatch.
The consumer checks the reviewed digests, identities and all three timeout
bounds. It adds the first two execution timeouts to a positive safe integer
overhead in milliseconds covering preparation, controlled shutdowns,
acknowledgments, handoffs through the third launch and margin. The third
execution follows the last launch. The budget does not limit shutdown.

Obtain the policy digest independently from protected configuration.
It is the SHA-256 of compact ASCII JSON for the ordered array
`["DSG_S1_WINDOW_V1",ledgerRef,reviewRef,subjectSha256,serviceActivationSha256,overheadMs]`.
Do not derive the expected digest or overhead from a request, a lab timeout
or an average. Never fall back to the lower-level numeric budget function.
Both expiries must strictly exceed the budget from each check inside the
transaction. Insufficient time before commit leaves no new claims. Loss
of the margin after commit leaves all claims spent. Any failed call requires
inspection without automatic retry or fallback to another consumer.
This check neither extends a deadline nor guarantees completion. Enforce
actual expiry again under R4 custody at each acquisition and launch.

The protected Python entry is `campaign_reviewed_worker.run_planned`.
Supply service_activation_sha, window_policy_sha and overhead_ms from
protected configuration. Its synchronous consumer receives the subject,
review and ledger references, a tuple of three verified byte snapshots,
overhead and policy digest. Deliver those bytes unchanged to the planned
Node consumer. Its live receipt must echo windowPolicySha256 and requiredMs.
Python independently recomputes both, verifies remaining time after local
publication and binds them and expiresMs to each custody request. A mismatch
or lost margin after consumption requires inspection without resubmission.
No historical consumer is a fallback. The adapter does not install a service.

After evidence I/O, immediately before each acquisition and spawn, the
planned worker requires strictly more time than the remaining execution
timeouts before the third launch. The first frame reserves both earlier
timeouts, the second reserves its own, and the third requires an unexpired
review. The initial overhead is shared across the sequence. These checks
cannot guarantee enough time for future I/O. They do not gate exit
observation or release. A refusal after acquisition requires inspection
of the held lease and never authorizes a retry.
