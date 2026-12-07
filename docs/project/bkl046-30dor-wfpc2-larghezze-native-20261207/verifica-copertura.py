"""Replace the zero-width WFPC2 proxy only at the measured center."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

runtime, scipy, archive, output = map(Path, sys.argv[1:])
root = Path(__file__).parent
bank = root.parent/"BKL046-30Dor-Supporto-Kernel-Larghezze-20261207"
pins = {
    "localCoreResult": "7be3eeca6751346904ea4885516e903b56452b83ad7f8c36479ec00717cc9c31",
    "proxyProgram": "461752ee845ddb5767dde73db256cfb2058d2547ded2c45f76c1337732ce9048",
    "proxyResult": "32697ba07fab990c329cb56ea26e8080949a980295c637ff9d1b3dd39c911834",
}


def pinned(path, key):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=pins[key]:
        raise ValueError(f"{key} digest differs")
    return raw


observed = json.loads(pinned(root/"riscontro.json","localCoreResult"))
baseline = json.loads(pinned(bank/"riscontro.json","proxyResult"))
source = pinned(bank/"verifica.py","proxyProgram").decode("utf-8-sig")
verified = observed["jointWfpc2SupportChipCountsAt224288"]
prior_wfpc = {key:by["1"]["modes"]["GaiaProperMotion"]["localWidthsArcsec"]
              for key,by in observed["byVisitChip"].items()}
if not all(set(row)=={"1"} for count in verified.values() for row in count.values()):
    raise ValueError("Additional chip contributes to the aperture")
if prior_wfpc.keys()!=verified.keys() or not all(by["1"]["modes"]["GaiaProperMotion"]["acceptedWithin30Arcsec"]>=3
                                               for by in observed["byVisitChip"].values()):
    raise ValueError("Local PSF sample differs")


def replace_once(text,before,after):
    if text.count(before)!=1:
        raise ValueError("Frozen proxy layout differs")
    return text.replace(before,after)


source = replace_once(source,'    observed_first = sorted(set(first)&by_image.keys())',
    '    if patch["musePixel"] != [224,288]:\n        return\n    observed_first = sorted(set(first)&by_image.keys())')
source = replace_once(source,'        target = max(widths.values(),default=0.)',
    '        if percentile:\n            stat = "median" if percentile==.5 else "p90"\n'
    '            widths.update({name:local_core[name][stat] for name in pc})\n'
    '        target = max(widths.values(),default=0.)')
source = replace_once(source,'len(rows) != 1152','len(rows) != 192')
saved = sys.argv
with TemporaryDirectory(dir=root,prefix="local-widths-") as work:
    temporary = Path(work)/"recomputed.json"
    scope = {"__file__":str(bank/"verifica.py"),"local_core":prior_wfpc}
    try:
        sys.argv = [str(bank/"verifica.py"),str(runtime),str(scipy),str(archive),str(temporary)]
        exec(compile(source,scope["__file__"],"exec"),scope)
    finally:
        sys.argv = saved
    fresh = json.loads(temporary.read_bytes())


def index(report):
    return {(r["scenario"],r["radius"],*r["wfc3"]):r for r in report["rows"]
            if r["center"]==[224,288] and r["subset"]=="WFPC2WFC3DeMCELS"}


first,second = index(baseline),index(fresh)
if set(first)!=set(second) or len(second)!=96:
    raise ValueError("Local proxy pair set differs")
rows = []
for key, new in second.items():
    old = first[key]
    if key[0]=="unsmoothed" and new!=old:
        raise ValueError("Unsmoothed exact control differs")
    rows.append(dict(scenario=key[0], radius=key[1], wfc3=list(key[2:]),
              previous=old["supportFractions"], measuredWidth=new["supportFractions"],
              previousAccepted=old["passes"], measuredWidthAccepted=new["passes"]))
result = dict(schema="BKL046_30DOR_WFPC2_LOCAL_WIDTH_SUPPORT_RESULT_V1", pins=pins,
              entirePreviousCommonSupportReportReplayed=fresh["entirePreviousCommonSupportReportReplayed"],
              center=[224,288], localCoreWidthsArcsec=prior_wfpc, scenarios=fresh["kernelScenarios"],rows=rows,
              psfMatchingQualified=False, nativePixInsightExecutions=0, scientificClosures=0)
with output.open("x", encoding="utf-8", newline="\n") as out:
    json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
    out.write("\n")