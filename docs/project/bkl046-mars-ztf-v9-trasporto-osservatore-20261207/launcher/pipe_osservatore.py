"""Exchange exactly two observation requests with an identified local process."""
from base64 import b64decode,b64encode
from contextlib import contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import re
from time import monotonic

from conferma import PIPE_PREFIX,peer_pid,require,wire
from ingresso_padre import local_facts
from pipe_firmatario import ACTIONS,decoded,permit_endpoint,scoped_listener,server_pid,verified_scope
from pipe_locale import FRAME_LIMIT,LocalPipe
from vault_dpapi import validate_body

SCHEMA="BKL046_ZTF_OBSERVER_PIPE_V1"
REFUSAL=re.compile(r"ZTF_OBSERVER_ISSUE_[A-Z_]{1,48}")


def endpoint_for(scope,claim,observer):
    require(observer.session==scope["session"] and observer.pid!=scope["originalParentPid"],
            "ZTF_OBSERVER_PIPE_PROCESS")
    seed=wire(dict(schema=SCHEMA,permitEndpoint=permit_endpoint(scope,claim),observerPid=observer.pid,
                   observerCreation=str(observer.creation)))
    return PIPE_PREFIX+sha256(seed).hexdigest()[:32]


def _verify_pid(witness):
    facts=local_facts()
    require(facts==dict(pid=witness.pid,session=witness.session,creation=witness.creation),
            "ZTF_OBSERVER_PIPE_SELF")
    witness.check()


def _bytes(value):
    require(isinstance(value,str) and 0<len(value)<=FRAME_LIMIT,"ZTF_OBSERVER_PIPE_BYTES")
    raw=b64decode(value,validate=True)
    require(b64encode(raw).decode("ascii")==value,"ZTF_OBSERVER_PIPE_BYTES")
    return raw


def _validate(raw,scope,claim,action):
    row=validate_body(raw)
    require(row["action"]==action and row["sessionNonce"]==claim["sessionNonce"] and
            all(row[key]==scope[key] for key in ("operation","session","reservation")),
            "ZTF_OBSERVER_PIPE_PERMIT")


class ObserverChannel:
    """The signer owns the listening handle. Peers must match their retained process handles."""
    def __init__(self,pipe,*,observer,scope,claim,read_live,run_seconds):
        self._pipe=pipe
        self._observer=observer
        self._scope=verified_scope(scope)
        self._claim=dict(claim)
        endpoint_for(self._scope,self._claim,observer)
        self._read_live=read_live
        require(0<run_seconds<=3600,"ZTF_OBSERVER_PIPE_DEADLINE")
        self._deadline=monotonic()+run_seconds
        self._sequence=0
        self._failed=False

    def _verify(self):
        self._observer.check()
        require(peer_pid(self._pipe)==self._observer.pid and self._read_live()==self._scope,
                "ZTF_OBSERVER_PIPE_PEER")

    def request(self,raw):
        require(not self._failed and self._sequence<len(ACTIONS),"ZTF_OBSERVER_PIPE_ORDER")
        try:
            self._verify()
            _validate(raw,self._scope,self._claim,ACTIONS[self._sequence])
            seq=self._sequence+1
            pin=sha256(raw).hexdigest()
            self._pipe.send_bytes(wire(dict(schema=SCHEMA,seq=seq,pending=b64encode(raw).decode("ascii"))))
            reply=decoded(self._pipe.read_until(min(self._deadline,monotonic()+4),self._verify))
            require(type(reply.get("seq")) is int and reply["seq"]==seq and reply.get("schema")==SCHEMA and
                    reply.get("permitSha256")==pin,
                    "ZTF_OBSERVER_PIPE_REPLY")
            if set(reply)=={"schema","seq","permitSha256","reason"} and isinstance(reply["reason"],str):
                require(REFUSAL.fullmatch(reply["reason"]),"ZTF_OBSERVER_PIPE_REPLY")
                raise ValueError(reply["reason"])
            require(set(reply)=={"schema","seq","permitSha256","observation"},"ZTF_OBSERVER_PIPE_REPLY")
            packet=_bytes(reply["observation"])
            self._pipe.send_bytes(wire(dict(schema=SCHEMA,seq=seq,received=sha256(packet).hexdigest())))
            self._sequence=seq
            return packet
        except BaseException:
            self._failed=True
            raise


@contextmanager
def open_production_observation_channel(*,authority,claim,observer,service_sid,observer_sid,ready,run_seconds):
    """The protected signer accepts only the observer retained by the dispatch."""
    from vault_dpapi import primitives,service_token

    _,reality,_=primitives()
    service_token("DSGMarsV13Operator",reality)
    require(0<run_seconds<=3600,"ZTF_OBSERVER_PIPE_DEADLINE")
    deadline=monotonic()+run_seconds
    scope=verified_scope(authority.read())

    def verify():
        observer.check()
        require(authority.read()==scope,"ZTF_OBSERVER_PIPE_ADMISSION")

    with scoped_listener(endpoint_for(scope,claim,observer),service_sid=service_sid,client_sid=observer_sid) as pipe:
        pipe.begin_accept()
        verify()
        ready()
        pipe.accept_until(min(deadline,monotonic()+10),verify)
        require(peer_pid(pipe)==observer.pid,"ZTF_OBSERVER_PIPE_PEER")
        yield ObserverChannel(pipe,observer=observer,scope=scope,claim=claim,
            read_live=authority.read,run_seconds=deadline-monotonic())


def run_observer(*,scope,claim,own,signer,observe,read_live,run_seconds):
    admission=verified_scope(scope)
    _verify_pid(own)
    require(signer.pid not in {own.pid,admission["originalParentPid"]} and
            0<run_seconds<=3600,"ZTF_OBSERVER_PIPE_SIGNER")
    endpoint=endpoint_for(admission,claim,own)
    deadline=monotonic()+run_seconds
    with LocalPipe(endpoint,client=True) as pipe:
        def verify():
            own.check()
            signer.check()
            pid=w.ULONG()
            require(server_pid(pipe.fileno(),ct.byref(pid)) and pid.value==signer.pid and read_live()==admission,
                    "ZTF_OBSERVER_PIPE_PEER")

        for seq,action in enumerate(ACTIONS,1):
            row=decoded(pipe.read_until(deadline,verify))
            require(set(row)=={"schema","seq","pending"} and row["schema"]==SCHEMA and
                    type(row["seq"]) is int and row["seq"]==seq,
                    "ZTF_OBSERVER_PIPE_REQUEST")
            pending=_bytes(row["pending"])
            _validate(pending,admission,claim,action)
            response=dict(schema=SCHEMA,seq=seq,permitSha256=sha256(pending).hexdigest())
            try:
                packet=observe(pending)
            except ValueError as exc:
                reason=str(exc)
                if REFUSAL.fullmatch(reason):
                    verify()
                    pipe.send_bytes(wire(dict(response,reason=reason)))
                    return seq-1
                raise
            verify()
            require(type(packet) is bytes and packet,"ZTF_OBSERVER_PIPE_PACKET")
            pipe.send_bytes(wire(dict(response,observation=b64encode(packet).decode("ascii"))))
            ack=pipe.read_until(min(deadline,monotonic()+4),verify)
            require(ack==wire(dict(schema=SCHEMA,seq=seq,received=sha256(packet).hexdigest())),
                    "ZTF_OBSERVER_PIPE_ACK")
    return len(ACTIONS)


def run_production_observer(*,scope,claim,own,signer,observe,read_live,run_seconds):
    require(signer.session==0,"ZTF_OBSERVER_PIPE_SERVICE_SESSION")
    return run_observer(scope=scope,claim=claim,own=own,signer=signer,observe=observe,
        read_live=read_live,run_seconds=run_seconds)
