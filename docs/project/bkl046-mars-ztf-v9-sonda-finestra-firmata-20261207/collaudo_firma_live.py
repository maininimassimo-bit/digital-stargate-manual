"""Exercise the actual orientation authority with a fixture trust and independent observer."""
from base64 import b64decode, b64encode
from contextlib import contextmanager, ExitStack
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).parent))

from applicazione import observe_spawn
from canale_firmatario_sonda import IssuerChannel,serve_issuer
from fonte_r4 import ProcessWitness,ReadAuthority
from pipe_locale import LocalPipe
from verifica import OPERATION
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
    issuer_address=PIPE_PREFIX+uuid4().hex
    with ExitStack() as stack:
        signer=stack.enter_context(spawn_issuer())
        signer_witness=observe_spawn(signer)
        stack.callback(signer_witness.close)
        issuer_identity=dict(pid=signer_witness.pid,creation=signer_witness.creation,session=signer_witness.session)
        setup=dict(data,testStart=start,pipeAddress=address,observerExpectedIssuer=issuer_identity)
        setup.pop("signer")
        observer.stdin.write(wire(setup)+bytes([10]))
        observer.stdin.flush()
        external=read_reply(observer.stdout,5)
        witness=observe_spawn(observer)
        stack.callback(witness.close)
        observer_identity=dict(pid=witness.pid,creation=witness.creation,session=witness.session)
        signer.stdin.write(wire(dict(data,observerAddress=address,issuerAddress=issuer_address,
            observerIdentity=observer_identity,observerPublic=external))+bytes([10]))
        signer.stdin.flush()
        assert read_reply(signer.stdout,5)=={"ready":True}
        channel=IssuerChannel(issuer_address,issuer=signer_witness,check=lambda:authority.read()==admitted)
        stack.callback(channel.close)
        verifier_bridge=stack.enter_context(node(HERE/"ponte-sonda.cjs"))
        verifier=ProbeAuthority(verifier_bridge,config,read_live=authority.read,read_prepared=lambda:start,
            read_close=lambda:live.close_request,read_exit=lambda:live.exit_proof,fetch_packet=channel,
            fetch_release_packet=channel.release)
        assert verifier.join(claim)
        permit=verifier.authorize_start(start)
        assert verifier.consume_start(permit,start)
        try:
            yield live,verifier
            assert verifier.shutdown()
        finally:
            result=read_reply(signer.stdout,5)
            assert result["pid"]==signer_witness.pid
            live.vault_reads=result["vaultReads"]


@contextmanager
def spawn_issuer():
    p=subprocess.Popen([sys.executable,"-I","-S","-B",str(Path(__file__)), "issuer"],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        yield p
    finally:
        p.stdin.close()
        assert p.wait(timeout=10)==0,p.stderr.read().decode()


def issuer_process():
    data=json.loads(sys.stdin.buffer.readline())
    admission,claim=data["admitted"],data["claim"]
    config=data["signer"]["config"]
    protected=b64decode(data["signer"]["blob"],validate=True)
    public=json.loads(b64decode(config["trustRaw"],validate=True))["operator"]
    _,reality,_=primitives()
    token=reality()
    reads=0

    def read_blob():
        nonlocal reads
        reads+=1
        return protected

    def verify():
        assert reality()==token

    with ExitStack() as stack:
        parent=ProcessWitness(**data["original"])
        stack.callback(parent.close)
        guardian=ProcessWitness(**data["guardian"])
        stack.callback(guardian.close)
        observer=ProcessWitness(**data["observerIdentity"])
        stack.callback(observer.close)
        authority=ReadAuthority(Path(data["state"]),directory_id=tuple(data["directoryId"]),
            reservation=admission["reservation"],original=parent,guardian=guardian,
            caller_pid=data["controller"],record_pins=data["pins"],operation=OPERATION)
        channel=stack.enter_context(ObserverChannel(data["observerAddress"],observer=observer,
                                                   check=lambda:authority.read()==admission))
        vault=bind_vault(scope=admission,claim=claim,grant_sha256=data["signer"]["ownerSha256"],
            read_live=authority.read,request_observation=channel,observer_public=data["observerPublic"]["publicKey"],
            observer_sha256=data["observerPublic"]["sha256"],read_sealed=read_blob,
            blob_sha256=sha256(protected).hexdigest(),operator_public=public,verify_token=verify)
        bridge=stack.enter_context(node(HERE/"ponte-sonda.cjs","--issuer"))
        pipe=stack.enter_context(LocalPipe(data["issuerAddress"]))
        pipe.begin_accept()
        print('{"ready":true}',flush=True)
        try:
            serve_issuer(pipe,parent=parent,read_live=authority.read,admitted=admission,
                claim=claim,bridge=bridge,configuration=config,vault=vault,seconds=20)
        except (OSError,ValueError):
            if data["mode"] not in {"signedAltered","signedWindowAltered"}:
                raise
            pipe.close()
        from os import getpid
        print(json.dumps(dict(pid=getpid(),vaultReads=reads)),flush=True)


if __name__=="__main__":
    issuer_process()