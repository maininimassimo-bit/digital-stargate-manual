"""Freeze a small read-only selection for diagnosing Primary2048 precision."""
from collections import Counter, defaultdict
from fractions import Fraction as F
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

PLAN = "primary2048-bank-plans-h-v1/bank-00-protocol.json"
ROUND = "primary2048-all580-input-and-final-rounding-hypotheses-h-v1/report.json"
LATTICE = "primary2048-all580-native-pair-lattice-bounds-h-v1/report.json"
SOURCE = "full-noise-reblocked-source2048-h-v1/manifest.json"


def require(ok, context):
    if not ok:
        raise ValueError(context)


def raw_pin(path, digest):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == digest, "hash mismatch: " + path.name)
    return data


def stream_pin(path, digest):
    with path.open("rb") as stream:
        require(file_digest(stream,"sha256").hexdigest() == digest, "file drift: " + path.name)


def witness_key(r):
    return r["caseId"],r["endpointId"],r["globalField"]


def choose(ranges):
    picked = {}
    for key,items in sorted(ranges.items()):
        ordered = sorted(items,key=lambda r:(F(r["closestRelativeMargin"]),witness_key(r)))
        furthest = min(items,key=lambda r:(-F(r["closestRelativeMargin"]),witness_key(r)))
        for label,item in (("nearest",ordered[0]),("furthest",furthest)):
            identity = witness_key(item)
            if identity not in picked:
                picked[identity] = dict(item,selection=[])
            picked[identity]["selection"].append(label)
    return [value for _,value in sorted(picked.items())]


def select(plans, grid, rounding):
    cases = {c["id"]:c for c in plans["cases"]}
    require(len(cases) == 260 and F(plans["ownerRelativeToleranceExact"]) == F(1,20)
            and F(plans["numericalAbsoluteToleranceExact"]) == F(1,10**6),"original scope and tolerances")
    g = {witness_key(r):r for r in grid["comparisons"]}
    r = {witness_key(r):r for r in rounding["comparisons"]}
    require(len(g)==len(r)==580 and g.keys()==r.keys(), "frozen original scope")
    ranges = defaultdict(list)
    for ident, row in sorted(g.items()):
        case_id, endpoint_id, tile = ident
        original = F(row["referenceExact"])
        observed = F(row["nativeCompensatedExact"])
        require(original and abs(observed-original) > abs(original)/20,"historical relative failure")
        step = F(row["gridSpacingExact"])
        lo = -((abs(original)/20-original)//step)
        hi = (original+abs(original)/20)//step
        require(row["admissibleIntegerIndices"] == [lo,hi],"grid")
        if lo<=hi:
            continue
        joined = r[ident]
        require(F(joined["frozenNominalReferenceExact"]) == original and
                F(joined["actualNativePairExact"]) == observed,"exact comparison join")
        comparisons = {}
        for m in joined["models"]:
            ideal = F(m["idealReadConvertedPairExact"])
            relative = abs((ideal-original)/original)
            comparisons[m["model"]] = dict(relative=str(relative), passes=relative<=F(1,20),
                exactIdeal=str(ideal), selectors=[p["selector"] for p in m["outputs"]],
                idealScalars=[p["idealOutputExact"] for p in m["outputs"]])
        nominal,encoded = (comparisons[m]["passes"] for m in ("nominal_geometry","encoded_geometry"))
        cohort = "bothPass" if nominal and encoded else "bothFail" if not nominal and not encoded else "geometrySensitive"
        scale = cases[case_id]["nativeParameterPacket"]["scale"]
        require(type(scale) is int and scale in (1,2),"frozen output scale")
        margin = min(abs(F(model["relative"])-F(1,20)) for model in comparisons.values())
        require(tile in range(65536),"tile range")
        ranges[cohort,scale].append(dict(caseId=case_id,endpointId=endpoint_id,globalField=tile,
            scale=scale,cohort=cohort,closestRelativeMargin=str(margin),originalReferenceExact=str(original),
            savedNativeExact=str(observed),samples=row["decodedNativeSamples"],models=comparisons))
    totals = Counter(item["cohort"] for group in ranges.values() for item in group)
    require(totals == {"bothPass":88,"bothFail":84,"geometrySensitive":1},"reconcile v164")
    rows = choose(ranges)
    require({(w["cohort"],w["scale"]) for w in rows}==ranges.keys(),"every occupied stratum")
    require(sum(w["cohort"]=="geometrySensitive" for w in rows)==1,"single sensitivity witness")
    return cases, ranges, rows


def bind_inputs(work, plans, cases, source, chosen):
    by_digest = defaultdict(list)
    for name,pin in plans["sourcePins"].items():
        by_digest[pin].append(name)
    bank_rows = [r for r in source["records"] if r["bankId"] == "bank-00"]
    require(len(bank_rows) == 28, "original source bank cardinality")
    originals = {}
    for r in bank_rows:
        key = (r["working"]["sha256"],r["exposure"])
        stored = originals.setdefault(key,r)
        require(all(stored[role] == r[role] for role in ("original","working","predictedFloat32")),
                "logical alias changes the source bytes")
    inputs = {}
    descriptors = []
    roles = Counter()
    for name in sorted({w["caseId"] for w in chosen}):
        case = cases[name]
        packet = case["nativeParameterPacket"]
        packet_file = case["packetSourceFile"]
        packet_pin = case["nativeParameterPacketSha256"]
        require(plans["sourcePins"].get(packet_file) == packet_pin and
                json.loads(raw_pin(work/packet_file,packet_pin)) == packet,
                "original packet bytes and parameters")

        require(len(packet["inputData"]) == len(case["sidecarSha256s"]) ==
                len(case["workingSourceSha256s"]) == 4, "four exposures")
        materials = []
        for number, (entry,xdrz,source_hash) in enumerate(zip(packet["inputData"],case["sidecarSha256s"],
                                                            case["workingSourceSha256s"],strict=True)):
            require(entry[0] is True and entry[2] == "" and Path(entry[1]).name == xdrz+".xdrz",
                    "original enabled sidecar")
            candidates = [x for x in by_digest[xdrz] if x.endswith("/"+xdrz+".xdrz")]
            require(len(candidates)==1, "sidecar pin")
            item = originals[source_hash,number]
            require(item["exposure"] == number,"frozen source exposure order")
            material = {"sidecar":{"file":candidates[0],"sha256":xdrz}}
            for role in ("original","working","predictedFloat32"):
                info = item[role]
                require(plans["sourcePins"].get(info["file"]) == info["sha256"],"plan source pin")
                material[role] = info
            for role,info in material.items():
                leaf = info["file"]
                if leaf not in inputs:
                    require((work/leaf).resolve().is_relative_to(work.resolve()),"source path")
                    inputs[leaf] = info["sha256"]
                    roles[role] += 1
            materials.append(material)
        descriptors.append(dict(caseId=name, historicalPacketSource=case["packetSourceFile"],
            historicalPacketSha256=case["nativeParameterPacketSha256"],
            scale=packet["scale"], sources=materials))
    for name,pin in sorted(inputs.items()):
        stream_pin(work/name,pin)
    return descriptors, dict(roles)


def write(path, value):
    data = (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
    with path.open("xb") as stream:
        stream.write(data)
    return sha256(data).hexdigest()


def main():
    work,output = map(Path,sys.argv[1:])
    req = Path(__file__).with_name("protocollo.json").read_bytes()
    protocol = json.loads(req)
    plan,grid,rounding,source = [json.loads(raw_pin(work/n,protocol["sourcePins"][n]))
                                 for n in (PLAN,LATTICE,ROUND,SOURCE)]
    cases,ranges,chosen = select(plan,grid,rounding)
    descriptors,roles = bind_inputs(work,plan,cases,source,chosen)
    strata = {f"{cohort}/scale{scale}":len(items) for (cohort,scale),items in sorted(ranges.items())}
    chosen_strata=Counter(f"{w['cohort']}/scale{w['scale']}" for w in chosen)
    common = dict(protocolSha256=sha256(req).hexdigest(), initialWitnesses=580,
                  precisionLimitedWitnesses=173, newNativeExecutions=0,scientificClosures=0,
                  exactReviewPending=True,admissionRequested=False,executionAuthorized=False)
    local=dict(schema="BKL046_PRECISION_DIAGNOSTIC_FROZEN_SELECTION_V1",
               strata=strata,witnesses=chosen,caseDescriptors=descriptors,
               factorial=protocol["factorial"], NativePlan=False, **common)
    pin = write(output/"selezione-locale.json",local)
    result = dict(schema="BKL046_PRECISION_DIAGNOSTIC_SELECTION_READBACK_V1",
                  availableStrata=strata, chosenStrata=dict(chosen_strata),
                  selectedWitnesses=len(chosen),matchedNativeCases=len(descriptors),
                  distinctInputsRehashedByRole=roles, provenanceSHA256=pin,
                  runtimeModesQualified=False, **common)
    write(output/"riepilogo.json",result)
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":
    main()
