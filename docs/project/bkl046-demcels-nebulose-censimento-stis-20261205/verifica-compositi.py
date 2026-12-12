"""Read complete primary headers and identify the exposures in six HLA composites."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

from astropy.io.fits import Header


SOURCE = "9f3bb25ac9f4458d5ad2ca1c208021ad5871e656a8195320f011cd210b509d64"
PRODUCT = re.compile(r"(hst_\d+_[0-9a-z]+_wfpc2_pc)_total_([a-z0-9]+)")
INPUT = re.compile(r"hst_\d+_[0-9a-z]+_wfpc2_pc_([a-z0-9]+)_([a-z0-9]{8,9})_flt\.fits\[sci,([1-4])\]",re.I)
KEY = re.compile(r"D\d{3}DATA")
RANGE = "bytes=0-287999"


def extract(source, directory, mode):
    assert PRODUCT.fullmatch(source)
    url="https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:HST/product/"+source+"_drz.fits"
    path=directory/(source+".header.fits")
    if mode=="acquire" and not path.exists():
        req=Request(url,headers={"Range":RANGE,"Accept-Encoding":"identity"})
        with urlopen(req,timeout=35) as response:
            assert response.status==206 and response.headers["Content-Range"].startswith("bytes 0-287999/")
            whole_prefix=response.read(288000)
        assert len(whole_prefix)==288000
        buf=io.BytesIO(whole_prefix)
        Header.fromfile(buf)
        with path.open("xb") as f:
            f.write(whole_prefix[:buf.tell()])
    raw=path.read_bytes()
    buf=io.BytesIO(raw)
    hdr=Header.fromfile(buf)
    assert buf.tell()==len(raw) and hdr["ROOTNAME"].lower()==source and hdr["FILTER"]=="detection"
    contributing_ports={}
    for k in hdr:
        if not KEY.fullmatch(k):
            continue
        datum=hdr[k].strip()
        match=INPUT.fullmatch(datum)
        assert match,datum
        band,exp,chip=match.groups()
        pair=band.upper(),exp.lower()
        contributing_ports.setdefault(pair,set()).add(int(chip))
    assert contributing_ports
    inputs=[dict(filter=band,datasetRootFromHeader=dataset,chips=sorted(chips))
            for (band,dataset),chips in sorted(contributing_ports.items())]
    filters=sorted({x["filter"] for x in inputs})
    return dict(observation=source,url=url,rangeRequest=RANGE,headerBytes=len(raw),headerSha256=sha256(raw).hexdigest(),
                filterLabels=filters,inputExposures=inputs,
                narrowRedCandidates=[band for band in filters if band in {
                    "F656N","F657N","F658N","F659N","FR656N","FR647M","FR680N"}])


def main(root,output,mode):
    assert mode in ("acquire","replay")
    raw=(root/"riferimenti-2d-v2.json").read_bytes()
    assert sha256(raw).hexdigest()==SOURCE
    sources=json.loads(raw)["missingSpectralMetadataResolution"]["compositeDetectionIds"]
    assert len(sources)==6 and len(set(sources))==6
    folder=root/"inventario-2d"
    with ThreadPoolExecutor(max_workers=3 if mode=="acquire" else 1) as pool:
        rows=list(pool.map(lambda name:extract(name,folder,mode),sources))
    out=dict(schema="BKL046_WFPC2_COMPOSITE_EXPOSURE_CENSUS_V1",sourceInventorySha256=SOURCE,
             completePrimaryHeadersOnly=True,footprintsAndPixelsNotExamined=True,
             totalDistinctConstituentRoots=len({v["datasetRootFromHeader"] for row in rows for v in row["inputExposures"]}),
             candidateComposites=sum(bool(r["narrowRedCandidates"]) for r in rows),rows=rows)
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(out,f,indent=2,allow_nan=False)
        f.write("\n")
    for row in rows:
        print(row["observation"],row["filterLabels"],len(row["inputExposures"]))


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
