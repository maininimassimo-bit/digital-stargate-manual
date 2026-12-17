"""Verify the profile barrier through a real Windows pipe and original Qt peer."""

from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
from uuid import uuid4
import xml.etree.ElementTree as ET


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), *(str(ROOT / directory) for directory in (
    "BKL046-MARS-DECam-Pipe-PJSR-Differenziale-20261209",
    "BKL046-MARS-DECam-Pubblicazione-Differenziale-20261209",
    "BKL046-MARS-DECam-Trasporto-Differenziale-20261209",
))]
from profilo_padre import ProfiledScientificPipe
from render import OPERATION, PLAN_SHA
from trasporto import ARMS, canonical


def digest(raw):
    return sha256(raw).hexdigest()


def load(name, file, pin):
    source = file.read_bytes()
    assert digest(source) == pin
    result = ModuleType(name)
    result.__file__ = str(file)
    sys.modules[name] = result
    exec(compile(source, str(file), "exec"), result.__dict__)
    return result


def refuse(work, error):
    try:
        work()
    except ValueError as exc:
        assert str(exc) == error, exc
    else:
        raise AssertionError(f"Expected refusal: {error}")


qt = load("qt_fixture", Path("O:/BKL046-MARS-DECam-Qt-bifase-20261203/collauda.py"),
          "5d12feb5f6eeaead1afa803918b76c0e6ed9716c8fc20e15bc8ece3cf70d1474")
LocalPipe = load("pipe_local", Path("O:/BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py"),
                 "5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d").LocalPipe
verifica = load("verifica", Path("O:/BKL046-MARS-DECam-profilo-XSPD-20261203/verifica.py"),
                "bc6d42c7ad354aa4f347223deef067c3c4655a1f250bd7c3b7de4a506741c88e")
profile_path = ROOT / "BKL046-MARS-DECam-profilo-pipe-20261203/profilo_padre.py"
ProfilePipe = load("older_profile_transcript", profile_path,
                   "6ca20d92be784e430435a15f742f44e9de827f24448c25ff2ef40b65120ccda2").ProfilePipe
materials = ROOT / "BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203"
settings = (materials / "settings-candidata.json").read_bytes()
fragment = (materials / "decam-fragment.xspd").read_bytes()
factory = verifica.pinned(r"C:/Program Files/PixInsight/library/filters.xspd", verifica.FACTORY)
csv, curve = verifica.source_csv(), verifica.implementation()
profile = json.loads(settings)
gaia_pin = digest(canonical(profile["gaiaDr3Sp"]))
assert digest(settings) == "55c171780d681dc0d0fa22be3b07ce30d022340a682757ce6b536c09e59fa7dd"
assert fragment == curve["build"](csv)


CLIENT = qt.QFILE_CLIENT.split("for line in sys.stdin.buffer:")[0] + r"""
import json
from hashlib import sha256
for item in json.loads(sys.stdin.buffer.readline()):
    frame = bytes.fromhex(item)
    assert pipe.write(frame) == len(frame) and pipe.flush()
    size = int(bytes(pipe.read(4)),16)
    assert 0 < size <= 2048
    reply = json.loads(bytes(pipe.read(size)))
    assert reply.get("requestSha256",reply.get("claimSha256")) == sha256(frame).hexdigest()
    assert reply["proof"]
assert sys.stdin.buffer.readline() == b"finish\n"
pipe.close()
"""


def run(case, root, after):
    token = uuid4().hex
    endpoint = r"\\.\pipe\BKL046-MARS-PIPE-" + token
    directory = root / str(uuid4())
    directory.mkdir()
    with ExitStack() as stack:
        listener = stack.enter_context(LocalPipe(endpoint))
        listener.begin_accept()
        proc = subprocess.Popen([sys.executable, "-I", "-S", "-B", "-u", "-c", CLIENT, str(qt.RUNTIME), endpoint],
                                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        stack.callback(qt.stop, proc)
        original = stack.enter_context(qt.identity(proc.pid))
        facts = original.observe()
        scope = dict(operation=OPERATION, reservation=directory.name, request="test-request", session=facts["session"],
                     nonce=token, descriptorSha256=PLAN_SHA)
        invocations = {arm: "profile-" + arm for arm in ARMS}
        input_pins = {arm: str(index)*64 for index, arm in enumerate(ARMS, 1)}
        exported = factory if case == "invalidMerge" else after
        for name, data in {"filters-before.xspd": factory, "filters-after.xspd": exported,
                           "decam-fragment.xspd": fragment}.items():
            (directory / name).write_bytes(data)
        def verify_profile(conn, peer):
            core = {key: scope[key] for key in ("operation", "reservation", "request", "session")}
            return ProfilePipe(conn, peer, directory=directory, scope=core, settings=settings,
                               settings_sha256=digest(settings), gaia_sha256=gaia_pin, fragment_sha256=digest(fragment),
                               descriptor_sha256=PLAN_SHA, nonce=token, factory=factory, csv=csv, curve=curve,
                               assert_custody=lambda: True)
        spfc_pin = "a"*64
        def spfc(slot, length, pin):
            assert length == 42 and pin == spfc_pin
            return {"field":"Orion", "arm":slot["arm"], "inputFitsSha256":input_pins[slot["arm"]],
                    "xisfSha256":pin, "pixelValuesEqual":True, "samplesCompared":8376324, "wcsKeywordSamples":1089}
        conn = listener.accept(5)
        pipe = ProfiledScientificPipe(conn, original, scope=scope, launch_facts=facts, invocations=invocations,
                                     input_pins=input_pins, directory=directory, assert_directory=lambda p: p == directory,
                                     assert_admitted=lambda row: row == scope, make_profile=verify_profile,
                                     hold_spfc=spfc, verify_artifacts=lambda *_: False)
        refuse(lambda: pipe.receive_spfc("original"), "DECAM_PARENT_PROFILE_REQUIRED")

        def ref(raw):
            return dict(byteLength=len(raw), sha256=digest(raw))
        base = dict(scope, slot=221)
        frames = [
            dict(base, schema="BKL046_DECAM_PROFILE_BEFORE_V1", before=ref(factory), fragment=ref(fragment),
                 configuredGaiaSha256=gaia_pin),
            dict(base, schema="BKL046_DECAM_PROFILE_AFTER_V1", after=ref(exported), baselineCatalogSha256=digest(factory)),
            dict(base, schema="BKL046_DECAM_PROFILE_CONFIRM_V1", settingsSha256=digest(settings),
                 configuredGaiaSha256=gaia_pin, baselineCatalogSha256=digest(factory),
                 readbackCatalogSha256=digest(exported)),
            dict(scope, schema="BKL046_DECAM_DIFFERENTIAL_SPFC_REQUEST_V1", field="Orion",
                 arm="original", invocation=invocations["original"], sequence=1, byteLength=42, xisfSha256=spfc_pin),
        ]
        qt.transmit(proc, canonical([canonical(frame).hex() for frame in frames]))
        if case == "invalidMerge":
            refuse(lambda: pipe.receive_profile(seconds=8), "XSPD_TARGET_CHANGED_OR_MISSING")
            refuse(lambda: pipe.receive_spfc("original"), "DECAM_PARENT_PROFILE_REQUIRED")
            return dict(case=case, scientificFramesAccepted=0)
        proof = pipe.receive_profile(seconds=8)
        assert proof["catalogSha256"] == digest(exported)
        assert pipe.receive_spfc("original", seconds=5)["xisfSha256"] == spfc_pin
        receipt_scope = {key: proof[key] for key in ("settingsSha256", "catalogSha256")}
        record = {"scope": receipt_scope}
        calibration = {"scope": receipt_scope, "configuredGaiaSha256": proof["configuredGaiaSha256"],
                       "filterExports": proof["filterExports"]}
        leaf = directory / "stage-1-calibration.json"
        def verify_receipt(body):
            raw = canonical(body)
            leaf.write_bytes(raw)
            reply = {"evidence": {"record": record}, "artifacts": {"calibration": ref(raw)}}
            return pipe._verify_artifacts({"arm":"original"}, reply)
        assert verify_receipt(calibration) is False
        refuse(lambda: verify_receipt(dict(calibration, configuredGaiaSha256="0"*64)),
               "DECAM_PARENT_PROFILE_CALIBRATION")
        refuse(lambda: pipe.receive_profile(), "DECAM_PARENT_PROFILE_ORDER")
        qt.transmit(proc, b"finish")
        assert proc.wait(timeout=5) == 0, proc.stderr.read().decode(errors="replace")
        return dict(case=case, scientificFramesAccepted=1, alteredCalibrationProfileRefused=True)


model = ET.fromstring(factory)
model.append(next(ET.fromstring(fragment).iter(curve["FILTER"])))
with TemporaryDirectory(prefix="decam-profile-pipe-", dir="O:/") as folder:
    cases = [run(case, Path(folder), ET.tostring(model)) for case in ("valid", "invalidMerge")]
with Path(sys.argv[1]).open("x", encoding="ascii") as output:
    json.dump(dict(cases=cases, originalQtPipe=True, verifiedFactoryAndCurve=True, simulatedPixInsightExport=True,
                   pixInsightStarted=False, admissionRequested=False), output, indent=2)
    output.write("\n")
