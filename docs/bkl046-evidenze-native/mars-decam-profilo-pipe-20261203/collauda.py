from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp
from uuid import uuid4
import xml.etree.ElementTree as ET

sys.path.insert(0,str(Path(__file__).parent))
def pinned(path,pin,name):
    raw=Path(path).read_bytes()
    assert sha256(raw).hexdigest()==pin
    module=type(sys)(name)
    module.__file__=path
    sys.modules[name]=module
    exec(compile(raw,path,"exec"),module.__dict__)
    return module

qt=pinned("O:/BKL046-MARS-DECam-Qt-bifase-20261203/collauda.py",
          "5d12feb5f6eeaead1afa803918b76c0e6ed9716c8fc20e15bc8ece3cf70d1474","qt")
LocalPipe=pinned("O:/BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py",
             "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d","pipe_candidate").LocalPipe
OriginalPeer=pinned("O:/BKL046-MARS-DECam-SPFC-pipe-20261203/attesta.py",
          "59d53120920a94e058340020b2aed63a28b6609a1e5a06b98240b3053cb82587","peer").OriginalPeer
verifier=pinned("O:/BKL046-MARS-DECam-profilo-XSPD-20261203/verifica.py",
                 "bc6d42c7ad354aa4f347223deef067c3c4655a1f250bd7c3b7de4a506741c88e","verifica")
from profilo_padre import ProfilePipe,canonical,digest
folder=Path("O:/BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203")
settings=(folder/"settings-candidata.json").read_bytes()
settings_digest="55c171780d681dc0d0fa22be3b07ce30d022340a682757ce6b536c09e59fa7dd"
assert digest(settings)==settings_digest
factory=verifier.pinned(r"C:/Program Files/PixInsight/library/filters.xspd",verifier.FACTORY)
csv=verifier.source_csv()
curve=verifier.implementation()
fragment=(folder/"decam-fragment.xspd").read_bytes()
assert fragment==curve["build"](csv)
working=ET.fromstring(factory)
working.append(next(ET.fromstring(fragment).iter(curve["FILTER"])))
after=ET.tostring(working)
working.remove(next(entry for entry in working if entry.tag==curve["FILTER"]))
mutated=ET.tostring(working)
gaia_pin=digest(canonical(json.loads(settings)["gaiaDr3Sp"]))

child=qt.QFILE_CLIENT.split("for line in sys.stdin.buffer:")[0]+r"""
import json
from hashlib import sha256
messages=json.loads(sys.stdin.buffer.readline())
for dat in messages:
    frame=bytes.fromhex(dat)
    assert pipe.write(frame)==len(frame) and pipe.flush()
    n=int(bytes(pipe.read(4)),16)
    assert 0<n<=2048
    reply=json.loads(bytes(pipe.read(n)))
    assert reply["requestSha256"]==sha256(frame).hexdigest()
    assert reply["proof"]
assert sys.stdin.buffer.readline()==b"finish\n"
pipe.close()
"""
def ref(raw): return dict(byteLength=len(raw),sha256=digest(raw))
def run(case,root,created):
    endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+uuid4().hex
    directory=root/str(uuid4())
    directory.mkdir()
    created.append(directory)
    with ExitStack() as stack:
        listener=stack.enter_context(LocalPipe(endpoint))
        listener.begin_accept()
        proc=subprocess.Popen([sys.executable,"-I","-S","-B","-u","-c",child,str(qt.RUNTIME),endpoint],
                             stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        stack.callback(qt.stop,proc)
        held=stack.enter_context(qt.identity(proc.pid))
        original=held.observe()
        scope=dict(operation=qt.OPERATION,reservation=directory.name,request="test-request",session=original["session"])
        base=dict(scope,nonce=uuid4().hex,descriptorSha256=qt.DESCRIPTOR)
        first=mutated if case=="wrong-baseline" else factory
        last=mutated if case=="wrong-readback" else after
        for name,data in {"filters-before.xspd":first,"filters-after.xspd":last,"decam-fragment.xspd":fragment}.items():
            (directory/name).write_bytes(data)
        peer=OriginalPeer(held,launch_facts=original,scope=base,assert_admitted=lambda _:True)
        live=case!="lost-admission"
        gate=ProfilePipe(listener.accept(4),peer,directory=directory,scope=scope,settings=settings,
                    settings_sha256=settings_digest,gaia_sha256=gaia_pin,fragment_sha256=digest(fragment),
                    descriptor_sha256=qt.DESCRIPTOR,nonce=base["nonce"],factory=factory,csv=csv,curve=curve,
                    assert_custody=lambda:live)
        messages=[
            dict(base,slot=221,schema="BKL046_DECAM_PROFILE_BEFORE_V1",before=ref(first),fragment=ref(fragment),
                 configuredGaiaSha256="0"*64 if case=="wrong-gaia" else gaia_pin),
            dict(base,slot=221,schema="BKL046_DECAM_PROFILE_AFTER_V1",after=ref(last),baselineCatalogSha256=digest(first)),
            dict(base,slot=221,schema="BKL046_DECAM_PROFILE_CONFIRM_V1",settingsSha256=settings_digest,
                 configuredGaiaSha256=gaia_pin,baselineCatalogSha256=digest(first),
                 readbackCatalogSha256="0"*64 if case=="wrong-confirmation" else digest(last)),
        ]
        qt.transmit(proc,canonical([canonical(row).hex() for row in messages]))
        try:
            proof=gate.run(seconds=8)
        except ValueError as exc:
            wanted={"wrong-baseline":"DECAM_PROFILE_BASELINE_CHANGED","wrong-readback":"XSPD_EXISTING_FILTER_OR_DEFAULT_CHANGED",
                    "wrong-gaia":"DECAM_PROFILE_PIPE_MESSAGE","wrong-confirmation":"DECAM_PROFILE_PIPE_MESSAGE",
                    "lost-admission":"DECAM_PROFILE_PIPE_AUTHORITY"}
            assert str(exc)==wanted.get(case),(case,exc)
            return dict(case=case,scientificReady=False)
        assert case=="valid" and proof["filters_after"]==after
        assert proof["approved_settings_sha256"]==settings_digest
        qt.transmit(proc,b"finish")
        assert proc.wait(timeout=5)==0,proc.stderr.read().decode(errors="replace")
        return dict(case=case,scientificReady=True)

before=qt.STATE.read_bytes()
root=Path(mkdtemp(prefix="BKL046-profile-pipe-",dir="O:/"))
created=[]
try:
    rows=[run(case,root,created) for case in ("valid","wrong-baseline","wrong-readback","wrong-gaia","wrong-confirmation","lost-admission")]
finally:
    for directory in created:
        for name in ("filters-before.xspd","filters-after.xspd","decam-fragment.xspd"):
            (directory/name).unlink(missing_ok=True)
        directory.rmdir()
    root.rmdir()
assert qt.STATE.read_bytes()==before
print(json.dumps(dict(cases=rows,qtFixture=True,nativePixInsight=False,canonicalAdmissionRequested=False,
                      realFactoryAndCurve=True,activeSha256=digest(before)),sort_keys=True))