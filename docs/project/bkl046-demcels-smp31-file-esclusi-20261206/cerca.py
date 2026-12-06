"""Check all NOIRLab file-level products for the two unmatched SMP31 exposure stems."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, Request


ROOT=Path(__file__).parent.parent
SIA=ROOT/"BKL046-DeMCELS-SMP31-pose-individuali-20261206/vohdu.json"
SIA_SHA="75305186febbd9266bdebb8070a1e60a34cda959e44850b7774f90c9e90025a8"
ENDPOINT="https://astroarchive.noirlab.edu/api/adv_search/find/?rectype=file&limit=64"
NAMES=("c4d_190109_045932","c4d_190109_050549")
FIELDS=("md5sum","archive_filename","original_filename","proc_type","prod_type",
        "proposal","url")


def query(name):
    spec={"outfields":list(FIELDS),
          "search":[["archive_filename",name,"icontains"],["proposal","2018B-0908"]]}
    req=Request(ENDPOINT,json.dumps(spec).encode(),{"Content-Type":"application/json"})
    try:
        with build_opener(ProxyHandler({})).open(req,timeout=40) as response:
            payload=response.read(1_000_001)
    except HTTPError as exc:
        raise ValueError(f"{exc.code}: {exc.read(2048).decode(errors='replace')}") from exc
    if len(payload)>1_000_000:
        raise ValueError("File-product query exceeded byte bound")
    data=json.loads(payload)
    if not isinstance(data,list) or not 1<=len(data)<=64:
        raise ValueError("File-product response is absent or clipped")
    rows=data[1:]
    if not rows or any(name not in r["archive_filename"] or r["proposal"]!="2018B-0908" for r in rows):
        raise ValueError("File-product rows differ from requested exposure")
    return dict(observation=name,query=spec,rawResponse=data)


def run():
    data=SIA.read_bytes()
    if sha256(data).hexdigest()!=SIA_SHA:
        raise ValueError("SIA snapshot differs")
    prior=json.loads(data)[1:]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(query,NAMES))
    for result in results:
        name=result["observation"]
        rows=result["rawResponse"][1:]
        matched=[p for p in prior if name in p.get("archive_filename","")]
        assert matched and all(p["proposal"]=="2018B-0908" for p in matched)
        result["siaProductMd5"]=sorted({p["md5sum"] for p in matched})
        result["availableProducts"]=[{k:p[k] for k in FIELDS} for p in sorted(rows,key=lambda a:a["archive_filename"])]
    return dict(schema="BKL046_SMP31_DECAM_EXCLUDED_EXPOSURE_FILE_QUERY_V1",endpoint=ENDPOINT,
                siaSha256=SIA_SHA, noCrossVersionPairing=True, scientificClosure=False,results=results)


if __name__=="__main__":
    result=run()
    with Path(sys.argv[1]).open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")

