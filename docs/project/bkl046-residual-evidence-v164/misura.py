"""Separate precision at final storage from upstream error in the saved witnesses."""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import sys

BASE_BITS = 24
BITS = (24, 25, 26, 27, 28, 29, 30, 32, 40, 53)
A = "primary2048-all580-native-pair-lattice-bounds-h-v1/report.json"
B = "primary2048-all580-input-and-final-rounding-hypotheses-h-v1/report.json"
C = "primary2048-all580-raw-encoded-geometry-sensitivity-h-v1/report.json"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def by_witness(rows):
    result = {(r["caseId"],r["endpointId"],r["globalField"]): r for r in rows}
    require(len(result) == len(rows) == 580, "complete witness set")
    return result


def binade(value):
    require(value > 0, "positive sample")
    exponent = value.numerator.bit_length() - value.denominator.bit_length()
    return exponent if F(2)**exponent <= value else exponent - 1


def quantize(value, bits):
    exponent = binade(value)
    require(-126 <= exponent < 127, "normal finite sample")
    step = F(2)**(exponent-bits+1)
    return round(value/step)*step, step


def interval(ref, step):
    tolerance = abs(ref)/20
    return -((tolerance-ref)//step), (ref+tolerance)//step


def self_check():
    require(quantize(F(1)+F(1,2**24),24)[0] == 1,"even lower tie")
    require(quantize(F(1)+F(3,2**24),24)[0] == F(1)+F(1,2**22),"even upper tie")
    require(quantize(F(1)-F(1,2**25),24)[0] == 1,"binade crossing tie")
    require(interval(F(-11,2),F(1)) == (-5,-6),"negative empty interval")


def audit(records):
    lattice, rounding, geometry = map(lambda x:by_witness(x["comparisons"]), records)
    require(lattice.keys() == rounding.keys() == geometry.keys(), "identity join")
    counts = {}
    for subset in ("all580", "impossibleWith24Bits"):
        counts[subset] = dict(size=0, minimumExtraGridBits=Counter(),
                             binary53GridAvailable=0, originalEncodedGeometryPasses=0,
                             upstream=Counter(), byModel={})
    for key, l in sorted(lattice.items()):
        r,g = rounding[key],geometry[key]
        ref = F(l["referenceExact"])
        native = F(l["nativeCompensatedExact"])
        require(ref != 0 and abs(native-ref)*20 > abs(ref) and
                ref == F(r["frozenNominalReferenceExact"]) == F(g["nominalReferenceExact"]) and
                native == F(r["actualNativePairExact"]) == F(g["nativeCompensatedExact"]),
                "same failed native comparison and frozen original reference")
        tolerance = abs(ref)/20
        step = F(l["gridSpacingExact"])
        require(l["admissibleIntegerIndices"] == list(interval(ref,step)),
                "observed-exponent grid interval")
        require(all(s["sign"]==0 and F(s["spacing"])==step and
                    abs(F(s["value"]))<1 for s in l["decodedNativeSamples"]) and
                len(l["decodedNativeSamples"]) == 2 and F(l["compensationExact"]) == 0,
                "positive normalized pair")
        extras = 0
        while True:
            lo,hi = interval(ref,step/2**extras)
            # The original two samples have the same observed exponent. Extra
            # significand bits give a bounded integer code difference at that exponent.
            span = (1 << (BASE_BITS+extras-1))-1
            if max(lo,-span) <= min(hi,span):
                break
            extras += 1
            require(extras <= 32, "grid search exceeds protocol")
        keys = ["all580"] + (["impossibleWith24Bits"] if extras else [])
        ge_pass = abs(F(g["encodedHypothesisReferenceExact"])-ref) <= tolerance
        for subset in keys:
            agg = counts[subset]
            agg["size"] += 1
            agg["minimumExtraGridBits"][str(extras)] += 1
            agg["binary53GridAvailable"] += extras <= 53-BASE_BITS
            agg["originalEncodedGeometryPasses"] += ge_pass
        model_flags = {}
        for m in r["models"]:
            name = m["model"]
            require(name in ("nominal_geometry","encoded_geometry") and name not in model_flags,
                    "two fixed model identities")
            a,b = sorted(m["outputs"],key=lambda o:F(o["factor"]),reverse=True)
            require((F(a["factor"]),F(b["factor"])) == (1,-1), "fixed signed selector")
            ap,bp = (F(o["idealOutputExact"]) for o in (a,b))
            ideal = ap-bp
            require(ideal == F(m["idealReadConvertedPairExact"]), "exact pre-store value")
            require(F(a["actualNativeOutputExact"])-F(b["actualNativeOutputExact"]) == native,
                    "observed output pair")
            reconstructed = [quantize(v,BASE_BITS)[0] for v in (ap,bp)]
            require(reconstructed == [F(a["roundedOutputExact"]),F(b["roundedOutputExact"])]
                    and reconstructed[0]-reconstructed[1] == F(m["finalRoundedPairExact"]),
                    "independent baseline rounding reproduction")
            exact_pass = abs(ideal-ref) <= tolerance
            model_flags[name] = exact_pass
            for subset in keys:
                agg = counts[subset]["byModel"].setdefault(name,{
                    "beforeFinalRoundingPasses":0,
                    "beforeFinalRoundingFailures":0,
                    "passBySignificandBits":Counter(),
                    "binary53CertifiedStablePass":0,
                    "binary53CertifiedStableFailure":0,
                    "roundedBitsPassButExactFails":Counter(),
                    "exactPassButRoundedBitsFail":Counter()})
                agg["beforeFinalRoundingPasses"] += exact_pass
                agg["beforeFinalRoundingFailures"] += not exact_pass
                for bits in BITS:
                    (qa,step_a),(qb,step_b) = [quantize(v,bits) for v in (ap,bp)]
                    passes = abs(qa-qb-ref) <= tolerance
                    agg["passBySignificandBits"][str(bits)] += passes
                    agg["roundedBitsPassButExactFails"][str(bits)] += passes and not exact_pass
                    agg["exactPassButRoundedBitsFail"][str(bits)] += exact_pass and not passes
                    if bits == 53:
                        bound = (step_a+step_b)/2
                        agg["binary53CertifiedStablePass"] += abs(ideal-ref)+bound <= tolerance
                        agg["binary53CertifiedStableFailure"] += abs(ideal-ref)-bound > tolerance
        require(len(model_flags)==2,"both exact models")
        name = ("bothPass" if all(model_flags.values()) else "bothFail" if not any(model_flags.values())
                else "onlyNominalPasses" if model_flags["nominal_geometry"] else "onlyEncodedPasses")
        for subset in keys:
            counts[subset]["upstream"][name] += 1
    require(counts["all580"]["size"] == 580 and counts["impossibleWith24Bits"]["size"] == 173,
            "known cohort partition")
    for name,v in rounding_summary(records[1]).items():
        modeled = counts["all580"]["byModel"][name]
        require(modeled["passBySignificandBits"]["24"] == v,"original count at binary32")
    return counts


def rounding_summary(report):
    return {k:v["withinOwner5AgainstFrozenReference"] for k,v in report["summaries"].items()}


def main():
    work,out = map(Path,sys.argv[1:])
    proto = Path(__file__).with_name("protocollo.json").read_bytes()
    inputs = json.loads(proto)["sourcePins"]
    self_check()
    reports = []
    for name in (A,B,C):
        raw = (work/name).read_bytes()
        require(sha256(raw).hexdigest() == inputs[name],"archived source hash")
        reports.append(json.loads(raw))
    summary = dict(schema="BKL046_POSTHOC_PRECISION_REQUIREMENTS_V1",
                   protocolSha256=sha256(proto).hexdigest(), cohorts=audit(reports),
                   originalFailuresPreserved=580, nativeExecutions=0, scientificClosures=0)
    body = json.dumps(summary,sort_keys=True,indent=2)+"\n"
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        stream.write(body)
    print(body,end="")


if __name__ == "__main__":
    main()
