"""Composition root for one signed interactive orientation attempt."""
from base64 import b64decode
from contextlib import contextmanager, ExitStack
from hashlib import file_digest,sha1,sha256
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

from applicazione import observe_spawn
from avvia_sonda import EXECUTABLE
from capacita_interattiva import require_capacity
from conferma import PIN, require, wire
from controller_dispatch import R4, STATE, installation
from fonte_r4 import from_pairs, identity, open_record
from dispatcher_sonda import parse_service_plan
from handoff_osservatore import ObserverControl, serve_observer_process
from identita_emittente import SERVICE, _configuration, _opened, _status
from ingresso_padre import local_facts
from launcher_orientamento import launch_orientation
from padre_operativo import run_parent
from preflight_autorita import PACKETS, verify_signed_configuration
from profilo_nativo import slot_leaves
from vault_dpapi import NODE, NODE_PIN
from verifica import OPERATION

ROLE_KEYS={"schema","profileDirectory","profileSlot","title","windowClass","maxArcsec","seconds",
           "observerBlob","observerBlobSha256","r4Proposal","r4ProposalSha256"}


def parse_plan(raw, pin, schema, keys=None):
    require(type(raw) is bytes and 0<len(raw)<=65536 and PIN.fullmatch(pin) and
            sha256(raw).hexdigest()==pin, "ZTF_INTERACTIVE_PLAN_PIN")
    body=json.loads(raw,object_pairs_hook=from_pairs)
    require(type(body) is dict and wire(body)==raw and body.get("schema")==schema and
            (keys is None or set(body)==keys), "ZTF_INTERACTIVE_PLAN_FORMAT")
    return body


def _service_sid(name):
    parts=struct.unpack("<5I",sha1(name.upper().encode("utf-16le")).digest())
    return "S-1-5-80-"+"-".join(map(str,parts))


def _ordinary_logon():
    whoami=Path(os.environ["SystemRoot"])/"System32/whoami.exe"
    value=subprocess.run([str(whoami),"/logonid"],capture_output=True,check=True,timeout=4)
    sid=value.stdout.decode("ascii").strip()
    require(not value.stderr and re.fullmatch(r"S-1-5-5-[0-9]+-[0-9]+",sid), "ZTF_INTERACTIVE_LOGON")
    return sid


@contextmanager
def worker(args, *, env=None):
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          env=env, creationflags=subprocess.CREATE_NO_WINDOW) as child:
        try:
            yield child
        finally:
            child.stdin.close()
            try:
                child.wait(timeout=8)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)


def verify_service_can_start(image_pin):
    """Ask SCM for the exact start right before the signed claim is consumed."""
    with _opened(SERVICE,access=0x15) as handle:
        _configuration(handle,SERVICE,image_pin)
        require(_status(handle).state==1,"ZTF_INTERACTIVE_ISSUER_RUNNING")
    return True


@contextmanager
def worker_node(bridge):
    env={name:os.environ[name] for name in ("SystemRoot","WINDIR") if name in os.environ}
    with worker([str(NODE),str(bridge)],env=env) as process:
        yield process

def run_role(role, *, package, manifest_pin, launcher_pin, service_plan, service_plan_pin,
             interactive_plan, trust_pin, image_pin, self_command, verify_custody):
    require(role in ("verify","controller","parent","observer") and
            os.environ.get("COMPUTERNAME","").upper()=="DSG-SHARED" and local_facts()["session"]>0,
            "ZTF_INTERACTIVE_HOST")
    require(verify_custody() is True,"ZTF_INTERACTIVE_CUSTODY")
    require(PIN.fullmatch(service_plan_pin) and sha256(service_plan).hexdigest()==service_plan_pin,
            "ZTF_INTERACTIVE_PLAN_PIN")
    service=parse_service_plan(service_plan)
    plan=parse_plan(interactive_plan,service["interactivePlanSha256"],"ZTF_ORIENTATION_INTERACTIVE_PLAN_V2",ROLE_KEYS)
    require(type(plan["r4Proposal"]) is str and PIN.fullmatch(plan["r4ProposalSha256"]),
            "ZTF_INTERACTIVE_R4_PROPOSAL")
    r4_proposal=b64decode(plan["r4Proposal"],validate=True)
    require(0<len(r4_proposal)<=16384 and sha256(r4_proposal).hexdigest()==plan["r4ProposalSha256"],
            "ZTF_INTERACTIVE_R4_PROPOSAL")
    config=service["configuration"]
    require(config["trustSha256"]==trust_pin and config["installed"]["launcherSha256"]==manifest_pin and
            PIN.fullmatch(launcher_pin) and service["interactiveLauncherSha256"]==launcher_pin and PIN.fullmatch(image_pin)
            and PIN.fullmatch(plan["observerBlobSha256"]), "ZTF_INTERACTIVE_BINDING")
    logon=_ordinary_logon()
    work, profile=Path(service["workBase"]),Path(plan["profileDirectory"])
    require(logon==service["logonSid"] and work.drive=="O:" and work.resolve(strict=True)==work and
            profile.is_absolute() and profile.resolve(strict=True)==profile and
            type(plan["seconds"]) is int and 0<plan["seconds"]<=30,
            "ZTF_INTERACTIVE_SCOPE")
    slot_leaves(plan["profileSlot"])
    require(type(plan["maxArcsec"]) in (int,float) and 0<plan["maxArcsec"]<=0.05 and
            isinstance(plan["title"],str) and bool(plan["title"]) and
            (plan["windowClass"] is None or isinstance(plan["windowClass"],str)),
            "ZTF_INTERACTIVE_PARAMETERS")
    parameters=dict(profile_slot=plan["profileSlot"],title=plan["title"],window_class=plan["windowClass"],
                    max_arcsec=plan["maxArcsec"],seconds=plan["seconds"])
    observer_public=b64decode(service["observerPublic"],validate=True)
    require(sha256(observer_public).hexdigest()==service["observerSha256"] and
            observer_public!=b64decode(json.loads(b64decode(config["trustRaw"],validate=True))["operator"],validate=True),
            "ZTF_INTERACTIVE_OBSERVER_KEY")
    bridge=package/"probe/ponte-sonda.cjs"
    require(sha256(bridge.read_bytes()).hexdigest()==service["bridgeSha256"],"ZTF_INTERACTIVE_BRIDGE")
    state=STATE
    def capacity():
        require(verify_custody() is True,"ZTF_INTERACTIVE_CUSTODY")
        return require_capacity(work,R4)
    def verify_host():
        installation(sys.executable,r4_proposal,plan["r4ProposalSha256"])
        capacity()
        return verify_service_can_start(image_pin)
    with ExitStack() as stack:
        node=stack.enter_context(open_record(NODE))
        require(file_digest(node,"sha256").hexdigest()==NODE_PIN, "ZTF_INTERACTIVE_NODE")
        require(verify_signed_configuration(NODE,bridge,config), "ZTF_INTERACTIVE_AUTHORITY")
        if role=="verify":
            installation(sys.executable,r4_proposal,plan["r4ProposalSha256"])
            capacity()
            return dict(authorityVerified=True,capacityVerified=True,admissionRequested=False)
        if role=="parent":
            verifier=stack.enter_context(worker_node(bridge))
            return run_parent(sys.stdin.buffer,sys.stdout.buffer,state=state,work_base=work,configuration=config,
                             parameters=parameters,profile_directory=profile,bridge=verifier,image_sha256=image_pin,
                             verify_custody=verify_custody,verify_capacity=capacity)
        if role=="observer":
            return serve_observer_process(sys.stdin.buffer,sys.stdout.buffer,state=state,work_base=work,
                configuration=config,verify_configuration=lambda current:verify_signed_configuration(NODE,bridge,current),
                verify_custody=verify_custody,profile_directory=profile,parameters=parameters,
                observer_public=observer_public,observer_sha256=service["observerSha256"],blob=plan["observerBlob"],
                blob_sha256=plan["observerBlobSha256"],image_sha256=image_pin,logon_sid=logon,
                service_sid=_service_sid(SERVICE))

        verify_host()
        pending=package/"pending"
        assets=dict(launcherSha256=package/"manifest-scm.json",pixInsightSha256=EXECUTABLE,
                    r4ManifestSha256=R4/"MANIFEST-R4.json",frozenInputsSha256=package/"probe/piano-statico.json")
        controller_args=dict(package_root=package,manifest_name="manifest-scm.json",manifest_sha256=manifest_pin,
            schema="ZTF_ORIENTATION_SCM_PACKAGE_V1",required_members=("probe/ingresso_interattivo.py",),
            node=NODE,node_sha256=NODE_PIN,assets=assets,packets={name:b64decode(config[name],validate=True) for name in PACKETS},
            trust_sha256=trust_pin,claim_directory=config["claimDirectory"],claim_identity=config["claimIdentity"])
        observer=stack.enter_context(worker(self_command("observer")))
        witness=observe_spawn(observer)
        stack.callback(witness.close)
        control=ObserverControl(observer,witness,config,logon,service["observerSha256"])
        result=launch_orientation(controller_args=controller_args,parent_argv=self_command("parent"),python=sys.executable,
            work_base=work,r4_proposal=r4_proposal,r4_proposal_sha256=plan["r4ProposalSha256"],
            observer=observer,observer_witness=witness,configure_observer=control.configure,
            pending=pending,pending_identity=identity(pending,directory=True),logon_sid=logon,service_sid=_service_sid(SERVICE),
            image_sha256=image_pin,verify_host=verify_host,seconds=service["seconds"])
        require(observer.wait(timeout=5)==0 and not observer.stderr.read(),"ZTF_INTERACTIVE_OBSERVER_EXIT")
        return result


