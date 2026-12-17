"""Serve the v9 XSPD exchange using retained local exports and independent catalog checks."""
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from time import monotonic

from fonte_r4 import identity as safe_identity, open_record, record_identity
from profilo_spfc import SpfcSpectralGate, ORDER, ROLES, same_scope
from xspd_custody import SpectralEvidence

LIMIT=1024**2
HEX=re.compile(r"[a-f0-9]{64}")


def need(ok,error):
    if not ok:
        raise ValueError(error)


def unique(pairs):
    row=dict(pairs)
    need(len(row)==len(pairs),"ZTF_XSPD_WIRE_DUPLICATE")
    return row


class XspdServer:
    def __init__(self, *, plan, owner, factory, verifier, read_fragment, register, admitted,
                 consent, seconds):
        scope=plan["scope"]
        self._scope=dict(scope)
        self._domain={**scope,"descriptorSha256":plan["launchDescriptorSha256"],"nonce":plan["nonce"]}
        self._fields={field:plan["fields"][field]["invocation"] for field in ("Orion","M20")}
        self._input_pins={field:plan["fields"][field]["spfc"]["inputFitsSha256"] for field in self._fields}
        root=Path(plan["xspd"]["directory"])
        need(root.is_absolute() and root.drive=="O:" and root.name==scope["reservation"] and
             root.as_posix()+"/"==plan["xspd"]["directory"] and
             plan["xspd"]["fragment"]==root.as_posix()+"/ztf-fragment.xspd" and
             plan["xspd"]["fragmentSha256"]==verifier["FRAGMENT"] and
             0<seconds<=3600,"ZTF_XSPD_SERVER_CONFIG")
        self._root=root
        self._dirs={p:safe_identity(p,directory=True) for p in (root,*root.parents)}
        self._fragment_path=plan["xspd"]["fragment"]
        self._owner=owner
        self._factory=bytes(factory)
        self._verifier=verifier
        self._read_fragment=read_fragment
        self._register=register
        self._admitted=admitted
        self._consent=consent
        self._seconds=seconds
        self._started=False
        self._gate=None

    def _live(self,binding=None):
        need(self._admitted(self._scope.copy()) is True and
             all(safe_identity(path,directory=True)==old for path,old in self._dirs.items()),
             "ZTF_XSPD_SERVER_ADMISSION")
        if binding is not None and binding.get("field")=="M20":
            need(self._consent(self._scope.copy(),self._fields["M20"]) is True,"ZTF_XSPD_SERVER_M20")
        return True

    def _claim(self,claim,leaf):
        need(type(claim) is dict and set(claim)=={"path","byteLength","sha256"} and
             claim["path"]==(self._root/leaf).as_posix() and
             type(claim["byteLength"]) is int and 0<claim["byteLength"]<=LIMIT and
             isinstance(claim["sha256"],str) and HEX.fullmatch(claim["sha256"]),"ZTF_XSPD_SERVER_PIN")
        return self._root/leaf

    def _read_owned(self,stack,claim,leaf):
        path=self._claim(claim,leaf)
        prior=safe_identity(path)
        stream=stack.enter_context(open_record(path))
        need(record_identity(os.fstat(stream.fileno()))==prior,"ZTF_XSPD_SERVER_IDENTITY")
        data=stream.read(LIMIT+1)
        need(len(data)==claim["byteLength"] and sha256(data).hexdigest()==claim["sha256"] and
             safe_identity(path)==record_identity(os.fstat(stream.fileno()))==prior,"ZTF_XSPD_SERVER_READBACK")
        return data

    def _fragment(self,claim):
        self._claim(claim,"ztf-fragment.xspd")
        need(claim["sha256"]==self._verifier["FRAGMENT"],"ZTF_XSPD_SERVER_FRAGMENT")
        data=self._read_fragment(self._fragment_path,claim["sha256"])
        need(type(data) is bytes and len(data)==claim["byteLength"] and
             sha256(data).hexdigest()==claim["sha256"],"ZTF_XSPD_SERVER_FRAGMENT")
        return data

    def serve(self,pipe,original,read):
        need(not self._started,"ZTF_XSPD_SERVER_REPLAY")
        self._started=True
        deadline=monotonic()+self._seconds

        def guard():
            original.check()
            read()
            self._live()
            left=deadline-monotonic()
            need(left>=0.001,"ZTF_XSPD_SERVER_TIMEOUT")
            return left

        def receive(name,keys):
            while not pipe.poll(min(0.5,guard())):
                pass
            guard()
            row=json.loads(pipe.recv_bytes(2048),object_pairs_hook=unique)
            need(type(row) is dict and set(row)=={"name",*keys} and row["name"]==name,
                 "ZTF_XSPD_SERVER_ORDER")
            return row

        def respond(result):
            guard()
            raw=json.dumps({"result":result},ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
            need(0<len(raw)<=2048,"ZTF_XSPD_SERVER_REPLY")
            pipe.send_bytes(f"{len(raw):04x}".encode("ascii")+raw)

        with ExitStack() as held:
            before=receive("before",("scope","before","input"))
            need(same_scope(before["scope"],self._scope),"ZTF_XSPD_SERVER_SCOPE")
            baseline=self._read_owned(held,before["before"],"filters-before.xspd")
            fragment=self._fragment(before["input"])
            self._verifier["before_check"](self._factory,baseline,fragment)
            respond(True)
            after=receive("merged",("scope","before","after","input"))
            need(same_scope(after["scope"],self._scope) and after["before"]==before["before"] and
                 after["input"]==before["input"],"ZTF_XSPD_SERVER_PROFILE_BINDING")
            merged=self._read_owned(held,after["after"],"filters-after.xspd")
            spectral=SpectralEvidence(scope=self._domain,invocations=self._fields,owner=self._owner,
                live=self._live,verifier=self._verifier,factory=self._factory,baseline=baseline,merged=merged,
                fragment=fragment)
            self._gate=SpfcSpectralGate(scope=self._domain,invocations=self._fields,input_pins=self._input_pins,
                spectral=spectral,owner=self._owner,assert_live=self._live)
            respond(spectral.configuration())
            outs=[]
            for field,phase in ORDER:
                row=receive("export",("binding","proposed"))
                expected={**self._domain,"field":field,"phase":phase,"invocation":self._fields[field]}
                need(same_scope(row["binding"],expected),"ZTF_XSPD_SERVER_EXPORT_SCOPE")
                self._live(expected)
                slot={key:expected[key] for key in ("operation","request","reservation","session","field","invocation")}
                role=ROLES[phase]
                leaf=f"stage-{1 if field=='Orion' else 2}-{phase}-spfc.xspd"
                pin=row["proposed"]
                path=self._claim(pin,leaf)
                self._register(slot,role,safe_identity(path))
                proof=self._gate.observe_export(expected,byte_length=pin["byteLength"],sha256_hex=pin["sha256"])
                outs.append(proof["exportPin"])
                respond(proof)
        return outs

    def consume_for_spfc(self,scope,phase):
        self._live(scope)
        need(self._gate is not None,"ZTF_XSPD_SERVER_PROFILE_MISSING")
        return self._gate.consume_for_spfc(scope,phase)

    def consumed_profiles(self):
        return [] if self._gate is None else self._gate.consumed_profiles()