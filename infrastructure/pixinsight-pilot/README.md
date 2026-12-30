# Current P5 technical result (2026-10-05)

## Estensione OpenAI — candidato del 10 ottobre 2026

Owner approva il 10 ottobre l’integrazione API OpenAI e l’aggiornamento tecnico. Candidato di pianificazione implementato: opt-in dalla pagina, worker locale con radici/preset verificati, Responses strutturata, prenotazione CAS di un solo invio, limite giornaliero e provenienza nel piano confermato. Chiave solo backend, master locali, nessun avvio nativo automatico. Attivazione protetta, provider/OAT reale e gate di rilascio restano pendenti; P6 Accepted e BKL-051 invariati. [Documentazione tecnica aggiornata](../../docs/project/PIAI-OPENAI-PLANNING-2026-10-10.md). Le sezioni precedenti descrivono la modalità SESSION_ASSISTED storica.

> Stato corrente al 6 ottobre 2026: [baseline dei servizi](../../docs/project/CURRENT_TECHNICAL_BASELINE_2026-10-06.md). Le sezioni precedenti conservano gli snapshot e i limiti delle prove; le note di candidato o consegna pendente sono superate soltanto nei perimetri del riepilogo corrente.

Real Owner portal request, 16 exact M27 sessions and published parent, new supervised native execution (29 operations/15 checkpoints), verified unchanged masters and all final pixels, private delivery and authenticated preview/29 workflow steps: PASS. Stored asset integrity verified by administrative CLI/local comparison; browser local download persistence remains unverified (Owner check requested). Deployed revision `dsg-pixinsight-pilot-p5-target-01` uses reviewed PR #487 digest. P6 and human scientific acceptance remain open. Published M27 unchanged; no automatic publication or paid AI API request. Earlier pending statements below are historical snapshots.

# P4/P5 — authenticated queue and scientific portal

Current status: P4 Owner login and bounded administrative native transport are proven.
P5 portal/delivery is released in #485 and deployed by reviewed image digest.
Real Owner scientific HTTP/UI/native delivery OAT remains pending.
The proposal/P4-specific text below remains historical. P5 adds private preview,
runtime workflow/correlations and immutable scientific context in existing private buckets;
original XISF and full journal stay on the PC. No automatic native launch/publication.
See [P5 procedure](../../docs/project/PIAI-P5-PORTAL-2026-10-05.md).

# P4 â€” authenticated queue and approved cloud activation

Current 2026-10-05 state: Owner-approved resources/credential provisioned and
reviewed image deployed. Real PC HTTPS and bounded HTTP denial checks PASS;
runtime IAM backup/read-back/separate restore PASS. Google Owner login and native
transport OAT remain pending. See the [activation runbook](../../docs/project/PIAI-P4-CLOUD-ACTIVATION-2026-10-05.md).
The proposal-time instructions below are retained for reproducibility; approval
has already been granted. No P5 production command or new publication is enabled.

Owner choice on 2026-10-05: `SESSION_ASSISTED`, using the current assistant
conversation, with zero new paid AI API requests. This is not an autonomous
cloud model or a promise that a closed conversation keeps processing jobs.
Only the two reviewed recipes from P2/P3 can be requested. Master selection,
parameters and paths are registered in a private local configuration.

## Procedure and boundaries

1. The authenticated Owner submits `POST /v1/jobs` with exactly
   `schemaVersion: "1.0"`, opaque 32-hex `requestId` and `inputRef`, approved
   `recipe`, and `aiMode: "SESSION_ASSISTED"`. No JS, path or parameter is admitted.
   The same request returns the same job; changed content under its identity rejects.
   P5 will add the portal controls and session/version relationships; they are absent here.
2. An operator invokes the PC adapter once. It makes outbound HTTPS requests
   to the exact configured Cloud Run origin. No inbound desktop listener,
   scheduled task or background daemon is installed. Redirects, environment
   proxies, plaintext origins and invalid responses are refused.
3. The queue issues one persistent reservation for the configured worker.
   Its first claim durably binds an opaque local root identity; a fresh root
   cannot adopt the queue even before the first progress report. The PC keeps
   `transport/root-identity.json`; it is an identity nonce, not an authentication
   credential. Never clone it to another root or reconstruct a lost binding.
   A repeated claim returns it unchanged, including after a lost response or
   service restart. `OFFLINE` after 120 seconds is a contact diagnostic, not
   job expiry, cancellation, worker reallocation or scientific freshness.
4. The PC binds the request durably, resolves the local allowlist reference,
   and obtains an acknowledged remote `PREPARING` transition before any copy.
   An advanced claim without local binding is refused, even if the root identity
   is preserved. A lost PREPARING response resends identical data before copying.
   It then invokes the existing trusted coordinator to copy and verify masters.
   It never executes server-supplied code or automatically starts PixInsight.
   The operator runs the prepared `run.js` in PixInsight's script menu.
5. Invoke the adapter again to send bounded progress and receive cancellation.
   Cancellation uses the P2 token-bound local marker; an in-flight native
   process can finish first. A request alone does not immediately stop pixels.
6. After explicitly confirming native execution stopped, invoke with
   `--native-stopped`. The existing collector validates hashes, native journal,
   metadata and final pixels before reporting `COMPLETED`. The queue labels
   reports `WORKER_REPORTED_NOT_ATTESTED`; it cannot independently certify the
   desktop, licenses, scientific quality or imported History completeness.
   Nothing uploads photos or publishes the result.

PC command from repository root:

```text
python -m tools.pixinsight.local_pilot.transport --config <private-config.json>
python -m tools.pixinsight.local_pilot.transport --config <private-config.json> --native-stopped
```

Private config fields: `serviceOrigin`, 32-hex `workerId`, absolute existing
`workerRoot`, `registry` mapping opaque input references to complete previously
reviewed P2/P3 requests. The cloud job ID replaces only the local request job ID.
Set the dedicated 256-bit hex bearer credential in `DSG_PIAI_WORKER_TOKEN` in
the operator's environment, never in CLI arguments, Git, portal storage or logs.
The server stores its SHA-256 digest; rotation/revocation is explicit, no
automatic credential creation. Protect the config, journal, reservation tokens
and environment with the Owner account. Local administrator access and trusted
service administrators remain the trust boundary; neither receipt is attestation.

## Failure and recovery

Each PC cycle uses an exclusive create-only lock. A crash retains it; do not
remove it while another adapter or PixInsight run is active. Private immutable
pending reports are resent identically after a network failure. Durable terminal
acknowledgement is reconciled before claiming another job. A partial preparation,
foreign local reservation, rejected collection or unknown input reference becomes
`RECOVERY_REQUIRED`, which freezes assignment. There is no automatic retry of
pixels, job reassignment, forced unlock or expiry.

For ambiguous/crashed work: confirm the adapter and PixInsight have stopped,
preserve all PC evidence and the committed cloud state and recovery copy, inspect
the last verified transition, then quarantine the old root. New root and queue
identity/configuration require deliberate operator recovery; never edit a live
reservation or use a newer uncommitted backup as the current state. Availability
of local state is required: loss of a binding is refused, not rebuilt by replay.

The queue holds at most 16 jobs in one generation-guarded object of at most
1 MiB. Report sequence is bounded to 128 changes. Capacity rejects without
deleting anything. `BackedUpStore` retains a separate immutable candidate before
primary CAS; only the committed primary generation is authoritative. No memory
fallback exists in the deployment. MemoryStore and loopback plaintext are test-only.
Polling/updates create storage operations and retained versions/backups: capacity
bounds are not a cloud spending cap or an infinite-storage guarantee.

## Approved concrete activation proposal

Exact resources and limits: [deployment-plan.json](deployment-plan.json).
Separate Cloud Run `dsg-pixinsight-pilot` (1 CPU/512 MiB, min=0/max=1,
concurrency=1, timeout 60 s), dedicated identity/registry and two private versioned
buckets in europe-west1. No change to the photo ingestion runtime or its buckets.
No scientific images/models are stored in these buckets. Use request-based billing.
Zero paid AI calls does not mean zero infrastructure cost: request CPU, storage
operations/retained versions/recovery candidates, registry/builds and possible
egress are billable. No hard spending cap is supplied. No continuous polling
is enabled; requests are bounded operator invocations.

Owner approval for the new resources and dedicated credential was received on
2026-10-05 under DSG-AEM-001 section 5. Installed PixInsight
licenses remain for this personal single-Owner pilot; no commercial/multiuser rights
are asserted. Partial live cloud OAT is documented separately; no complete OAT is claimed.

After approval and reviewed merge:

1. Read-only verify project/account and absence of the exact resources; create
   only the proposed resources. Buckets: public access prevention, UBLA, versioning,
   no deletion or automatic lifecycle. Identity: primary objectCreator/viewer,
   conditional objectUser only for `control/piai-state.json`; backup creator/viewer
   without delete/overwrite. No access to photo buckets.
2. Generate the credential privately and provision only its digest to the service;
   retain the bearer only on the PC. Reuse the existing Google web client/Owner
   identity with exact portal origin; do not extract any browser token.
3. Build the allowlisted context, retain build receipt and deploy the resolved
   digest with `DSG_PIAI_ACTIVATION=OWNER_AUTHORIZED` plus the seven settings
   checked by `app.py`. Expose service HTTP surface with application authentication;
   buckets remain private. Missing settings or activation refuses startup.
4. Verify actual TLS, anonymous/non-Owner/worker role denial, token provisioning,
   Google Owner login, primary/backup IAM, generation conflicts, committed-state
   restore/read-back, restart/offline/lost-response and cancellation with labelled
   synthetic inputs. Only then register private M27 references for supervised OAT.
5. Use the hidden P4 diagnostic page for the required live Owner-auth check. Its
   destination is pinned by digest; no default service URL or scientific command.
   Review production portal activation as P5 only after live gates; complete P6
   native end-to-end/recovery and Owner acceptance.

Rollback: stop new invocations and revoke the worker credential/server digest,
disable service traffic, retain both buckets and PC evidence. Revert code through
a reviewed commit; never restore an old publication head or delete scientific files.

Primary references: [Cloud Run billing](https://docs.cloud.google.com/run/docs/configuring/billing-settings),
[pricing](https://cloud.google.com/run/pricing),
[service identity](https://docs.cloud.google.com/run/docs/securing/service-identity).

## Verification

### Transient control state isolation

The optional transient component accepts `DSG_TRANSIENT_STATE_REF`, a deployment
setting containing exactly 32 lowercase hexadecimal characters. When explicitly
set, the control object is `control/transient-analysis/<ref>/state-v1.json`.
No arbitrary object path, portal input or automatic namespace selection is accepted.
Omitting the setting preserves `control/transient-analysis-state-v1.json` and its
existing worker/root identity guards. An empty or malformed setting refuses startup.

Use a separately approved reference for a new campaign that must preserve an older
worker's control state. The component does not migrate, reset, adopt or delete that
state or its recovery copies. Reusing a reference with a different worker still
fails identity validation. Primary generation guards and immutable backups apply
to the selected object as before. Provision only the separately approved exact-object
IAM condition; a namespace-prefix grant is unnecessary. An existing deployment
image does not gain this capability from documentation or a repository merge.

The 15 October real OAT stopped at its first worker registration: HTTP 400,
preexisting control state associated with another worker, no new job or native
execution. Previous traffic and the temporary IAM addition were restored. This
local correction is not evidence of a subsequent cloud OAT, deployment permission
or scientific acceptance. A new image/revision and a different exact-object IAM
condition require a fresh operational proposal. Existing queue limits (32 bindings,
32 jobs and 1 MiB) remain; this correction does not establish capacity for the
full 59-triplet campaign.

```text
python -m unittest tools.pixinsight.local_pilot.test_transport
python -m unittest tools.scientific_transients.test_control_namespace
```

Synthetic persistence and actual loopback HTTP cover Owner/worker separation,
idempotency, loss/restart, offline without reassignment, cancellation, conflict,
backup failure, capacity, privacy, redirect denial, one-time local preparation,
supervised collection and recovery. They do not establish deployed Google auth,
TLS/cloud IAM/durability, actual native transport OAT or new scientific acceptance.

## BKL-051 S1 · Confronto preventivo del campione

Il candidato espone `POST /v1/transient-analysis/campaigns/sample-preflight` soltanto
all'Owner autenticato dall'origine configurata. Richiede la coda transienti
autorizzata con profilo `CANDIDATE_59X3_V1` e quattro impostazioni private.

- `DSG_S1_PREFLIGHT_MODE=OWNER_READ_ONLY`
- `DSG_S1_PREFLIGHT_OWNER_REF` identifica l'Owner del registro.
- `DSG_S1_PREFLIGHT_STATE_REF` identifica il registro della campagna.
- `DSG_S1_PREFLIGHT_STATE_SHA256` deve provenire da una verifica indipendente
  del campo `stateSha256` della versione autorizzata del registro.

L'assenza di tutte e quattro disabilita il confronto. Una configurazione
parziale impedisce l'avvio. Se il registro cambia, occorre verificare la
nuova versione prima di aggiornare l'impronta. Il confronto non abilita
altre rotte di campagna, non congela il campione e non avvia lavori.
Questa modifica non distribuisce il servizio.

## BKL-051 S1 · Registrazione opzionale di un lotto

La modalità resta disattivata se mancano tutte le variabili `DSG_S1_BATCH_*`.
Richiede il profilo `CANDIDATE_59X3_V1` e una configurazione separata dal
confronto Owner. La presenza contemporanea delle due configurazioni impedisce
l'avvio. Prima di attivare il servizio verificare in custodia esterna il registro
esistente, la sua completezza, le 59 richieste ordinate e il mandato.

- `DSG_S1_BATCH_MODE=OWNER_AUTHORIZED_SINGLE_BATCH`
- `DSG_S1_BATCH_OWNER_REF` e `DSG_S1_BATCH_STATE_REF` identificano Owner e registro.
- `DSG_S1_BATCH_STATE_SHA256` corrisponde al campo verificato `stateSha256`.
- `DSG_S1_BATCH_REQUESTS_SHA256` è il risultato di `fingerprint` sulla lista ordinata delle richieste.
- `DSG_S1_BATCH_WORKER_SHA256` è l'impronta di una credenziale dedicata distinta dalle due credenziali worker esistenti.

Il worker dedicato invia la lista JSON a
`POST /v1/transient-analysis/worker/campaigns/reserved-batch` senza Origin,
con limite di 128 KiB. La risposta contiene le 59 ricevute private. Il lotto
mantiene la revisione Owner in sospeso. Dopo una risposta persa ispezionare
il registro primario prima di qualsiasi altra operazione. Una copia di recupero
può precedere una scrittura primaria fallita. Dopo la verifica ritirare la
configurazione di scrittura e la credenziale dedicata. Per il confronto Owner
serve una nuova impronta verificata della versione risultante.

Il collaudo HTTP locale usa dati sintetici. Nessuna autorizzazione al rilascio
cloud, al congelamento o all'esecuzione deriva dalla configurazione di prova.
