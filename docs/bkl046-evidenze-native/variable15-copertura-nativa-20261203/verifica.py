"""Bind Variable15 claims to the archived native receipt and measure channel selectivity."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import zipfile

root, output = map(Path, sys.argv[1:])

def pinned(path,digest):
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==digest
    return raw

archive_digest="54377a8877cf3238f59f41e0e1bcee8f6218491bff054fbc205b1d929548b030"
receipt_digest="a4fa524484a4969a87e23a37ddce486346d7ecefb8f363bf9d61dbac188ef47c"
protocol_digest="bd6cd407d4b8591ea5d8a6a5ef210d34bba1d2f8142f8c0411b0fa2f5a99f857"
receipt_path="pi-drizzle-variable15-finite-probe-g-v2/receipt.json"
report_path="native-variable15-timer-receipt-reconciliation-g-v2/report.json"
archive_path=root/"Prove-ricevute-native-Variable15-Timer-g-v2.zip"
pinned(archive_path,archive_digest)
receipt_bytes=pinned(root/receipt_path,receipt_digest)
report=pinned(root/report_path,"676e57fd2d731208435c42e2ad2c95f68bf3f4d2c08f05c005fa141e94125ba6")
with zipfile.ZipFile(archive_path) as z:
    names=z.namelist()
    assert len(set(names))==len(names)
    assert z.read(receipt_path)==receipt_bytes
    assert z.read(report_path)==report
    checked=z.testzip()
    assert checked is None
protocol=json.loads(pinned(root/"drizzle-variable15-finite-probe-g-v2/protocol.json",protocol_digest))
receipt=json.loads(receipt_bytes)
assert receipt["status"]=="COMPLETED_VARIABLE15_CFA_FINITE_PROBE"
assert receipt["build"]==protocol["requiredBuild"]==1706
assert receipt["integrationExecutions"]==len(receipt["cases"])==len(protocol["cases"])==21
assert receipt["newIndependentNoiseFields"]==0 and not receipt["scientificAdmission"]
configs={}
disabled=("enableRejection","enableImageWeighting","enableSurfaceSplines",
          "enableLocalDistortion","enableLocalNormalization","enableAdaptiveNormalization")
for plan,observed in zip(protocol["cases"],receipt["cases"],strict=True):
    assert observed["id"]==plan["id"] and observed["status"]=="OBSERVED" and observed["returnValue"] is True
    params=observed["parametersBefore"]
    assert 'P.enableCFA = true;' in params and 'P.cfaPattern = "RGGB";' in params
    assert 'P.scale = 2.00;' in params and 'P.dropShrink = 1.00;' in params
    assert 'P.originX = 0.50;' in params and 'P.originY = 0.50;' in params
    assert all(f"P.{key} = false;" in params for key in disabled)
    assert f"P.kernelFunction = DrizzleIntegration.Kernel_{plan['kernel']};" in params
    assert f"P.useLUT = {str(plan['useLUT']).lower()};" in params
    for label in ("integration","weight"):
        grid=observed[label]
        assert [grid[k] for k in ("width","height","channels")]==[16,16,3]
        assert len(grid["samples"])==3
        assert all(len(channel)==256 and all(math.isfinite(x) for x in channel) for channel in grid["samples"])
    configs.setdefault(plan["configuration"],{})[plan["scene"]]=observed

guard=protocol["thresholds"]["finiteDifferenceGuard"]
results=[]
for config, scenes in configs.items():
    baseline=scenes["baseline"]
    for impulse,target in (("impulse-a",0),("impulse-b",1)):
        modified=scenes[impulse]
        channels=[]
        for c in range(3):
            ref=baseline["integration"]["samples"][c]
            var=modified["integration"]["samples"][c]
            w0=baseline["weight"]["samples"][c]
            w1=modified["weight"]["samples"][c]
            good=[i for i in range(256) if min(w0[i],w1[i])>guard]
            diff=[var[i]-ref[i] for i in good]
            channels.append(dict(channel="RGB"[c],commonSupported=len(good),
                                 changedAboveGuard=sum(abs(v)>guard for v in diff),
                                 maxAbsResponse=max(map(abs,diff),default=0),
                                 sumSignedResponse=math.fsum(diff),
                                 supportDisagreements=sum((a>guard)!=(b>guard) for a,b in zip(w0,w1,strict=True))))
        results.append(dict(configuration=config,scene=impulse,
                            perturbedChannel="RGB"[target],channels=channels))

with output.open("x",encoding="utf-8",newline="\n") as stream:
    json.dump(dict(schema="BKL046_VARIABLE15_NATIVE_SCOPE_CHANNEL_SELECTIVITY_V1",
                   receiptSha256=receipt_digest,protocolSha256=protocol_digest,archiveSha256=archive_digest,
                   verifiedNativeHistoricalGridCases=21,build=1706,patterns=["RGGB"],
                   phases=protocol["phases"],disabled=list(disabled),rows=results,
                   newIndependentNoiseFields=0,currentBuildQualified=False,nativeExecutions=0),
              stream,sort_keys=True,indent=2,allow_nan=False)
    stream.write("\n")
