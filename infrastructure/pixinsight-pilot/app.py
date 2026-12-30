"""P4 cloud candidate. No resources or credentials are created by this program."""
import os
from http.server import HTTPServer
from tools.pixinsight.local_pilot.broker import Broker, require
from tools.pixinsight.local_pilot.transport_http import handler_for, google_owner
from tools.scientific_registry.ingestion_storage import BackedUpStore, GCSStore
from tools.pixinsight.local_pilot.scientific_portal import ScientificPortal
from tools.pixinsight.local_pilot.broker import decode
import urllib.request
from tools.scientific_transients.queue import TransientQueue
from tools.pixinsight.local_pilot.openai_planner import OpenAIPlanner


def transient_component(store, legacy_worker_id, legacy_digest):
    """Optional namespace; absent settings leave the accepted PIAI runtime alone."""
    activation = os.environ.get("DSG_TRANSIENT_ACTIVATION")
    if activation is None:
        return None, None
    require(activation == "OWNER_AUTHORIZED", "TRANSIENT_ACTIVATION_REQUIRED")
    worker_id = os.environ["DSG_TRANSIENT_WORKER_ID"]
    worker_digest = os.environ["DSG_TRANSIENT_WORKER_SHA256"]
    require(worker_id != legacy_worker_id and worker_digest != legacy_digest,
            "TRANSIENT_DISTINCT_IDENTITY_REQUIRED")
    return TransientQueue(store, worker_id,
                          state_ref=os.environ.get("DSG_TRANSIENT_STATE_REF"),
                          capacity_profile=os.environ.get("DSG_TRANSIENT_CAPACITY_PROFILE")), worker_digest


def sample_reader(store, transient):
    """Optional Owner comparison against one externally pinned private snapshot."""
    from tools.scientific_transients.confirmatory_campaign import ConfirmatoryCampaigns
    from tools.scientific_transients.queue import CAMPAIGN_PROFILE, digest
    prefix = 'DSG_S1_PREFLIGHT_'
    keys = {'MODE', 'OWNER_REF', 'STATE_REF', 'STATE_SHA256'}
    supplied = {k[len(prefix):] for k in os.environ if k.startswith(prefix)}
    if not supplied:
        return None
    require(supplied == keys and os.environ[prefix+'MODE'] == 'OWNER_READ_ONLY',
            'S1_PREFLIGHT_CONFIGURATION')
    require(transient is not None and transient.store is store and
            transient.capacity_profile == CAMPAIGN_PROFILE, 'S1_PREFLIGHT_QUEUE')
    owner = os.environ[prefix+'OWNER_REF']
    ref = os.environ[prefix+'STATE_REF']
    pin = os.environ[prefix+'STATE_SHA256']
    require(digest(pin) and owner != transient.worker_id, 'S1_PREFLIGHT_BINDING')

    class SnapshotStore:
        def get(self, key):
            require(key == 'control/transient-confirmatory/'+ref+'/state-v1.json',
                    'S1_PREFLIGHT_KEY')
            return store.get(key)

    def no_jobs(*args):
        raise RuntimeError('S1_PREFLIGHT_NO_JOBS')

    ledger = ConfirmatoryCampaigns(SnapshotStore(), ref, transient.worker_id, owner, no_jobs)

    def compare(request):
        result = ledger.sample_preflight(request, expected_state_sha256=pin)
        require(result['registryStateSha256'] == pin, 'S1_PREFLIGHT_STATE_CHANGED')
        return result

    return compare


def reserved_batch_binding(store, transient):
    """Optional one-batch configuration. No creation of a missing registry."""
    from tools.scientific_transients.confirmatory_campaign import ConfirmatoryCampaigns
    from tools.scientific_transients.queue import CAMPAIGN_PROFILE, digest
    prefix = 'DSG_S1_BATCH_'
    config = {k[len(prefix):]: v for k, v in os.environ.items() if k.startswith(prefix)}
    if not config:
        return None
    keys = {'MODE', 'OWNER_REF', 'STATE_REF', 'STATE_SHA256', 'REQUESTS_SHA256', 'WORKER_SHA256'}
    require(set(config) == keys and config['MODE'] == 'OWNER_AUTHORIZED_SINGLE_BATCH'
            and not any(k.startswith('DSG_S1_PREFLIGHT_') for k in os.environ),
            'S1_BATCH_CONFIGURATION')
    require(transient is not None and transient.store is store
            and transient.capacity_profile == CAMPAIGN_PROFILE
            and transient.worker_id != config['OWNER_REF'], 'S1_BATCH_QUEUE')
    pins = tuple(config[k] for k in ('STATE_SHA256', 'REQUESTS_SHA256', 'WORKER_SHA256'))
    require(all(digest(v) for v in pins) and len(set(pins)) == 3, 'S1_BATCH_PINS')

    def no_jobs(*args):
        raise RuntimeError('S1_BATCH_NO_JOBS')

    ledger = ConfirmatoryCampaigns(store, config['STATE_REF'], transient.worker_id,
                                  config['OWNER_REF'], no_jobs)
    return (ledger, *pins)


def public_bytes(url):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *_):
            return None
    opener = urllib.request.build_opener(NoRedirect())
    with opener.open(url, timeout=30) as response:
        raw = response.read(16 * 1024 * 1024 + 1)
        require(response.status == 200 and response.url == url and len(raw) <= 16 * 1024 * 1024, "SOURCE_UNAVAILABLE")
        return raw


def main():
    require(os.environ.get("DSG_PIAI_ACTIVATION") == "OWNER_AUTHORIZED", "ACTIVATION_REQUIRED")
    names = ["DSG_PIAI_PRIMARY_BUCKET", "DSG_PIAI_BACKUP_BUCKET", "DSG_PIAI_WORKER_ID",
             "DSG_PIAI_WORKER_SHA256", "DSG_PIAI_GOOGLE_CLIENT_ID", "DSG_PIAI_OWNER_EMAIL", "DSG_PIAI_PORTAL_ORIGIN"]
    settings = {name: os.environ[name] for name in names}
    require(settings[names[0]] != settings[names[1]], "SEPARATE_BACKUP_REQUIRED")
    require(settings[names[6]].startswith("https://"), "PORTAL_HTTPS_REQUIRED")
    store = BackedUpStore(GCSStore(settings[names[0]]), GCSStore(settings[names[1]]))
    broker = Broker(store, settings[names[2]])
    planner = OpenAIPlanner.from_environment()
    adaptive = None
    if os.environ.get('DSG_PIAI_ADAPTIVE') is not None:
        require(os.environ['DSG_PIAI_ADAPTIVE'] == 'LOCAL_WORKER_VERIFIED' and planner is not None,
                'ADAPTIVE_COORDINATED_ACTIVATION_REQUIRED')
        from tools.pixinsight.local_pilot.checkpoint_provider import CheckpointProvider
        adaptive = CheckpointProvider(os.environ.get('OPENAI_API_KEY',''), planner.model)
    scientific = ScientificPortal(broker,
        lambda: public_bytes(settings[names[6]] + "/digital-stargate-manual/data/scientific-session-catalog.json"),
        lambda: decode(public_bytes("https://dsg-scientific-photo-ingestion-183451329061.europe-west1.run.app/v1/gallery")),
        planner=planner, adaptive_provider=adaptive)
    transient, transient_digest = transient_component(store, settings[names[2]], settings[names[3]])
    handler = handler_for(broker,
        lambda token: google_owner(token, settings[names[4]], settings[names[5]]), settings[names[6]], settings[names[3]], scientific,
        transient, transient_digest, sample_reader=sample_reader(store, transient),
        reserved_batch=reserved_batch_binding(store, transient))
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), handler).serve_forever()


if __name__ == "__main__":
    main()
