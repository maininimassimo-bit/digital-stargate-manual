"""Bind the interactive replica parent to the one already journaled SCM issuer."""
from base64 import b64decode
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
import os
from time import monotonic, sleep

from canale_firmatario_sonda import IssuerChannel
from conferma import require, wire
from consegna_fixture import NONCE, PIN, load_held, publish, replica_root
from emittente_fixture_scm import endpoint, scope, service_sid
from fonte_r4 import from_pairs, identity, kernel
from identita_emittente import _configuration, _opened, _process, _status
from permessi_processo_sonda import permit_process_observation
from verifica import OPERATION


def witness_fields(witness):
    return dict(pid=witness.pid, creation=witness.creation, session=witness.session)


def assemble_request(nonce, *, authority, guardian, observer, admitted, claim, configuration,
                     record_pins, directory_id, controller_pid, public, blob_pin, logon_sid):
    service = "DSGZtfR3Op" + nonce
    for witness in (authority.original, guardian, observer):
        witness.check()
    original_pid = authority.original.pid
    require(authority.read() == admitted and admitted["operation"] == OPERATION and
            original_pid == admitted["originalParentPid"] == os.getpid() and
            original_pid != controller_pid and len({original_pid, guardian.pid, observer.pid, controller_pid}) == 4 and
            authority.original.session == observer.session == admitted["session"] > 0,
            "ZTF_QT_CONTROLLER_PROCESS_SCOPE")
    state = replica_root(nonce) / "state"
    require(identity(state, directory=True) == tuple(directory_id), "ZTF_QT_CONTROLLER_STATE_IDENTITY")
    grant = b64decode(configuration["ownerRaw"], validate=True)
    public_key = b64decode(public["publicKey"], validate=True)
    require(sha256(public_key).hexdigest() == public["sha256"], "ZTF_QT_CONTROLLER_OBSERVER_KEY")
    request = dict(
        admitted=admitted, claim=claim, configuration=configuration, state=str(state),
        directoryId=list(directory_id), original=witness_fields(authority.original), guardian=witness_fields(guardian),
        observer=witness_fields(observer), observerPublic=public, caller=controller_pid, pins=record_pins,
        ownerSha256=sha256(grant).hexdigest(), blobSha256=blob_pin, logonSid=logon_sid,
        observerAddress=endpoint(nonce, "observer"), issuerAddress=endpoint(nonce, "issuer"),
        issuerSid=service_sid(service))
    scope(nonce, service, request)
    return request


@contextmanager
def observe_issuer(nonce, image_pin, live, seconds=15):
    """Use SCM's retained process handle before trusting any named-pipe endpoint."""
    require(NONCE.fullmatch(nonce) and PIN.fullmatch(image_pin) and 0 < seconds <= 15, "ZTF_QT_CONTROLLER_SCM_SCOPE")
    name = "DSGZtfR3Op" + nonce
    deadline = monotonic() + seconds
    with _opened(name) as handle, ExitStack() as stack:
        _configuration(handle, name, image_pin)
        while True:
            require(live() is True and monotonic() < deadline, "ZTF_QT_CONTROLLER_SCM_WAIT")
            status = _status(handle)
            require(status.state in (1, 2, 4), "ZTF_QT_CONTROLLER_SCM_STATE")
            if status.state == 4:
                require(status.pid > 0, "ZTF_QT_CONTROLLER_SCM_PID")
                try:
                    issuer = stack.enter_context(_process(status.pid))
                    break
                except OSError as error:
                    if error.winerror != 5:
                        raise
            sleep(.05)

        def check():
            _configuration(handle, name, image_pin)
            status = _status(handle)
            issuer.check()
            require(status.state == 4 and status.pid == issuer.pid and live() is True,
                    "ZTF_QT_CONTROLLER_SCM_DRIFT")
            return True

        check()
        yield issuer, check


def wait_ready(nonce, output_identity, expected, check, seconds=15):
    target = replica_root(nonce) / "service-out" / "ready.json"
    deadline = monotonic() + seconds
    while True:
        require(check() is True and monotonic() < deadline, "ZTF_QT_CONTROLLER_READY_WAIT")
        try:
            raw = load_held(target, output_identity)
        except FileNotFoundError:
            sleep(.05)
            continue
        row = json.loads(raw, object_pairs_hook=from_pairs)
        require(row == expected and wire(row) == raw, "ZTF_QT_CONTROLLER_READY_BINDING")
        return


@contextmanager
def connect_fixture(nonce, mode, *, request, authority, admitted, pending_identity, output_identity,
                    guardian_handle, observer_handle, dispatch, bind_observer_peer):
    """The observer listens before START and accepts requests only after peer binding."""
    root, _, _ = scope(nonce, "DSGZtfR3Op" + nonce, request)
    require(root.resolve(strict=True) == root and request["admitted"] == admitted and
            authority.original.pid == request["original"]["pid"] == os.getpid(),
            "ZTF_QT_CONTROLLER_BOUND_CALLER")

    def live():
        return authority.read() == admitted

    sid = request["issuerSid"]
    with ExitStack() as stack:
        for handle in (kernel.GetCurrentProcess(), guardian_handle, observer_handle):
            stack.enter_context(permit_process_observation(handle, sid))
        require(live(), "ZTF_QT_CONTROLLER_LIVE")
        request_pin = publish(nonce, mode, request, pending_identity)
        image_pin = dispatch(nonce, request_pin)
        issuer, check = stack.enter_context(observe_issuer(nonce, image_pin, live))
        require(bind_observer_peer(dict(nonce=nonce, imageSha256=image_pin, issuer=witness_fields(issuer))) is True,
                "ZTF_QT_CONTROLLER_OBSERVER_BOUND")
        wait_ready(nonce, output_identity, dict(nonce=nonce, service="DSGZtfR3Op" + nonce,
                   issuerPid=issuer.pid, requestSha256=request_pin, mode=mode), check)
        channel = IssuerChannel(request["issuerAddress"], issuer=issuer, check=check)
        stack.callback(channel.close)
        yield channel, dict(issuer=witness_fields(issuer), requestSha256=request_pin)
