"""Reconstruct the native start observation from its protected, staged files."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path

from assembla import build
from avvio_produzione import EXECUTABLE,DESCRIPTOR_SHA256
from chiusura_padre import read_terminal_attestation
from conferma import PIN,require,wire
from finestra_nativa import describe,owned_visible
from fonte_r4 import ProcessWitness,from_pairs,identity,open_record,record_identity
from identita_nativa import bind_original_reader
from pipe_firmatario import verified_scope
from profilo_nativo import build_argv
from tentativo import production_sources

LIMITS={"piano-firmato.json":128*1024,"piano-risolto.json":128*1024,"avvio-native.js":512*1024}
TRAILER=b"\n})("
END=b");\n"


def bind_prepared_observation(*,work,admitted,read_live,binding_sha256,verify_plan):
    scope=verified_scope(admitted)
    work=Path(work)
    require(work.is_absolute() and work.drive=="O:" and work.name==scope["reservation"] and
            work.resolve(strict=True)==work and isinstance(binding_sha256,str) and PIN.fullmatch(binding_sha256)
            and callable(verify_plan),"ZTF_OBSERVER_PREPARED_CONFIG")
    chain={path:identity(path,directory=True) for path in (work,*work.parents)}

    def guard():
        require(read_live()==scope and all(identity(path,directory=True)==old for path,old in chain.items()),
                "ZTF_OBSERVER_PREPARED_CUSTODY")

    def read_start():
        guard()
        with ExitStack() as stack:
            captured={}
            held={}
            for name,limit in LIMITS.items():
                target=work/name
                prior=identity(target)
                stream=stack.enter_context(open_record(target))
                raw=stream.read(limit+1)
                require(0<len(raw)<=limit and prior==identity(target)==record_identity(os.fstat(stream.fileno())),
                        "ZTF_OBSERVER_PREPARED_FILE")
                captured[name]=raw
                held[target]=(stream,prior)
            binding=captured["piano-firmato.json"]
            resolved=captured["piano-risolto.json"]
            script=captured["avvio-native.js"]
            require(sha256(binding).hexdigest()==binding_sha256 and verify_plan(binding,resolved) is True,
                    "ZTF_OBSERVER_PREPARED_PLAN")
            plan=json.loads(resolved,object_pairs_hook=from_pairs)
            require(all(plan["scope"][k]==scope[k] for k in ("operation","session","reservation")) and
                    plan["launchDescriptorSha256"]==DESCRIPTOR_SHA256,"ZTF_OBSERVER_PREPARED_SCOPE")
            _,marker,tail=script.rpartition(TRAILER)
            require(marker and tail.endswith(END),"ZTF_OBSERVER_PREPARED_TRAILER")
            config=json.loads(tail[:-len(END)],object_pairs_hook=from_pairs)
            require(set(config)=={"handoff","confirmation","liveAdmission","nonce","channels","nativeProfile"} and
                    config["handoff"]["root"]==work.as_posix() and
                    config["handoff"]["bindingSha256"]==binding_sha256,"ZTF_OBSERVER_PREPARED_TRAILER")
            compiled,pins=build(**production_sources(),receipt=config["handoff"],confirmation=config["confirmation"],
                live_admission=config["liveAdmission"],nonce=config["nonce"],channels=config["channels"],
                native_profile=config["nativeProfile"],resolved_plan=resolved)
            require(compiled==script,"ZTF_OBSERVER_PREPARED_SCRIPT")
            require(all(prior==identity(path)==record_identity(os.fstat(stream.fileno()))
                    for path,(stream,prior) in held.items()),"ZTF_OBSERVER_PREPARED_FILE_DRIFT")
            guard()
            profile=config["nativeProfile"]["slot"]
            argv=build_argv(EXECUTABLE,work/"avvio-native.js",profile)
            return dict(action="START_NATIVE",operation=scope["operation"],reservation=scope["reservation"],
                session=scope["session"],slot=1,profileSlot=profile,entrySha256=config["handoff"]["entrySha256"],
                bindingSha256=binding_sha256,startupScriptSha256=pins["startupScriptSha256"],
                argvSha256=sha256(wire(argv)).hexdigest())
    return read_start

def bind_closure_observation(*,work,admitted,scope,read_live,original,node,invocation,title,window_class):
    admission=verified_scope(admitted)
    scope=dict(scope)
    original=dict(original)
    work=Path(work)
    require(work.is_absolute() and work.drive=="O:" and work.name==admission["reservation"] and
            work.resolve(strict=True)==work and all(scope[k]==admission[k] for k in ("operation","session","reservation"))
            and set(original)=={"pid","creationFiletime","session"} and original["session"]==admission["session"] and
            original["pid"]!=admission["originalParentPid"] and isinstance(title,str) and title and
            isinstance(window_class,str) and window_class,"ZTF_OBSERVER_CLOSE_CONFIG")
    chain={path:identity(path,directory=True) for path in (work,*work.parents)}
    limits={"close-observed-window.json":4096,"close-observed-frame.png":16*1024**2,
            "m20-terminal-transcript.json":12288}

    def guard():
        require(read_live()==admission and all(identity(path,directory=True)==old for path,old in chain.items()),
                "ZTF_OBSERVER_CLOSE_CUSTODY")

    def read_close():
        guard()
        with ExitStack() as stack:
            witness=ProcessWitness(original["pid"],int(original["creationFiletime"]),original["session"])
            stack.callback(witness.close)
            captured={}
            held={}
            for name,limit in limits.items():
                target=work/name
                prior=identity(target)
                stream=stack.enter_context(open_record(target))
                raw=stream.read(limit+1)
                require(0<len(raw)<=limit and prior==identity(target)==record_identity(os.fstat(stream.fileno())),
                        "ZTF_OBSERVER_CLOSE_FILE")
                captured[name]=raw
                held[target]=(stream,prior)
            raw_window=captured["close-observed-window.json"]
            window=json.loads(raw_window,object_pairs_hook=from_pairs)
            require(type(window) is dict and wire(window)==raw_window and
                    all(window.get(key)==value for key,value in original.items()),"ZTF_OBSERVER_CLOSE_WINDOW")
            hwnd=window["hwnd"]
            visible=describe(hwnd,original["pid"])
            require(visible["title"]==title and visible["windowClass"]==window_class and
                    all(window.get(key)==value for key,value in visible.items()) and
                    owned_visible(original["pid"])==[hwnd],"ZTF_OBSERVER_CLOSE_WINDOW")
            frame=captured["close-observed-frame.png"]
            require(frame.startswith(b"\x89PNG\r\n\x1a\n"),"ZTF_OBSERVER_CLOSE_FRAME")
            terminal=read_terminal_attestation(node,captured["m20-terminal-transcript.json"],scope,original,invocation)
            require(terminal["readbackVerified"] is True and terminal["outcome"]=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW",
                    "ZTF_OBSERVER_CLOSE_TERMINAL")
            require(all(prior==identity(path)==record_identity(os.fstat(stream.fileno()))
                    for path,(stream,prior) in held.items()),"ZTF_OBSERVER_CLOSE_FILE_DRIFT")
            require(describe(hwnd,original["pid"])==visible and owned_visible(original["pid"])==[hwnd],
                    "ZTF_OBSERVER_CLOSE_WINDOW")
            witness.check()
            guard()
            return dict(scope,**{k:v for k,v in original.items() if k!="session"},action="CLOSE_NATURAL",hwnd=hwnd,
                        terminalSha256=terminal["receiptSha256"],frameSha256=sha256(frame).hexdigest())
    return read_close

def bind_native_close_reader(*,work,authority,scope,node,invocation,title,window_class):
    """The observer learns the image identity from the admitted parent's durable record."""
    admitted=authority.read()
    read_original=bind_original_reader(work,authority)
    reader=None

    def read_close():
        nonlocal reader
        original=read_original()
        if reader is None:
            reader=bind_closure_observation(work=work,admitted=admitted,scope=scope,read_live=authority.read,
                original=original,node=node,invocation=invocation,title=title,window_class=window_class)
        result=reader()
        require(read_original()==original,"ZTF_OBSERVER_CLOSE_ORIGINAL")
        return result
    return read_close

def run_scientific_observer(*,work,authority,claim,protected_scope,close_scope,own,signer,node,
                            invocation,title,window_class,binding_sha256,verify_plan,sign,run_seconds):
    """Run the interactive side with the production evidence readers and the attested signer."""
    from emetti_osservazione import bind_interactive_observer
    from pipe_osservatore import run_production_observer

    admitted=authority.read()
    require(all(protected_scope.get(key)==value for key,value in admitted.items()) and
            protected_scope.get("sessionNonce")==claim["sessionNonce"] and
            close_scope.get("bindingSha256")==binding_sha256,"ZTF_OBSERVER_NATIVE_SCOPE")
    start=bind_prepared_observation(work=work,admitted=admitted,read_live=authority.read,
        binding_sha256=binding_sha256,verify_plan=verify_plan)
    close=bind_native_close_reader(work=work,authority=authority,scope=close_scope,node=node,
        invocation=invocation,title=title,window_class=window_class)
    observe=bind_interactive_observer(scope=protected_scope,read_live=authority.read,
        read_start=start,read_close=close,sign=sign)
    return run_production_observer(scope=admitted,claim=claim,own=own,signer=signer,observe=observe,
        read_live=authority.read,run_seconds=run_seconds)

def run_observer_with_delivered_plan(*,work,authority,claim,configuration,layout_raw,layout_sha256,
                                     request,nonce,verify_plan,**process):
    """Use the verified delivery rather than a caller-supplied digest or M20 scope."""
    from consegna_piano import read_delivered_plan

    binding,verify_binding,configured=read_delivered_plan(work=work,authority=authority,claim=claim,
        configuration=configuration,layout_raw=layout_raw,layout_sha256=layout_sha256,request=request,nonce=nonce)
    pin=configured["validatedLaunchBindingSha256"]
    close_scope={k:binding[k] for k in ("operation","reservation","request","nonce","session","descriptorSha256")}
    close_scope.update(bindingSha256=pin,slot=1)

    def verify_resolved(actual,resolved):
        row=json.loads(actual,object_pairs_hook=from_pairs)
        return verify_binding(row) and verify_plan(actual,resolved) is True

    return run_scientific_observer(work=work,authority=authority,claim=claim,close_scope=close_scope,
        invocation=binding["invocations"]["M20"],binding_sha256=pin,verify_plan=verify_resolved,**process)
