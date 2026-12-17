from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
from zipfile import ZipFile

here = Path(__file__).parent
ns = runpy.run_path(str(here/"avvio.py"))
with ZipFile(Path(sys.argv[1])) as source:
    legacy_bytes = source.read("payload/service/ricevuta.py")
assert sha256(legacy_bytes).hexdigest() == "6cd9ff98fb5abd59d3d83ed0ea502229af7d6f381c851f734388d8450bf095f5"
legacy = {}
exec(compile(legacy_bytes,"pinned-ricevuta.py","exec"),legacy)
digest, encode = ns["digest"], ns["encode"]
raw_der = bytes.fromhex("302a300506032b6570032100") + bytes(range(32))
cipher = b"fixture ciphertext only"
bundle = encode({"schema":"BKL046_MARS_PJSR_BOOTSTRAP_KEY_V1","serviceSid":ns["SERVICE_SID"],
    "publicDer":b64encode(raw_der).decode(),"publicSha256":digest(raw_der),
    "cipher":b64encode(cipher).decode(),"cipherSha256":digest(cipher)},sorted_keys=False)
reservation = ns["RESERVATION"]
r4 = {"reservation":reservation,"releaseAbsent":True,"writeRightsDenied":60,
      "verifiedSha256":{"active.json":"a"*64,reservation+"-acquired.json":"a"*64,reservation+"-original.json":"b"*64},
      "recordIdentities":{}}
process = {"pid":77,"session":0,"bootId":24,"sequence":"7","createdFiletime":"105"}

def run_case(root, case):
    dispatches = []
    def fail():
        raise ValueError("fixture boundary lost")
    def publish(path, raw):
        with path.open("xb") as file:
            file.write(raw)
        return digest(path.read_bytes())
    def observe(start):
        start()
        return {"readyFiletime":101,"dispatchFiletime":104,"observedStopFiletime":110,
                "observation":{"service":"DSGMarsPjsrIssuer","state":"Stopped","exitCode":0,
                               "serviceExit":0,"process":process}}
    seen = {**process,"pid":78} if case=="wrong-pid" else process
    receipt = legacy["create"](ns["ATTEMPT"],ns["POLICY"],seen,
                 {"created":True,"publicSha256":digest(raw_der),"bundleSha256":digest(bundle)},r4)
    def read_outputs():
        return (receipt,bundle+b" " if case=="changed-bundle" else bundle,
                (112,112) if case=="late-receipt" else (108,109),(105,107))
    return ns["run"](root,"a"*64,
        before=lambda:{"bootId":24,"attempt":ns["ATTEMPT"],"workerPolicySha256":ns["POLICY"]},
        guard_marker=lambda:None,guard_start=fail if case=="after-marker" else lambda:None,
        observe=observe,start_service=lambda:dispatches.append(True),read_outputs=read_outputs,
        verify_receipt=legacy["verify"],prove_r4=lambda:r4,publish=publish,read=Path.read_bytes)

with tempfile.TemporaryDirectory() as name:
    parent = Path(name)
    outcomes = {}
    for case, reason in (("valid",None),("after-marker","fixture boundary lost"),("wrong-pid","PJSR_RECEIPT_SCM_RESULT"),
                         ("late-receipt","BOOTSTRAP_HANDOFF_TIME"),("changed-bundle","BOOTSTRAP_HANDOFF_BUNDLE_SCOPE")):
        root = parent/case
        root.mkdir()
        try:
            row = run_case(root,case)
        except ValueError as exc:
            assert str(exc) == reason
        else:
            assert reason is None and row["observedPid"]==77 and row["bundleSha256"]==digest(bundle)
        marker = root/ns["MARKER"]
        assert marker.exists() and (root/ns["TERMINAL"]).exists() == (reason is None)
        before = marker.read_bytes()
        try:
            run_case(root,"valid")
        except FileExistsError:
            pass
        else:
            raise AssertionError("existing dispatch marker was accepted")
        assert marker.read_bytes()==before
        outcomes[case] = reason or "OBSERVED"
print(json.dumps({"cases":outcomes,"legacyReceiptVerifier":True,"scmSimulated":True,
                  "nativeAdmission":False,"pixInsightStarted":False},sort_keys=True))