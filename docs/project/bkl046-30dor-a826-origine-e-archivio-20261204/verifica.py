"""Tie ESO pipeline warnings to the science exposures appearing in each cube."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree

out, root, runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io import fits

work=Path(__file__).parent
pins={
 "riscontro-archivio.json":"75d41ad3339765f2565b2333cfbeb0cb4080573095a173f76040cd51b8a3c5b9",
 "datalink-A826.xml":"e8444d7515d87d28f3a6d21bddb81699a6c6eb56a3005c1d38bea7ab7a92822b",
 "datalink-A818.xml":"de5ab7a3ade17b8e37f1128d1f08f83d7a30c8bdad85cfbd859a13866a397c79",
 "datalink-A785.xml":"41d9b82ae45eaf312092e0248c9a933ce32c6db6ad75ff81a70a6b3a40433a47",
 "pipeline-A826.log":"c2caec4efa2dd221b70891f1b3b0bd3e234b4c96b74d2f5f64e62d29a75a1b39",
 "pipeline-A818.log":"ed3c76d28bb398a97f1376070529a12de4724b7903b9a8fdba27d5cd6676c7e4",
 "pipeline-A785.log":"e683f5be68ed109024bc328d3a2c9d76cb5c51dae0c5dc415a666d280e193c91",
}
def pinned(name):
    raw=(work/name).read_bytes()
    if sha256(raw).hexdigest()!=pins[name]:
        raise ValueError(f"Pin differs: {name}")
    return raw

archives=json.loads(pinned("riscontro-archivio.json"))
cut=root/"BKL046-30Dor-MUSE-ritagli-replica-20261203"
sources={
 "A826":root/"BKL046-30Dor-MUSE-cubo-ESO-20261203"/"ADP.2016-07-14T14-17-17.826.fits",
 "A818":cut/"A818-cutout.fits",
 "A785":cut/"A785-cutout.fits",
}
sat=re.compile(r"\[(MUSE\.[^]]+)\.rblog\].*Raw exposure \d+ \[([^]]+)\] is probably saturated in IFU (\d+) \((\d+) of (\d+) pixels\)")
report={}
for label,path in sources.items():
    expected_id="ADP.2016-07-14T14:17:17."+label[1:]
    document=ElementTree.fromstring(pinned(f"datalink-{label}.xml"))
    fields=[f.get("name") for f in document.findall(".//{*}FIELD")]
    rows=[dict(zip(fields,[c.text for c in r],strict=True)) for r in document.findall(".//{*}TR")]
    selected=[r for r in rows if r["semantics"]=="#this"]
    if len(selected)!=1 or not selected[0]["access_url"].endswith(expected_id):
        raise ValueError("Wrong DataLink cube identity")
    raw=[r["access_url"].rsplit("/",1)[-1] for r in rows if r["semantics"]=="#progenitor"]
    logs=[r for r in rows if r["eso_category"]=="ANCILLARY.README"]
    payload=pinned(f"pipeline-{label}.log")
    if len(logs)!=1 or int(logs[0]["content_length"])!=len(payload):
        raise ValueError("Pipeline log differs from advertised product")
    h=fits.getheader(path)
    provenance=[h[k].removesuffix(".fits") for k in h if re.fullmatch(r"PROV[1-9]\d*",k)]
    if not raw or len(raw)!=len(set(raw)) or set(raw)!=set(provenance):
        raise ValueError("DataLink and FITS science provenance differ")
    if any(not x.startswith("MUSE.") for x in raw):
        raise ValueError("Wrong instrument for raw input")
    text=payload.decode("utf-8",errors="strict")
    flagged=[]
    for line in text.splitlines():
        if "is probably saturated" not in line:
            continue
        match=sat.search(line)
        if not match:
            raise ValueError("Unknown format for saturation warning")
        pid,path,ifu,n,total=match.groups()
        if path.rsplit("/",1)[-1].removesuffix(".fits")!=pid or pid not in raw:
            raise ValueError("Warning does not bind to a known input exposure")
        flagged.append(dict(raw=pid,ifu=int(ifu),pixels=int(n),denominator=int(total)))
    by_id={x["raw"] for x in flagged}
    report[label]=dict(product=expected_id,logProduct=logs[0]["access_url"].rsplit("/",1)[-1],
                       rawExposures=sorted(raw),flaggedRawExposures=sorted(by_id),warnings=flagged,
                       invalidSeeingLines=text.count("Got invalid seeing information"),
                       lsfMissingLines=text.count("Could not load LSF"),
                       integrationSeconds=h["TEXPTIME"])

for a,b in (("A818","A785"),("A818","A826"),("A785","A826")):
    if set(report[a]["rawExposures"])&set(report[b]["rawExposures"]):
        raise ValueError("Compared products share science frames")
expected={r["product"] for r in report.values()}
if {r["obs_publisher_did"].removeprefix("ivo://eso.org/ID?") for r in archives["center"]["rows"]}!=expected:
    raise ValueError("The centered archive answer differs from the products verified")
result=dict(schema="BKL046_30DOR_A826_PIPELINE_INPUT_WARNINGS_V1",pins=pins,
            centeredMatchingProducts=len(expected),nearbyMatchingProducts=archives["patch"]["count"],
            sameScienceFramesAcrossProducts=False,records=report,
            ifuToFixedPatchMappingEstablished=False,saturationCauseEstablished=False,
            candidateCatalogScope="ESO ObsCore cube/spectrum 655–659 nm at frozen position",
            nativeExecutions=0,scientificClosures=0)
with out.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
