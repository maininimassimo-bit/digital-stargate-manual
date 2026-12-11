"""Independently verify paired comparisons, source selection and upstream WCS provenance."""
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys

root, prior, deps = map(Path,sys.argv[1:])
sys.path.insert(0,str(deps))
from astropy.io import fits
raw=(root/"riepilogo.json").read_bytes()
assert raw==(root/"replay"/"riepilogo.json").read_bytes()
new=json.loads(raw)
spec_raw=(root/"protocollo.json").read_bytes()
spec=json.loads(spec_raw)
assert sha256(spec_raw).hexdigest()==new["protocolSha256"]
old_raw=(prior/"riepilogo.json").read_bytes()
assert sha256(old_raw).hexdigest()==spec["previousReport"]
old=json.loads(old_raw)
manifest_raw=(prior/"acquisition.json").read_bytes()
assert sha256(manifest_raw).hexdigest()==spec["manifest"]
headers=[]
for receipt in json.loads(manifest_raw)["acquisitions"]:
    path=prior/"source"/receipt["file"]
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==receipt["sha256"]
    with fits.open(path,memmap=True) as file:
        main=file[0].header
        result=dict(file=receipt["file"],postarg=[main["POSTARG1"],main["POSTARG2"]],lock=main["FGSLOCK"],chips={})
        for sci in (x for x in file if x.name=="SCI"):
            name=sci.header["WCSNAME"]
            assert name=="IDC_2731450pi-FIT_IMG_GAIAeDR3"
            record,=[r for r in new["projected"] if r["exposure"]==main["ROOTNAME"].lower() and r["chip"]==sci.header["CCDCHIP"]]
            raw_header,=[h.data.tobytes() for h in file if h.name=="HDRLET" and
                         h.header.get("HDRNAME")==main["ROOTNAME"].lower()+"_flt_IDC_2731450pi"]
            geometry=record["geometry"]
            assert sha256(raw_header).hexdigest()==geometry["headerletSha256"]
            with fits.open(BytesIO(raw_header),memmap=True) as hdr:
                assert hdr[0].header["WCSNAME"]==geometry["baseName"]=="IDC_2731450pi"
                target,=[e for e in hdr if e.name=="SIPWCS" and e.header["TG_EVER"]==sci.ver]
                assert target.header["TG_ENAME"]=="SCI"
            assert geometry["assignedScienceExtver"]==sci.ver and geometry["activeName"]==name
            result["chips"][sci.header["CCDCHIP"]]=geometry
        assert len(result["chips"])==2
        headers.append(result)
assert len(headers)==4
assert len(new["projected"])==8
for cell in new["projected"]:
    scan=cell["coarse"]
    assert scan["role"]=="training" and scan["trainingStars"]>=25
    wide=scan["wideScan"]
    fine=scan["fineCorrection"]
    assert max(map(abs,wide["offset"]))<spec["wideRadius"]
    threshold=spec["expandedFineRadius"] if "initialFine" in scan else spec["fineRadius"]
    assert max(map(abs,fine))<threshold
    assert scan["offset"]==[left+right for left,right in zip(wide["offset"],fine,strict=True)]
    for stage in (wide,scan):
        assert stage["score"]>=stage["unshiftedScore"] and stage["score"]>stage["runnerOutside2Pixels"]
before={(row["exposure"],row["chip"]):row for row in old["comparisons"]}
comparison=[]
methods=("peak3","fixed5","fixed7")


def stats(values):
    ordered=sorted(values)
    at=(len(ordered)-1)*.9
    idx=int(at)
    return dict(median=median(ordered),p90=ordered[idx]+(at-idx)*(ordered[idx+1]-ordered[idx]),
                aboveQuarter=sum(value>.25 for value in ordered))


for cell in new["comparisons"]:
    previous=before[cell["exposure"],cell["chip"]]
    assert len({r["sourceId"] for r in cell["rows"]})==len(cell["rows"])==cell["holdoutOverlap"]
    result=dict(exposure=cell["exposure"],chip=cell["chip"],before=previous["paired"],after=cell["paired"],
                state=cell["state"])
    if cell["state"]=="EVALUATED":
        assert previous["state"]=="EVALUATED"
        a={r["sourceId"]:r["distances"] for r in previous["rows"] if "distances" in r}
        b={r["sourceId"]:r["distances"] for r in cell["rows"] if "distances" in r}
        common=sorted(set(a)&set(b))
        assert len(a)==previous["paired"] and len(b)==cell["paired"] and len(common)>=20
        for method in methods:
            measured=stats([row[method][1] for row in b.values()])
            assert all(abs(value-cell["measures"][method]["translation"][key])<1e-12
                       for key,value in measured.items())
        result["common"]=len(common)
        result["matchedTranslation"]={method:dict(before=stats([a[s][method][1] for s in common]),
                                                  after=stats([b[s][method][1] for s in common]))
                                      for method in methods}
    else:
        assert cell["state"]==previous["state"]=="INSUFFICIENT_COMMON_PAIRS" and cell["paired"]<20
    comparison.append(result)
assert len(comparison)==6 and sum(x["state"]=="EVALUATED" for x in comparison)==2
assert new["scientificClosures"]==new["nativeExecutions"]==0
data=dict(reportSha256=sha256(raw).hexdigest(),byteIdenticalReplay=True,fitsHeaders=headers,comparison=comparison,
          upstreamGaiaFitUsedForBaseGeometry=False,scientificClosures=0)
with (root/"verifica.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(data,out,indent=2,sort_keys=True,allow_nan=False)
    out.write("\n")
for line in comparison:
    print(line["exposure"],line["chip"],line.get("common"),line.get("matchedTranslation",{}).get("fixed7"))
