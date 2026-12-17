"""Read archived Drizzle planes with the process and R4 identity chain attached."""
from copy import deepcopy
from datetime import datetime
from hashlib import sha256
import json
from math import copysign, isfinite
from pathlib import Path
from struct import Struct
import sys

N="reversible-pedestal-native-001-h-v1/"
D="reversible-pedestal-dispatch-001-h-v1/"
F32=Struct("<f")
MARKER=Struct("<5d")


def require(ok,label):
    if not ok:
        raise ValueError(label)


def hash_bytes(data):
    return sha256(data).hexdigest()


def pinned(root, rel, digest):
    path=root/rel
    require(path.resolve().is_relative_to(root.resolve()) and path.is_file(),"pinned path")
    data=path.read_bytes()
    require(hash_bytes(data)==digest, "pinned bytes changed: "+rel)
    return data


def same_fields(left,right,fields,label):
    require(all(left[field]==right[field] for field in fields),label)


def custody(j, pins):
    p=j[N+"common-parent-binding.json"]
    binding=j[N+"dispatch-common-binding.json"]
    child=j[N+"native-process.json"]
    end=j[N+"native-exit.json"]
    before=j[N+"receipt-before-normal-close.json"]
    terminal=j[N+"host-terminal.json"]
    owner=j[D+"operator-terminal.json"]
    custodian=j[D+"common-custodian-process.json"]
    exited=j[D+"common-custodian-exit.json"]
    released=j["evidence/common-reservation-released.json"]
    receipt=j[N+"receipt.json"]
    analysis=j["reversible-pedestal-native-analysis-h-v1/report.json"]

    require(p["status"]=="ORIGINAL_BKL046_PARENT_OBSERVED_UNDER_REVIEWED_COMMON_CLI_CUSTODIAN"
            and binding["status"]=="NATIVE_COMMON_PARENT_AND_ACTIVE_RESERVATION_BYTES_VERIFIED",
            "historical parent binding")
    same_fields(p,binding,("reservation","operation","manifestSha256"),"dispatch binding keys")
    require(binding["nativeMetadataSha256"]==pins[N+"native-process.json"] and
            binding["parentBindingSha256"]==child["commonBindingRecordSha256"]==
            pins[N+"common-parent-binding.json"],"native identity record link")
    require(binding["nativeProcessId"]==child["pid"] and
            binding["parentProcessId"]==child["parentPid"]==p["parentIdentity"]["ProcessId"] and
            binding["coordinatorProcessId"]==p["parentIdentity"]["ParentProcessId"]==
            p["coordinatorIdentity"]["ProcessId"]==custodian["pid"],"original PID/parent/coordinator")
    require(0 < custodian["creationFiletime"]==p["coordinatorIdentity"]["creationFiletime"]
            < p["parentIdentity"]["creationFiletime"] < child["creationFiletime"],"three distinct creation times")
    require(len({child["pid"],child["parentPid"],custodian["pid"]})==3,"three distinct processes")
    same_fields(custodian,exited,("pid","creationFiletime","role"),"custodian exit identity")
    require(exited["exitCode"]==0 and custodian["role"]=="COMMON_CUSTODIAN_NOT_NATIVE_OR_ORIGINAL_PARENT",
            "custodian exit scope")
    for item in (end,before):
        same_fields(child,item,("pid","parentPid","creationFiletime","commonBindingRecordSha256"),
                    "original native process and creation time")
        require(item["receiptSha256"]==pins[N+"receipt.json"],"native output receipt pin")
    require(end["exitCode"]==terminal["nativeExitCode"]==0 and
            before["markerSha256"]==pins[N+"terminal-ready.json"] and
            before["status"]=="AWAIT_SUPPORTED_UI_REVIEW_AND_NORMAL_CLOSE" and
            before["imagesAfter"]==before["ownedViewsRetained"]==0,"native exit and pre-close pin")
    require(owner["status"]=="ORIGINAL_PARENT_ZERO_EXIT_OWNED_NATIVE_CLOSE_AND_COMMON_RELEASE_RECONCILED" and
            owner["commonReleaseSha256"]==pins["evidence/common-reservation-released.json"],
            "specific release hash")
    same_fields(released,p,("reservation","operation"),"specific release identity")
    require(released["protocol"]=="DSG_PI_SERIAL_V1" and released["milestone"]=="BKL-046"
            and released["coordinatorPid"]==custodian["pid"] and released["parentExitCode"]==0
            and datetime.fromisoformat(released["releasedUTC"])>datetime.fromisoformat(released["startedUTC"]),
            "release scope and time")
    require(terminal["commonReservation"]==owner["reservation"]==p["reservation"] and
            analysis["nativeReceiptSha256"]==owner["nativeReceiptSha256"]==pins[N+"receipt.json"] and
            owner["analysisReportSha256"]==terminal["analysisReportSha256"]==
            pins["reversible-pedestal-native-analysis-h-v1/report.json"],"terminal handoff and analysis pin")
    for leaf,wanted,status in (
        ("loaded-imageintegration-module-before-dispatch.json","ImageIntegration-pxm.dll",
         "LOADED_MODULE_PATH_OBSERVED_AND_ON_DISK_HASH_MATCHED"),
        ("loaded-xisf-module-before-dispatch.json","XISF-pxm.dll",
         "LOADED_XISF_MODULE_PATH_OBSERVED_AND_DISK_HASH_MATCHED"),
    ):
        module=j[N+leaf]
        require(module["status"]==status and module["loadedModule"]["ModuleName"]==wanted
                and module["identity"]==child,"loaded module identity")
    found=[case["id"] for case in receipt["cases"]]
    require(found==terminal["completedCaseIds"]==owner["completedCaseIds"]==analysis["completedCaseIds"]
            and len(set(found))==receipt["casesObserved"]==4 and receipt["casesFailed"]==0
            and receipt["scientificClosures"]==owner["scientificClosures"]==analysis["scientificClosures"]==0,
            "no dropped cases or scientific promotion")
    return receipt,analysis


def read_plane(root, case, snapshot, role, index):
    row=snapshot["channelFiles"][index]
    leaf=f"{case}-{role}-c{index}.bin"
    require(row["file"]==leaf and row["channel"]==index,"channel identity")
    data=pinned(root,N+leaf,row["sha256"])
    require(len(data)==row["bytes"]==snapshot["planeBytes"]==
            snapshot["width"]*snapshot["height"]*F32.size,"raw plane length")
    values=[x for x, in F32.iter_unpack(data)]
    require(all(isfinite(x) and 0<=x and (role=="weight" or x<=1) for x in values),
            "raw samples and range")
    return {"sha256":row["sha256"],"bytes":len(data)},values


def adapt(root, receipt, analysis):
    output=[]
    for case in receipt["cases"]:
        name=case["id"]
        descriptor=json.loads(pinned(root,N+f"case-{name}.json",analysis["nativeFilePins"][f"case-{name}.json"]))
        require(case==descriptor and case["returnValue"] is True and case["executeGlobalAttempted"] is True,
                "raw output must belong to frozen case")
        roles={r["role"]:r for r in case["outputs"]}
        require(len(roles)==len(case["outputs"])==2 and set(roles)=={"integration","weight"},
                "paired snapshots")
        normalized={}
        all_values={}
        for role,item in sorted(roles.items()):
            snap=item["snapshot"]
            require(item["id"]=={"integration":"drizzle_integration","weight":"drizzle_weights"}[role] and
                    snap["width"]==snap["height"]==16 and snap["channels"] in (1,3)
                    and snap["bitsPerSample"]==32 and snap["isReal"] is True and
                    len(snap["channelFiles"])==snap["channels"],"native plane metadata")
            normalized[role]=[]
            all_values[role]=[]
            for c in range(snap["channels"]):
                pin,values=read_plane(root,name,snap,role,c)
                normalized[role].append(pin)
                all_values[role].append(values)
        marker=case["nativeRangeScalars"]
        require(marker["file"]==name+"-range64.bin","range receipt identity")
        data=pinned(root,N+marker["file"],marker["sha256"])
        require(len(data)==marker["bytes"]==MARKER.size,"range sentinel width")
        one,zero,eighth,low,high=MARKER.unpack(data)
        require(one==1 and zero==0 and copysign(1,zero)==-1 and eighth==0.125,"ordered little-endian sentinels")
        supported=[]
        for integ,weight in zip(all_values["integration"],all_values["weight"],strict=True):
            supported.extend(v for v,w in zip(integ,weight,strict=True) if w>0)
        require(supported and 0<low<=high<1 and (min(supported),max(supported))==(low,high),"range vs supported planes")
        output.append(dict(caseId=name,planePins=normalized,channels=len(normalized["integration"]),
                           populatedSamples=len(supported),rangePin=marker["sha256"]))
    return output


def negative_checks(obj,pins):
    scenarios={
        "recycled-native-pid": (N+"native-exit.json","creationFiletime",1),
        "changed-parent": (N+"native-process.json","parentPid",1),
        "changed-reservation": ("evidence/common-reservation-released.json","reservation","foreign"),
        "unbound-release": (D+"operator-terminal.json","commonReleaseSha256","0"*64),
        "changed-terminal": (N+"native-exit.json","receiptSha256","0"*64),
        "failed-parent": ("evidence/common-reservation-released.json","parentExitCode",1),
    }
    failures={}
    for name,(record,key,new) in scenarios.items():
        modified=deepcopy(obj)
        modified[record][key]=new
        try:
            custody(modified,pins)
        except ValueError as failure:
            failures[name]=str(failure)
        else:
            raise RuntimeError("false acceptance: "+name)
    return failures


def main():
    root,dest=map(Path,sys.argv[1:])
    protocol=Path(__file__).with_name("protocollo.json").read_bytes()
    config=json.loads(protocol)
    pins=config["archivedPins"]
    obj={rel:json.loads(pinned(root,rel,pin)) for rel,pin in pins.items()}
    receipt,analysis=custody(obj,pins)
    result=adapt(root,receipt,analysis)
    require(len(result)==4 and sum(2*r["channels"] for r in result)==16,"plane counts")
    negatives=negative_checks(obj,pins)
    summary=dict(schema="BKL046_DRIZZLE_ARCHIVED_CAPTURE_CUSTODY_ADAPTER_V1",
                 protocolSha256=hash_bytes(protocol),checkedHistoricalRecords=len(pins),
                 rawPlanesVerified=16, rangeMarkersVerified=4, archivedBuild=receipt["build"],
                 caseBindingsSha256=hash_bytes(json.dumps(result,sort_keys=True).encode()),
                 negativeTests=negatives, archivedReservationAndOriginalChildChainVerified=True,
                 nativeCenteredFixtureObserved=False, newNativeExecutions=0,scientificClosures=0,
                 admissionRequested=False)
    with dest.open("x",encoding="utf-8",newline="\n") as stream:
        stream.write(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    main()
