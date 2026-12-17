"""Evaluate normalized raw-plane records for the centered Drizzle controls."""
from fractions import Fraction as F
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from struct import Struct
import sys

SIDE = 64
PIXEL = Struct("<f")
RUN_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
HYPOTHESES = ("retained", "collapsed")


class Rejected(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Rejected(message)


def sha(data):
    return sha256(data).hexdigest()


def pin(path, digest):
    raw = path.read_bytes()
    require(sha(raw) == digest, "pinned source hash")
    return raw


def put(path, data):
    with path.open("xb") as out:
        out.write(data)


def put_json(path, value):
    put(path,(json.dumps(value,sort_keys=True,indent=2)+"\n").encode())


def raw_words(values):
    return b"".join(PIXEL.pack(float(v)) for v in values)


def file_channel(root, arm_id, role, entry):
    require(set(entry) == {"file","sha256","bytes"},"plane descriptor")
    require(entry["file"] == f"{arm_id}.{role}.f32le","plane identity")
    path = root/entry["file"]
    require(path.is_file() and not path.is_symlink() and path.resolve().parent == root.resolve(),"plane path")
    require(not getattr(path.lstat(),"st_file_attributes",0)&0x400,"plane reparse")
    raw = path.read_bytes()
    require(entry["bytes"] == len(raw) == SIDE*SIDE*PIXEL.size,"plane byte count")
    require(entry["sha256"] == sha(raw),"plane hash")
    return raw


def capture_identity(item, arm, protocol):
    require(set(item) == {"id","inputs","geometry","encoding","process","capture","planes"},"arm envelope")
    require(item["id"] == arm["id"] and RUN_ID.fullmatch(item["id"]),"arm identity")
    require(item["inputs"] == {"sourceSha256":arm["sourceSha256"],
                "offlineSidecarTemplateSha256":arm["sidecarTemplateSha256"],
                "requestedPacketSha256":sha(json.dumps(arm["requestedParameters"],sort_keys=True,
                                                  separators=(",",":")).encode())},"input binding")
    require(item["geometry"] == [SIDE,SIDE,1] and item["encoding"] == "Float32LE","plane geometry")
    require(item["process"] == "DrizzleIntegration","process identity")
    require(item["capture"] == dict(origin="fixture-simulator", pidScoped=False,
                reservationBound=False, runtimePin=protocol["runtimePin"]),"capture scope")


def values(manifest, arm, hypothesis):
    pedestal = F(1,65536)
    mode, bits, label = arm["mode"],arm["fileBits"],arm["label"]
    read = 64 if hypothesis=="retained" else 32
    key = f"file{bits}/{mode}/read{read}"
    baseline = pedestal if mode=="centered" else F(1,2)
    current = [baseline]*(SIDE*SIDE)
    for row in manifest["predictions"]:
        current[row["y"]*SIDE+row["x"]] = F(row["arms"][key][label])
    return current


def check_fixture(manifest, path):
    arms = manifest["arms"]
    require(manifest["pathsStillRelative"] and not manifest["manifestCanLaunch"],"offline source scope")
    expected = {(bits,mode,label) for bits in (32,64) for mode in ("identity","centered")
                 for label in ("a","b")}
    require(len(arms)==8 and {(r["fileBits"],r["mode"],r["label"]) for r in arms} == expected,
            "four paired arms")
    require(len({r["id"] for r in arms})==8 and all(RUN_ID.fullmatch(r["id"]) for r in arms),"unique arm ids")
    rows = manifest["predictions"]
    points = {(r["x"],r["y"]) for r in rows}
    require(len(rows)==len(points)==6 and all(2<=x<SIDE-2 and 2<=y<SIDE-2 for x,y in points),
            "six distinct interior probes")
    files = {}
    for arm in arms:
        for leaf_key,pin_key in (("sourceFile","sourceSha256"),("sidecarTemplate","sidecarTemplateSha256")):
            name=arm[leaf_key]
            require(Path(name).name==name and (path/name).resolve().parent==path.resolve(),"fixture path")
            require(files.setdefault(name,arm[pin_key])==arm[pin_key],"fixture shared pin")
    for name,digest in files.items():
        pin(path/name,digest)
    return sorted(arms,key=lambda arm:arm["id"])


def examine(root, proof, manifest, arms, protocol):
    require(set(proof) == {"schema","fixtureManifestSha256","origin","arms"},"manifest envelope")
    require(proof["schema"] == "BKL046_SIMULATED_CENTERED_READER_CAPTURE_V1" and
            proof["origin"]=="fixture-simulator","simulated capture only")
    require(proof["fixtureManifestSha256"]==protocol["fixtureManifestSha256"],"fixture binding")
    actual={r["id"]:r for r in proof["arms"]}
    require(len(actual)==len(proof["arms"])==8 and set(actual)=={r["id"] for r in arms},"arm set")
    interior = [y*SIDE+x for y in range(2,SIDE-2) for x in range(2,SIDE-2)]
    points = {r["y"]*SIDE+r["x"] for r in manifest["predictions"]}
    compatible=set(HYPOTHESES)
    failures=[]
    for arm in arms:
        ident=arm["id"]
        item=actual[ident]
        capture_identity(item,arm,protocol)
        require(set(item["planes"])=={"integration","weight"},"mandatory two planes")
        integ=file_channel(root,ident,"integration",item["planes"]["integration"])
        weight=file_channel(root,ident,"weight",item["planes"]["weight"])
        wt=[p for p, in PIXEL.iter_unpack(weight)]
        out=[p for p, in PIXEL.iter_unpack(integ)]
        require(all(math.isfinite(p) and 0<=p<=1 for p in out),"integration range or finite")
        require(all(math.isfinite(v) and v>=0 for v in wt),"weight range or finite")
        if any(wt[i]<=0 for i in interior):
            failures.append(f"{ident}/interior-support")
            continue
        wanted={h:values(manifest,arm,h) for h in HYPOTHESES}
        if any(out[i]!=wanted["retained"][i] for i in interior if i not in points):
            failures.append(f"{ident}/background-pedestal-or-geometry")
            continue
        observed={h for h in HYPOTHESES if all(out[i]==wanted[h][i] for i in points)}
        if not observed:
            failures.append(f"{ident}/probe-word-mismatch")
        compatible &= observed
    if failures or len(compatible)!=1:
        classification="INDETERMINATE"
    else:
        classification=next(iter(compatible)).upper()+"_THROUGH_OBSERVABLE"
    return dict(classification=classification, incompatibleControls=failures,
                matchedHypotheses=sorted(compatible), interiorSamplesPerArm=len(interior))


def build_case(path, manifest, arms, protocol, scenario):
    path.mkdir()
    proof=dict(schema="BKL046_SIMULATED_CENTERED_READER_CAPTURE_V1",
               origin="fixture-simulator",fixtureManifestSha256=protocol["fixtureManifestSha256"],arms=[])
    for arm in arms:
        name=arm["id"]
        h="collapsed" if scenario=="collapsed" else "retained"
        samples=values(manifest,arm,h)
        weights=[1]*len(samples)
        target=name=="centered-a-float64"
        if target and scenario=="missing-offset":
            samples=values(manifest,dict(arm,mode="identity"),h)
        if target and scenario=="shifted-probe":
            probe=manifest["predictions"][0]
            i=probe["y"]*SIDE+probe["x"]
            samples[i],samples[i+1]=samples[i+1],samples[i]
        if target and scenario=="missing-support":
            weights[16*SIDE+17]=0
        if target and scenario=="nonfinite":
            samples[16*SIDE+17]=float("nan")
        if target and scenario=="altered-positive-control":
            probe=manifest["predictions"][-1]
            samples[probe["y"]*SIDE+probe["x"]]=F(1,65536)
        planes={}
        for role,vals in (("integration",samples),("weight",weights)):
            raw=raw_words(vals)
            filename=f"{name}.{role}.f32le"
            put(path/filename,raw)
            planes[role]=dict(file=filename,sha256=sha(raw),bytes=len(raw))
        item=dict(id=name, inputs=dict(sourceSha256=arm["sourceSha256"],
                    offlineSidecarTemplateSha256=arm["sidecarTemplateSha256"],
                    requestedPacketSha256=sha(json.dumps(arm["requestedParameters"],sort_keys=True,
                                                         separators=(",",":")).encode())),
                  geometry=[SIDE,SIDE,1],encoding="Float32LE",process="DrizzleIntegration",
                  capture=dict(origin="fixture-simulator",pidScoped=False,reservationBound=False,
                               runtimePin=protocol["runtimePin"]),planes=planes)
        if target and scenario=="hash-tamper":
            planes["integration"]["sha256"]="0"*64
        if target and scenario=="wrong-format":
            item["encoding"]="Float64LE"
        if target and scenario=="path-substitution":
            planes["integration"]["file"]="../outside.f32le"
        if target and scenario=="source-substitution":
            item["inputs"]["sourceSha256"]="0"*64
        if not (target and scenario=="missing-arm"):
            proof["arms"].append(item)
    put_json(path/"capture.json",proof)
    return json.loads((path/"capture.json").read_bytes())


def main():
    source,output=map(Path,sys.argv[1:])
    raw=Path(__file__).with_name("protocollo.json").read_bytes()
    protocol=json.loads(raw)
    manifest=json.loads(pin(source/"fixture.json",protocol["fixtureManifestSha256"]))
    arms=check_fixture(manifest,source)
    results={}
    for name,expected in sorted(protocol["expectedFixtureOutcomes"].items()):
        path=output/name
        proof=build_case(path,manifest,arms,protocol,name)
        try:
            result=examine(path,proof,manifest,arms,protocol)
        except Rejected as failure:
            result=dict(classification="REJECTED",reason=str(failure))
        require(result["classification"] == expected,"unexpected synthetic outcome: "+name)
        results[name]=result
    report=dict(schema="BKL046_DRIZZLE_CENTERED_READER_CLASSIFIER_OFFLINE_V1",
                protocolSha256=sha(raw),fixtureManifestSha256=protocol["fixtureManifestSha256"],
                scenarioCount=len(results),scenarioResults=results,
                simulated=True,nativeCaptureAdapterQualified=False,nativeExecutions=0,
                scientificClosures=0,admissionRequested=False)
    put_json(output/"riepilogo.json",report)
    print(json.dumps(report,sort_keys=True))


if __name__=="__main__":
    main()
