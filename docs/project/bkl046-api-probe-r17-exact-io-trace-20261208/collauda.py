from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
DECODERS = {
    "probe_receipt.py":"d1ddbc4a3afeeaa978536e5fd4712aca368de2ddc9eaeb3d07bdc058eef06e0b",
    "probe_native_diagnostic.py":"fe510919137660b94a4a8fd7fad20959f4c203f5ce8a34972f420d0644c6bdff",
}
FILES = (
    ("probe_entry.py","a36e6b46ca19f3dae018052b39f9a5b3e108905d8e1537623077dd0e6c6ec1e8"),
    ("00-native_dark_statistics.js","0603e624bac28deb5b597bda01ebb5d37d2ccb001d575dc4dec4dfc62a433357"),
    ("01-native_calibration_uint16_frame.jsh","d1d6a8e4560f3e62dca48621014ed8df58c3c411c3dd50f291d0dcabf4ee84a6"),
    ("02-native_calibration_pair_statistics.jsh","d621849911d073b2872d3e80a8f5febce2e916b9296a7f43350f769d7a89ee97"),
    ("03-native_calibration_pair_adapter.jsh","1bf00a42b7de8bcdc73870356c019b492ab0d27dfa0357676642ce5af4be4c6f"),
    ("04-native_calibration_pair_compatibility_probe.jsh","82709c3a1ba9fe5a372f4d43e172442fcd6cb4d5133ffadaa88b4911d5567259"),
    ("05-native_probe_owner.jsh","199374ef5d467ea81ea5986873da289dd8fbdf79fbb81ad375b2e6b7f039af16"),
)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def main(report):
    pinned=[]
    for leaf, expected in FILES:
        path=ROOT/"fonti"/leaf
        raw=path.read_bytes()
        need(sha256(raw).hexdigest()==expected,leaf)
        pinned.append((path,raw,expected))
    renderer=runpy.run_path(str(pinned[0][0]))
    renderer["EffectsPermit"].render.__globals__["secrets"].token_bytes=lambda n: bytes(range(n))
    scope=dict(operationRef="f"*32,sessionNonce="a"*32,planSha256="b"*64,implementationSha256="c"*64)
    work="O:/dsg-shared-runtime-v3/fixture-io-trace/"+scope["operationRef"]
    entry=renderer["EffectsPermit"](renderer["render_entry"],work,scope,lambda *_:None)
    inputs=[dict(role=role,raw=raw,sha256=pin) for role,(_,raw,pin) in zip(renderer["ROLES"],pinned[1:],strict=True)]
    source=entry.render(inputs,scope,work,deadline_epoch_milliseconds=1796718605000,maximum_seconds=2)
    result=subprocess.run(["node",str(ROOT/"traccia.cjs"),work],input=source,check=True,capture_output=True,timeout=10)
    data=json.loads(result.stdout)
    verified = {}
    for leaf,pin in DECODERS.items():
        decoder=(ROOT/"fonti"/leaf).read_bytes()
        need(sha256(decoder).hexdigest()==pin,leaf)
        verified[leaf]=decoder
    receipt_module = {"__name__":"receipt_fixture"}
    exec(compile(verified["probe_receipt.py"],"probe_receipt.py","exec"),receipt_module)
    diagnostic_source = verified["probe_native_diagnostic.py"].decode("utf-8")
    use = "from tools.scientific_transients import probe_receipt"
    need(diagnostic_source.count(use)==1,"Exact fixture-only module binding")
    diagnostic = {"__name__":"diagnostic_fixture","probe_receipt":SimpleNamespace(**receipt_module)}
    exec(compile(diagnostic_source.replace(use,""),"probe_native_diagnostic.py","exec"),diagnostic)
    for name,row in data["cases"].items():
        diagnostic_raw=row.pop("diagnosticRaw")
        if diagnostic_raw is None:
            row["dataOnlyDiagnosticClassification"]=None
            continue
        try:
            classification=diagnostic["classify"](diagnostic_raw.encode("utf-8"),scope)
        except ValueError as error:
            need(name=="cancelled-after-write" and
                 str(error)=="API_PROBE_NATIVE_DIAGNOSTIC_OWNED_IO_UNCERTAIN_HOLD","Unexpected decoder refusal")
            row["dataOnlyDiagnosticClassification"]="HOLD"
        else:
            need(name!="cancelled-after-write" and classification["outcome"]=="ABORT","Unexpected diagnostic class")
            row["dataOnlyDiagnosticClassification"]="ABORT"
    data.update(decoderPins=DECODERS)
    data.update(generatedEntrySha256=sha256(source).hexdigest(),sourcePins=dict(FILES),
                nativePjsrRuntimeTested=False,scientificClosures=0,nativeAdmissionRequested=False,pixInsightStarted=False)
    with report.open("x",encoding="utf-8") as file:
        json.dump(data,file,sort_keys=True,indent=2)
        file.write("\n")
    print(json.dumps({key:[row["receiptState"],row["diagnosticIO"],row["writeAttempts"]]
                      for key,row in data["cases"].items()},sort_keys=True))


if __name__=="__main__":
    main(Path(sys.argv[1]))
