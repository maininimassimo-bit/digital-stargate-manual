"""Stage the pinned, observation-only PixInsight launcher under its original R4 parent."""
from contextlib import ExitStack
import ctypes as ct
from ctypes import wintypes as wint
from hashlib import file_digest,sha256
import os
from pathlib import Path
import re
import subprocess
from uuid import uuid4

from ammissione import LiveAdmission
from applicazione import ApplicationSupervisor,validate_registered_parent
from assembla import assemble
from chiudi_sonda import close_orientation,durable
from conferma import require,wire
from custodia_profilo import ProfileCustody
from fonte_r4 import identity,kernel,open_record,record_identity
from permessi_sonda import ProbeAuthority
from profilo_nativo import build_argv
from ricevuta_orientamento import RESULT,endpoint_for,serve_orientation
from supervisori import Channel,SupervisorGroup
from verifica import FIELDS,OPERATION,frames

EXECUTABLE=Path("C:/Program Files/PixInsight/bin/PixInsight.exe")
EXECUTABLE_SHA256="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
EXECUTABLE_SIZE=82432472
SCRIPT_LEAF="orientamento-native.js"
NONCE=re.compile(r"[a-f0-9]{32}")
PIN=re.compile(r"[0-9a-f]{64}")


def verify_native_image(original):
    original.check()
    query=kernel.QueryFullProcessImageNameW
    query.argtypes=(wint.HANDLE,wint.DWORD,wint.LPWSTR,ct.POINTER(wint.DWORD))
    query.restype=wint.BOOL
    name=ct.create_unicode_buffer(32768)
    length=wint.DWORD(len(name))
    if not query(original.handle,0,name,ct.byref(length)):
        raise ct.WinError(ct.get_last_error())
    original.check()
    return Path(name.value)==EXECUTABLE


class ProbeFiles:
    """Hold only the staged script, installed executable, and exact FITS inputs."""
    def __init__(self,root,guard):
        self._root=root
        self._guard=guard
        self._stack=ExitStack()
        self._held={}
        self._spawned=None
        self._starting=False

    def __enter__(self):
        return self

    def __exit__(self,*_):
        self._stack.close()

    def hold(self,path,length,pin):
        self._guard()
        previous=identity(path)
        require(0<length and previous[3]==length,"ZTF_ORIENTATION_LAUNCH_SIZE")
        stream=self._stack.enter_context(open_record(path))
        require(record_identity(os.fstat(stream.fileno()))==previous and
                file_digest(stream,"sha256").hexdigest()==pin and identity(path)==previous,
                "ZTF_ORIENTATION_LAUNCH_PIN")
        self._held[path]=(previous,stream)

    def verify(self):
        self._guard()
        require(all(identity(path)==old==record_identity(os.fstat(stream.fileno()))
                    for path,(old,stream) in self._held.items()),"ZTF_ORIENTATION_LAUNCH_DRIFT")

    def create_original(self,authorize,spawn,*,preflight):
        require(not self._starting,"ZTF_ORIENTATION_LAUNCH_REPLAY")
        self.verify()
        require(authorize(None) is True,"ZTF_ORIENTATION_LAUNCH_PERMISSION")
        self.verify()
        preflight()
        self._starting=True
        self._spawned=spawn(self._root)
        return self._spawned

    def verify_original(self,original):
        require(original is self._spawned and original.poll() is None,"ZTF_ORIENTATION_LAUNCH_ORIGINAL")
        self.verify()


def run_admitted_probe(*,work,authority,claim,scope,nonce,profile_directory,profile_slot,title,window_class,
                       max_arcsec,configuration,bridge,fetch_packet,verify_capacity,seconds,fetch_release_packet=None,live_token=None):
    admitted=authority.read()
    root=Path(work)
    require(scope["operation"]==admitted["operation"]==OPERATION and
        all(scope[k]==admitted[k] for k in ("reservation","session")) and
        scope["subjectSha256"]==configuration["subjectSha256"] and
        NONCE.fullmatch(nonce) and root.is_absolute() and root.drive=="O:" and root.resolve(strict=True)==root and
        root.name==scope["reservation"] and claim["action"]=="ACQUIRE" and PIN.fullmatch(claim["claimSha256"]) and
        0<seconds<=30,"ZTF_ORIENTATION_LAUNCH_SCOPE")
    root_pin=identity(root,directory=True)

    def guard():
        validate_registered_parent(authority.original,admitted,authority.read)
        require(identity(root,directory=True)==root_pin,"ZTF_ORIENTATION_LAUNCH_DIRECTORY")

    guard()
    require(verify_capacity() is True,"ZTF_ORIENTATION_LAUNCH_CAPACITY")
    profile=ProfileCustody(profile_directory,scope,profile_slot)
    live=LiveAdmission(scope=scope,admission=admitted,nonce=nonce,endpoints=[endpoint_for(nonce)],
        seconds=seconds,profile=profile,operation=OPERATION,token=live_token)
    script,script_pin=assemble(scope=scope,nonce=nonce,live_pin=live.launch_pin(),native_profile=profile.startup_pin())
    require(configuration["installed"]["pixInsightSha256"]==EXECUTABLE_SHA256 and
            configuration["installed"]["frozenInputsSha256"]==sha256(Path(__file__).with_name("piano-statico.json").read_bytes()).hexdigest(),
            "ZTF_ORIENTATION_LAUNCH_SUBJECT")
    fields=frames()
    with ProbeFiles(root,guard) as held:
        held.hold(EXECUTABLE,EXECUTABLE_SIZE,EXECUTABLE_SHA256)
        for field in FIELDS:
            row=fields[field]
            held.hold(Path(row["inputFits"]),row["reference"]["input"]["byteLength"],row["inputFitsSha256"])
        target=root/SCRIPT_LEAF
        durable(target,script)
        held.hold(target,len(script),script_pin)
        argv=build_argv(EXECUTABLE,target,profile_slot)
        start=dict(admitted,action="START_ORIENTATION_PROBE",scriptSha256=script_pin,
            argvSha256=sha256(wire(argv)).hexdigest(),profileSlot=profile_slot,claimSha256=claim["claimSha256"])
        observed_close=observed_exit=None

        def read_prepared():
            held.verify()
            profile.assert_before_launch()
            return dict(start)

        def channels_live(read):
            held.verify()
            return read()

        group=SupervisorGroup((
            Channel("admission",live.endpoint,lambda pipe,witness,read:
                live.serve(pipe,original=witness,read_live=lambda:channels_live(read))),
            Channel("observation",endpoint_for(nonce),lambda pipe,witness,read:
                serve_orientation(pipe,root=root,scope=scope,admitted=admitted,original=witness,
                read_live=lambda:channels_live(read),verify_image=verify_native_image,
                script_sha256=script_pin,max_arcsec=max_arcsec,seconds=seconds)),
        ),seconds=seconds)
        app=ApplicationSupervisor(group=group,custody=held,registered_parent=authority.original,
            admission=admitted,read_live=authority.read,profile=profile)
        verifier=ProbeAuthority(bridge,configuration,read_live=authority.read,read_prepared=read_prepared,
            read_close=lambda:observed_close,read_exit=lambda:observed_exit,fetch_packet=fetch_packet,
            fetch_release_packet=fetch_release_packet)
        require(verifier.join(claim) is True,"ZTF_ORIENTATION_LAUNCH_CLAIM")
        permit=None

        def approve(_):
            nonlocal permit
            require(verify_capacity() is True,"ZTF_ORIENTATION_LAUNCH_CAPACITY")
            permit=verifier.authorize_start(read_prepared())
            return permit is not None

        def spawn(directory):
            require(directory==root and verify_capacity() is True,"ZTF_ORIENTATION_LAUNCH_CAPACITY")
            require(verifier.consume_start(permit,read_prepared()) is True,"ZTF_ORIENTATION_LAUNCH_PERMISSION")
            guard()
            return subprocess.Popen(argv,cwd=root,executable=str(EXECUTABLE))

        def authorize_close(request):
            nonlocal observed_close
            require(observed_close is None,"ZTF_ORIENTATION_CLOSE_REPLAY")
            observed_close=dict(request)
            return verifier.authorize_close(request)

        def authorize_release(proof):
            nonlocal observed_exit
            require(observed_exit is None,"ZTF_ORIENTATION_EXIT_REPLAY")
            observed_exit=dict(proof)
            return verifier.authorize_release(proof)

        with app:
            app.start(approve,spawn)
            result=app.finish_channels()
            require(result["observation"]["observationSha256"]==sha256((root/RESULT).read_bytes()).hexdigest(),
                    "ZTF_ORIENTATION_LAUNCH_OBSERVATION")
            exit_receipt=close_orientation(work=root,admitted=admitted,claim=claim,application=app,
                read_live=authority.read,script_sha256=script_pin,max_arcsec=max_arcsec,title=title,window_class=window_class,
                authorize_close=authorize_close,consume_close=verifier.consume_close,authorize_release=authorize_release,
                read_release_permit=verifier.read_release_permit,
                seconds=seconds)
            require(verifier.shutdown() is True,"ZTF_ORIENTATION_LAUNCH_SHUTDOWN")
            return exit_receipt

def run_from_handoff(stream,reply,*,state,work_base,read_dispatch,profile_directory,bridge,fetch_packet,verify_capacity,fetch_release_packet=None):
    """Report only a completed observation and confirmed original exit to the controller."""
    from ingresso_padre import bind_parent_handoff

    with bind_parent_handoff(stream,state=state,work_base=work_base) as (authority,admitted,work,claim):
        config=read_dispatch(authority,dict(admitted),work,dict(claim))
        require(type(config) is dict and set(config)=={"scope","nonce","profile_slot","title","window_class",
            "max_arcsec","configuration","seconds","live_token"} and PIN.fullmatch(config["live_token"]),
            "ZTF_ORIENTATION_LAUNCH_DISPATCH")
        outcome=run_admitted_probe(work=work,authority=authority,claim=claim,
            profile_directory=profile_directory,bridge=bridge,fetch_packet=fetch_packet,verify_capacity=verify_capacity,
            fetch_release_packet=fetch_release_packet,**config)
        encoded=wire(outcome)+bytes([10])
        require(reply.write(encoded)==len(encoded),"ZTF_ORIENTATION_LAUNCH_HANDOFF_REPLY")
        reply.flush()
        return dict(outcome)
