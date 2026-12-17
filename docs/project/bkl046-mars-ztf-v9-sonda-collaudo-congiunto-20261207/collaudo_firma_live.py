"""Exercise the actual orientation authority with a fixture trust and independent observer."""
from base64 import b64decode, b64encode
from contextlib import contextmanager, ExitStack
import json
from pathlib import Path
import subprocess
from uuid import uuid4

from applicazione import observe_spawn
from canale_osservatore_sonda import ObserverChannel
from conferma import PIPE_PREFIX, wire
from hashlib import sha256
from permessi_sonda import ProbeAuthority
from rilascio import read_reply
from vault_dpapi import NODE, primitives
from vault_sonda import bind_vault

HERE = Path(__file__).parent


@contextmanager
def node(*argv):
    process = subprocess.Popen([str(NODE), *map(str, argv)], stdin=subprocess.PIPE,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        yield process
    finally:
        process.stdin.close()
        assert process.wait(timeout=5) == 0 and not process.stderr.read()


def prepare_fixture(root, admitted):
    with node(HERE / "firma-fixture.cjs") as owner:
        initial = read_reply(owner.stdout, 5, maximum=16384)
    result = subprocess.run([str(NODE), "-e", "console.log(require(process.argv[1]).directoryIdentity(process.argv[2]))",
                             str(HERE / "consumo-sonda.cjs"), str(root)], capture_output=True, check=True)
    configuration = dict(initial["config"], claimDirectory=str(root), claimIdentity=result.stdout.decode().strip())
    secret = bytearray(b64decode(initial.pop("fixtureKey"), validate=True))
    crypt, _, _ = primitives()
    try:
        protected = bytes(crypt(secret, True))
    finally:
        secret[:] = bytes(len(secret))
    with node(HERE / "ponte-sonda.cjs") as bridge:
        verifier = ProbeAuthority(bridge, configuration, read_live=lambda: admitted, read_prepared=None,
                                  read_close=None, read_exit=None, fetch_packet=None)
        claim = verifier.acquire()
        assert verifier.bind() and verifier.shutdown()
    return dict(config=configuration, claim=claim, ownerSha256=initial["ownerSha256"],
                blob=b64encode(protected).decode("ascii"))


class LiveFixture:
    def __init__(self):
        self.close_request = self.exit_proof = None
        self.vault_reads = 0


@contextmanager
def bind_fixture(data, observer, *, authority, script_sha256):
    live = LiveFixture()
    admitted, claim = data["admitted"], data["claim"]
    config = data["signer"]["config"]
    address = PIPE_PREFIX + uuid4().hex
    start = dict(admitted, action="START_ORIENTATION_PROBE", scriptSha256=script_sha256, argvSha256="b" * 64,
                 profileSlot=221, claimSha256=claim["claimSha256"])
    setup = dict(data, testStart=start, pipeAddress=address)
    setup.pop("signer")
    observer.stdin.write(wire(setup) + bytes([10]))
    observer.stdin.flush()
    external = read_reply(observer.stdout, 5)
    script_blob = b64decode(data["signer"]["blob"], validate=True)
    operator = json.loads(b64decode(config["trustRaw"], validate=True))["operator"]
    _, reality, _ = primitives()
    initial_token = reality()

    def read_blob():
        live.vault_reads += 1
        return script_blob

    def verify_token():
        assert reality() == initial_token

    with ExitStack() as stack:
        witness = observe_spawn(observer)
        stack.callback(witness.close)
        channel = stack.enter_context(ObserverChannel(address, observer=witness,
                                                      check=lambda: authority.read() == admitted))
        vault = bind_vault(scope=admitted, claim=claim, grant_sha256=data["signer"]["ownerSha256"],
            read_live=authority.read, request_observation=channel, observer_public=external["publicKey"],
            observer_sha256=external["sha256"], read_sealed=read_blob, blob_sha256=sha256(script_blob).hexdigest(),
            operator_public=operator, verify_token=verify_token)
        issuer_bridge = stack.enter_context(node(HERE / "ponte-sonda.cjs", "--issuer"))
        verifier_bridge = stack.enter_context(node(HERE / "ponte-sonda.cjs"))
        sources = dict(read_live=authority.read, read_prepared=lambda: start,
                       read_close=lambda: live.close_request, read_exit=lambda: live.exit_proof)
        issuer = ProbeAuthority(issuer_bridge, config, **sources, fetch_packet=None, vault=vault)
        verifier = ProbeAuthority(verifier_bridge, config, **sources, fetch_packet=issuer.issue)
        assert issuer.join(claim) and verifier.join(claim)
        permit = verifier.authorize_start(start)
        assert verifier.consume_start(permit, start)
        yield live, verifier
        assert issuer.shutdown() and verifier.shutdown()
