"""BKL-051 terminal evidence readback, without executing the archived entry."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import zipfile

runtime, state, baseline, output = map(Path, sys.argv[1:])
INDEX_PIN="d9cf9fab7c8d45bf4987fe0668111af7336959f2f330e198d3d17f04e300e48f"

def digest(data):
    return sha256(data).hexdigest()

def require(condition, label):
    if not condition:
        raise ValueError(label)

def read(path, pin=None):
    raw = path.read_bytes()
    require(pin is None or digest(raw)==pin, "PIN:"+path.name)
    return raw

base = json.loads(read(baseline,INDEX_PIN))
rows = [r for r in base["rows"] if r["state"] == "NORMAL_RELEASE_VERIFIED"]
require(len(rows)==2 and len({r["reservation"] for r in rows})==2,"HISTORICAL_RELEASE_SCOPE")
active = read(state/"active.json")
results = []
semantic = []
evidence_names = {
    "frame":"terminal-evidence-frame.bin",
    "console":"terminal-evidence-console.bin",
    "tool":"terminal-evidence-tool.bin",
    "windowBinding":"terminal-evidence-windowbinding.bin",
}
ui_names = {"frame":"ui-terminal-frame.bin","console":"ui-terminal-console.bin",
            "tool":"ui-terminal-tool.bin","windowBinding":"ui-terminal-window.bin"}
for row in rows:
    operation = row["operation"]
    folder = runtime/"native-api-probe-operations"/operation
    accounting = json.loads(read(folder/"postexit-accounting.json"))
    archive = Path(accounting["permanentArchive"]["path"])
    require(archive.parent==runtime.parent/"dsg-shared-r4-permanent-v3"/f"api-probe-{operation}"
            and archive.name=="operation-prefinal.zip","CAPSULE_SCOPE")
    capsule = read(archive,row["permanentCapsuleSha256"])
    names = ["probe-receipt.json","captured-receipt.bin","terminal-observation.bin","claim.json","entry.js",
             *evidence_names.values(),*ui_names.values()]
    data = {n: read(folder/n) for n in names}
    with zipfile.ZipFile(BytesIO(capsule)) as package:
        for name,raw in data.items():
            entry = "operation/"+name
            require(package.namelist().count(entry)==1 and package.read(entry)==raw, "SEALED_COPY:"+name)
    require(data["probe-receipt.json"]==data["captured-receipt.bin"],"CAPTURE_BYTES")
    claim=json.loads(data["claim.json"])
    terminal=json.loads(data["terminal-observation.bin"])
    receipt=json.loads(data["probe-receipt.json"])
    scope=receipt["binding"]
    require(scope["operationRef"]==operation and terminal["context"]["scope"]==scope
            and claim["binding"]==scope and accounting["binding"]==scope,"SCOPE_LINKS")
    require(terminal["context"]["entrySha256"]==digest(data["entry.js"])
            and terminal["context"]["reservation"]==row["reservation"],"ENTRY_AND_RESERVATION_LINK")
    require(terminal["protocol"]=="DSG_CAL_API_OWNED_TERMINAL_UI_V1"
            and terminal["origin"]=="ACTUAL_CUA_TOOL_EVIDENCE" and terminal["engineIdle"] is True
            and terminal["probeState"]==receipt["state"]=="PROBE_PASSED"
            and terminal["imagesOpen"]==terminal["unsavedDocumentsOpen"]==terminal["activeDialogs"]==0,
            "TERMINAL_SCOPE")
    require(set(terminal["evidence"])==set(evidence_names),"UI_EVIDENCE_SET")
    for kind,name in evidence_names.items():
        evidence=terminal["evidence"][kind]
        require(Path(evidence["path"]).name == ui_names[kind] and data[name] == data[ui_names[kind]]
                and digest(data[name]) == evidence["sha256"],
                "EVIDENCE_DIGEST:"+kind)
    release=json.loads(read(state/f"{row['reservation']}-released.json",row["canonicalHistoricalReleaseSha256"]))
    require(release["reservation"]==row["reservation"] and release["operation"]==operation
            and release["parentExitCode"]==0,"R4_RELEASE_LINK")

    detail=receipt["probe"]
    flags=("realAstronomicalPixelsRead","sourceIdentityAuthenticated","nativeAdmissionGranted",
           "physicalGainQualified","readNoiseQualified")
    require(receipt["runtime"]==dict(major=1,minor=9,release=6,build=1719)
            and receipt["sha256KnownAnswerPassed"] is True and receipt["hashCallbacks"]==5
            and receipt["error"] is None
            and detail["state"]=="PASS_SYNTHETIC_API_CONTRACT_ONLY"
            and detail["samplesPerInput"]==4 and detail["hashCallbacks"]==4
            and detail["forgedViewRejectedBeforeHash"] is True
            and detail["readOnlyTypedArrayGettersUsed"] is True,"PROBE_CONTRACT")
    require(all(x[k] is False for x in (receipt,detail) for k in flags)
            and all(x["qualifiedControls"]==0 and x["fullPhysicalVariance"] is None
                    and x["significance"] is None and x["scientificValidation"]=="NOT_VALIDATED"
                    for x in (receipt,detail))
            and accounting["scientificAcceptance"] is False
            and claim["nativeAdmissionGranted"] is False,"SCIENTIFIC_BOUNDARY")
    continuation=dict(receipt)
    continuation.pop("binding")
    semantic.append(continuation)
    results.append(dict(receiptSha256=digest(data["probe-receipt.json"]),
                        terminalSha256=digest(data["terminal-observation.bin"]),
                        entrySha256=digest(data["entry.js"]),verifiedCapsuleMembers=len(names),
                        verifiedUiEvidence=len(evidence_names),
                        verifiedHistoricalRelease=True,parentExitCode=0,samplesPerInput=4))
require(semantic[0]==semantic[1] and results[0]["entrySha256"]!=results[1]["entrySha256"],
        "CROSS_RUN_CONTRACT")
require(active==read(state/"active.json"),"ACTIVE_CHANGED")
with (output/"riscontro.json").open("x", encoding="utf-8", newline="\n") as out:
    json.dump(dict(schema="BKL051_APIOP_R4_SCIENTIFIC_BOUNDARY_READBACK_V1",historicalEvidenceSha256=INDEX_PIN,
                   runtime=semantic[0]["runtime"],runs=results,
                   sameSemanticsAfterRemovingBinding=True,distinctEntries=True,
                   historicalProbeSamplesPerInput=4,astronomicalPixelsRead=False,
                   scienceAdmissionAttested=False,fullPhysicalVariance=None,significance=None,
                   qualifiedControls=0,canonicalActiveUnchanged=True,
                   newNativeRuns=0,scientificClosures=0),out,indent=2,allow_nan=False)
    out.write("\n")