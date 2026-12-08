"""Bind the live orientation observer process before publishing to SCM."""
from base64 import b64decode, b64encode
from hashlib import sha256
import os

from conferma import PIN, require, wire
from consegna_scm import assemble_request, service_endpoints
from ingresso_padre import local_facts
from ingresso_servizio import NONCE, bind_request
from rilascio import read_reply

SCHEMA = "ZTF_ORIENTATION_OBSERVER_HANDOFF_V1"
READY = "ZTF_ORIENTATION_OBSERVER_READY_V1"
CAP = 16384


def _send(stream, value):
    raw = wire(value) + b"\n"
    require(0 < len(raw) <= CAP and stream.write(raw) == len(raw), "ZTF_OBSERVER_HANDOFF_FRAME")
    stream.flush()


class ObserverControl:
    def __init__(self, process, witness, configuration, logon_sid, observer_sha256):
        require(process.pid == witness.pid and PIN.fullmatch(observer_sha256),
                "ZTF_OBSERVER_HANDOFF_CONTROL")
        self._process = process
        self._witness = witness
        self._configuration = configuration
        self._logon_sid = logon_sid
        self._observer_sha256 = observer_sha256
        self._submitted = False

    def configure(self, authority, handoff, launch_nonce, token, expected_endpoint):
        require(not self._submitted and PIN.fullmatch(token) and
                service_endpoints(launch_nonce)[1] == expected_endpoint, "ZTF_OBSERVER_HANDOFF_REPLAY")
        self._submitted = True
        self._witness.check()
        raw = assemble_request(authority,handoff,self._configuration,self._witness,
                               launch_nonce,self._logon_sid)
        envelope = dict(schema=SCHEMA, request=b64encode(raw).decode("ascii"),
                        launchNonce=launch_nonce, liveToken=token)
        _send(self._process.stdin,envelope)
        answer = read_reply(self._process.stdout,8,maximum=2048)
        self._witness.check()
        require(answer == dict(schema=READY, pid=self._witness.pid,
                               serviceRequestSha256=sha256(raw).hexdigest(),
                               publicSha256=self._observer_sha256, address=expected_endpoint)
                and authority.read() == handoff["admission"], "ZTF_OBSERVER_HANDOFF_READY")
        return True


def _receive(stream, reply, *, state, work_base, configuration, verify_configuration,
             expected_logon_sid, observer_sha256, observe):
    require(verify_configuration(configuration) is True and PIN.fullmatch(observer_sha256),
            "ZTF_OBSERVER_HANDOFF_CONFIGURATION")
    envelope = read_reply(stream,15,maximum=CAP)
    require(type(envelope) is dict and set(envelope) == {"schema","request","launchNonce","liveToken"} and
            envelope["schema"] == SCHEMA and NONCE.fullmatch(envelope["launchNonce"]) and
            PIN.fullmatch(envelope["liveToken"]), "ZTF_OBSERVER_HANDOFF_SCOPE")
    raw = b64decode(envelope["request"],validate=True)
    grant = sha256(b64decode(configuration["ownerRaw"],validate=True)).hexdigest()
    with bind_request(raw,state=state,work_base=work_base,
                      subject_sha256=configuration["subjectSha256"],grant_sha256=grant) as facts:
        authority, admitted, claim, observer, request = facts
        current = local_facts()
        require((observer.pid,observer.creation,observer.session) ==
                (current["pid"],current["creation"],current["session"]) and
                request["handoff"]["callerPid"] == os.getppid() and request["logonSid"] == expected_logon_sid and
                (request["issuerAddress"], request["observerAddress"]) == service_endpoints(envelope["launchNonce"]),
                "ZTF_OBSERVER_HANDOFF_PROCESS")
        acknowledged = False

        def ready(address, _public, pin):
            nonlocal acknowledged
            require(not acknowledged and pin == observer_sha256 and address == request["observerAddress"] and
                    authority.read() == admitted, "ZTF_OBSERVER_HANDOFF_ACK")
            acknowledged = True
            _send(reply,dict(schema=READY,pid=current["pid"],serviceRequestSha256=sha256(raw).hexdigest(),
                             publicSha256=pin,address=address))
            return True

        observe(authority=authority,admitted=admitted,claim=claim,work=request["handoff"]["workRoot"],
                nonce=envelope["launchNonce"],live_token=envelope["liveToken"],ready=ready)
        require(acknowledged, "ZTF_OBSERVER_HANDOFF_UNACKNOWLEDGED")


def serve_observer_process(stream, reply, *, state, work_base, configuration, verify_configuration,
                           verify_custody, profile_directory, parameters, observer_public, observer_sha256,
                           blob, blob_sha256, image_sha256, logon_sid, service_sid):
    from osservatore_con_vault import observe_with_vault

    def serve(**attempt):
        observe_with_vault(**attempt,configuration=configuration,verify_custody=verify_custody,
                           profile_directory=profile_directory,parameters=parameters,
                           observer_public=observer_public,observer_sha256=observer_sha256,
                           blob=blob,blob_sha256=blob_sha256,image_sha256=image_sha256,
                           logon_sid=logon_sid,service_sid=service_sid)

    return _receive(stream,reply,state=state,work_base=work_base,configuration=configuration,
                    verify_configuration=verify_configuration,expected_logon_sid=logon_sid,
                    observer_sha256=observer_sha256,observe=serve)
