"""Pin the current PixInsight files and freeze the BackgroundNeutralization threshold cases."""
import argparse
from hashlib import file_digest,sha256
from html.parser import HTMLParser
import itertools
import json
from pathlib import Path
import struct

HISTORICAL = "1a2c0bc09e574dddcecc098fe34796248f02083624e6eef2d734366a84ba4ef0"
FORMER_DOC = "796ea1ca37807a3f960c098019a0c8a28b28decbc523a5b3a5ea1d10f4b60005"
INSTALLED = {
    "doc/tools/BackgroundNeutralization/BackgroundNeutralization.html":"43de08bb0d16b395d46a2d2780db9d9387181f5dcceff401f03cdb4e7809fbd0",
    "bin/PixInsight.exe":"76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943",
    "bin/ColorCalibration-pxm.dll":"5dd2aaedca08deed88117b6fa72dedc25f0c82e40165ecec4a3bba7d8703579b",
    "bin/ColorCalibration-pxm.xsgn":"8e2a2c9b3c1b568e7d138a3608ceb5de8956fc2272ff5eecfb9d6e801343e44a",
}
BOUNDS = {
    "wide": (0,1),
    "upper_above": (0,0.2509765625),
    "upper_equal": (0,0.25),
    "upper_below": (0,0.2490234375),
    "lower_below": (0.2490234375,0.5),
    "lower_equal": (0.25,0.5),
}
GRADATIONS = {"gray":(0.25,), "rgb":(0.2490234375,0.25,0.2509765625)}


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self,data):
        self.parts.append(data)


def keep(file,obj):
    data = (json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if not file.exists():
        with file.open("xb") as stream:
            stream.write(data)
    if file.read_bytes()!=data:
        raise ValueError(f"Readback differs: {file.name}")
    return sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installation",type=Path,required=True)
    parser.add_argument("--historical",type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    old = args.historical or root.parent/"BKL046-conoscenza-background-neutralization-v591/riscontro-v591.json"
    bytes_old = old.read_bytes()
    if sha256(bytes_old).hexdigest()!=HISTORICAL:
        raise ValueError("Historical result pin differs")
    prior = json.loads(bytes_old)
    if (prior["historicalBuild"]!=1706 or prior["historicalOutcomeRows"]!=40
            or prior["threshold"]["upper_equal"]["inclusiveUpperCandidateMatches"]):
        raise ValueError("Unexpected historical scope")
    facts = {}
    for filename,pin in INSTALLED.items():
        path = args.installation/filename
        with path.open("rb") as stream:
            if file_digest(stream,"sha256").hexdigest()!=pin:
                raise ValueError(f"Installed file differs: {filename}")
        facts[filename] = {"sha256":pin,"bytes":path.stat().st_size}
    doc_id = next(k for k in INSTALLED if k.endswith(".html"))
    text = Text()
    text.feed((args.installation/doc_id).read_text(encoding="utf-8-sig"))
    doc = " ".join(" ".join(text.parts).lower().split())
    lower_exclusive = "values less than or equal to this value will be rejected" in doc
    upper_inclusive = "pixels above this value will be rejected" in doc
    if not lower_exclusive or not upper_inclusive or INSTALLED[doc_id]==FORMER_DOC:
        raise ValueError("Documentary hypothesis differs")

    cases = []
    for bits,fmt,(name,limits) in itertools.product((32,64),GRADATIONS,BOUNDS.items()):
        low,high = limits
        reference = GRADATIONS[fmt]
        exact_inputs = (low,high,*reference,0.625)
        if not all(struct.unpack("f",struct.pack("f",v))[0]==v for v in exact_inputs):
            raise ValueError("Protocol uses an inexact threshold or fixture value")
        documented = [v if low<v<=high else 0 for v in reference]
        exclusive = [v if low<v<high else 0 for v in reference]
        cases.append({"id":f"{bits}-{fmt}-{name}","targetBits":bits,"referenceBits":bits,
                      "referenceConstant":reference,"targetConstantRgb":[0.625]*3,
                      "limits":limits,"documentedInclusiveUpperPrediction":documented,
                      "strictBoundsPrediction":exclusive})
    n = sum(c["documentedInclusiveUpperPrediction"]!=c["strictBoundsPrediction"] for c in cases)
    if len(cases)!=24 or n==0:
        raise ValueError("Insufficient discrimination")
    plan = {"schema":"BKL046-BN-threshold-retest-v1","historicalResultSha256":HISTORICAL,
            "historicalBuild":1706,"targetBuildToVerifyAtRuntime":1719,
            "installedPins":facts,"mode":"TargetBackground","targetBackground":0.05,
            "inputGeometryYX":[8,8],"useSeparateReferenceView":True,"useROI":False,
            "comparePerChannelTolerance":1e-7,"zeroFallbackIsDiagnosticHypothesis":True,
            "observable":"Input minus output plus actual targetBackground read back from process parameters",
            "requireRuntime":{"actualBuildMatches":True,"independentCodeReview":True,"r4Admission":True,
                              "exactInputAndParameterReadback":True,"savedPixelReadback":True,"recordAllCases":True},
            "cases":cases,"discriminatingCases":n}
    plan_sha = keep(root/"matrice-prova.json",plan)
    report = {"schema":"BKL046-BN-documentary-bridge-v1","binaryPins":facts,
              "historicDocSha256":FORMER_DOC,"currentDocSha256":INSTALLED[doc_id],
              "documentBytesIdentical":False,"documentImpliesLowerExclusive":lower_exclusive,
              "documentImpliesUpperInclusive":upper_inclusive,"historicalUpperEqualCaseCompatible":False,
              "modelComparisonCases":len(cases),"discriminatingCases":n,"caseMatrixSha256":plan_sha,
              "buildVerifiedAtRuntime":False,"admissionRequested":False,"nativeCalls":0,"scientificClosures":0}
    out = keep(root/"riscontro.json",report)
    print(json.dumps({"sha256":out,"matrix":plan_sha,"cases":len(cases),"discriminatingCases":n}))


if __name__ == "__main__":
    main()
