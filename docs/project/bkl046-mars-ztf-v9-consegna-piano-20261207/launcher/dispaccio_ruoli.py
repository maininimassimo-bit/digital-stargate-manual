"""Transfer the exact admitted context to separately identified local roles."""
from contextlib import ExitStack,contextmanager
import ctypes as ct
from ctypes import wintypes as w
from hashlib import sha256
import os
from pathlib import Path
import re
from time import monotonic

from conferma import PIPE_PREFIX,peer_pid,require,wire
from fonte_r4 import ProcessWitness,ReadAuthority,identity
from ingresso_padre import KEYS,local_facts
from pipe_firmatario import decoded,scoped_listener,server_pid,verified_scope
from pipe_locale import LocalPipe

SCHEMA="BKL046_ZTF_R4_ROLE_DISPATCH_V1"
ROLES={"observer","signer"}
NONCE=re.compile(r"[a-f0-9]{32}")
PIN=re.compile(r"[a-f0-9]{64}")
CLOCK=re.compile(r"[1-9][0-9]{0,19}")


def snapshot(process):
    return dict(pid=process.pid,creation=str(process.creation),session=process.session)


def local_identity():
    facts=local_facts()
    return dict(facts,creation=str(facts["creation"]))


def _received_identity(value):
    require(type(value) is dict and set(value)=={"pid","creation","session"} and
            isinstance(value["creation"],str) and CLOCK.fullmatch(value["creation"]),
            "ZTF_ROLE_PROCESS_IDENTITY")
    return ProcessWitness(value["pid"],int(value["creation"]),value["session"])


def endpoint_for(role,nonce, controller):
    require(role in ROLES and isinstance(nonce,str) and NONCE.fullmatch(nonce),
            "ZTF_ROLE_DISPATCH_CONFIG")
    seed=wire(dict(schema=SCHEMA,role=role,nonce=nonce,controller=snapshot(controller)))
    return PIPE_PREFIX+sha256(seed).hexdigest()[:32]


def _role_session(role,recipient,admitted):
    expected=0 if role=="signer" else admitted["session"]
    require(recipient["session"]==expected and recipient["pid"]!=admitted["originalParentPid"],
            "ZTF_ROLE_DISPATCH_SESSION")


def _payload(role,nonce,recipient,controller,context,authority):
    scope=verified_scope(authority.read())
    _role_session(role,snapshot(recipient),scope)
    require(scope==context["admission"] and controller.pid==context["callerPid"]==os.getpid() and
        snapshot(controller)==local_identity() and authority.original.pid==scope["originalParentPid"] and
        authority.original.session==scope["session"],"ZTF_ROLE_DISPATCH_SOURCE")
    pin=sha256(wire(context)).hexdigest()
    return wire(dict(schema=SCHEMA,role=role,nonce=nonce,recipient=snapshot(recipient),
        controller=snapshot(controller),original=snapshot(authority.original),context=context,contextSha256=pin))


def dispatch_role(*,role,nonce,controller,recipient,context,authority,controller_sid,recipient_sid,ready,seconds):
    """Use a first-instance pipe and deliver once to the process retained by dispatch."""
    require(0<seconds<=30,"ZTF_ROLE_DISPATCH_DEADLINE")
    controller.check()
    recipient.check()
    endpoint=endpoint_for(role,nonce,controller)
    raw=_payload(role,nonce,recipient,controller,context,authority)
    deadline=monotonic()+seconds

    with scoped_listener(endpoint,service_sid=controller_sid,client_sid=recipient_sid) as pipe:
        def before_connect():
            controller.check()
            recipient.check()
            require(authority.read()==context["admission"],"ZTF_ROLE_DISPATCH_ADMISSION")
        def verify():
            before_connect()
            require(peer_pid(pipe)==recipient.pid,"ZTF_ROLE_DISPATCH_PEER")

        pipe.begin_accept()
        ready()
        pipe.accept_until(deadline,before_connect)
        verify()
        pipe.send_bytes(raw)
        ack=pipe.read_until(deadline,verify)
        require(ack==wire(dict(schema=SCHEMA,role=role,received=sha256(raw).hexdigest())),
                "ZTF_ROLE_DISPATCH_ACK")
    return sha256(raw).hexdigest()


def bind_role_dispatch(*,controller,controller_sid,signer,observer,signer_sid,observer_sid,
                       nonce,ready_signer,ready_observer,await_plan,seconds):
    """Keep distinct role handles and require both receipts before the parent is released."""
    require(0<seconds<=30 and signer.pid!=observer.pid and signer.session==0 and observer.session>0 and
            all(callable(callback) for callback in (ready_signer,ready_observer,await_plan)),"ZTF_ROLE_DISPATCH_CONFIG")
    used=False

    def send(authority,context):
        nonlocal used
        require(not used,"ZTF_ROLE_DISPATCH_REPLAY")
        used=True
        deadline=monotonic()+seconds
        scope=authority.read()
        require(scope==context["admission"] and observer.session==scope["session"] and
                scope["originalParentPid"] not in {controller.pid,signer.pid,observer.pid},
                "ZTF_ROLE_DISPATCH_ADMISSION")
        dispatch_role(role="signer",nonce=nonce,controller=controller,recipient=signer,context=context,
            authority=authority,controller_sid=controller_sid,recipient_sid=signer_sid,ready=ready_signer,
            seconds=deadline-monotonic())
        require(await_plan(signer,authority,context,deadline) is True and authority.read()==scope,
                "ZTF_ROLE_DISPATCH_PLAN")
        dispatch_role(role="observer",nonce=nonce,controller=controller,recipient=observer,context=context,
            authority=authority,controller_sid=controller_sid,recipient_sid=observer_sid,ready=ready_observer,
            seconds=deadline-monotonic())
        signer.check()
        observer.check()
        return authority.read()==scope
    return send

@contextmanager
def receive_role(*,role,nonce,controller,state,work_base,seconds):
    """Reopen all three installed R4 records before acknowledging receipt."""
    require(0<seconds<=30,"ZTF_ROLE_DISPATCH_DEADLINE")
    endpoint=endpoint_for(role,nonce,controller)
    if role=="signer":
        from vault_dpapi import primitives,service_token

        _,reality,_=primitives()
        service_token("DSGMarsV13Operator",reality)
    deadline=monotonic()+seconds

    with LocalPipe(endpoint,client=True) as pipe, ExitStack() as stack:
        def verify():
            controller.check()
            actual=w.ULONG()
            require(server_pid(pipe.fileno(),ct.byref(actual)) and actual.value==controller.pid,
                    "ZTF_ROLE_DISPATCH_PEER")

        raw=pipe.read_until(deadline,verify)
        row=decoded(raw)
        require(set(row)=={"schema","role","nonce","recipient","controller","original","context","contextSha256"} and
                row["schema"]==SCHEMA and row["role"]==role and row["nonce"]==nonce and
                row["recipient"]==local_identity() and row["controller"]==snapshot(controller),
                "ZTF_ROLE_DISPATCH_PACKET")
        context=row["context"]
        require(type(context) is dict and set(context)==KEYS and context["schema"]=="ZTF_R4_PARENT_HANDOFF_V1" and
            sha256(wire(context)).hexdigest()==row["contextSha256"] and context["callerPid"]==controller.pid and
            NONCE.fullmatch(context["sessionNonce"]) and PIN.fullmatch(context["claimSha256"]) and
            CLOCK.fullmatch(context["guardianCreationFiletime"]),"ZTF_ROLE_DISPATCH_CONTEXT")
        admitted=verified_scope(context["admission"])
        _role_session(role,local_identity(),admitted)
        original=_received_identity(row["original"])
        stack.callback(original.close)
        require(original.pid==admitted["originalParentPid"] and original.session==admitted["session"],
                "ZTF_ROLE_DISPATCH_ORIGINAL")
        state,work_base=Path(state),Path(work_base)
        work=Path(context["workRoot"])
        require(work==work_base/admitted["reservation"] and work.as_posix()==context["workRoot"] and
                work.resolve(strict=True)==work,"ZTF_ROLE_DISPATCH_WORK")
        identity(work,directory=True)
        guard=ProcessWitness(context["guardianPid"],int(context["guardianCreationFiletime"]),context["guardianSession"])
        stack.callback(guard.close)
        authority=ReadAuthority(state,directory_id=tuple(context["registryDirectoryIdentity"]),reservation=admitted["reservation"],
            original=original,guardian=guard,caller_pid=context["callerPid"],record_pins=context["recordPins"])
        require(authority.read()==admitted,"ZTF_ROLE_DISPATCH_RECORDS")
        verify()
        pipe.send_bytes(wire(dict(schema=SCHEMA,role=role,received=sha256(raw).hexdigest())))
        claim=dict(action="ACQUIRE",sessionNonce=context["sessionNonce"],claimSha256=context["claimSha256"])
        yield authority,admitted,work,claim
