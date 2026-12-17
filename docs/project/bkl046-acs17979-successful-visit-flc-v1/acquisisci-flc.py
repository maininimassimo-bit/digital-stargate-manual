from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys
from urllib.request import urlopen

base=Path(__file__).resolve().parent
positive=Path(r"O:\BKL046-NGC104-controlli-positivi-v1")
geom=runpy.run_path(str(positive/"verifica-geometria-flt.py"))
fits,WCS=geom["fits"],geom["WCS"]
cloud="https://stpubdata.s3.amazonaws.com/"
input_dir=base/"flc"


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def hash_path(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def projected_geometry(path,root,program):
    with fits.open(path,memmap=False) as h:
        h.verify("exception")
        p=h[0].header
        need(p["ROOTNAME"].lower()==root and p["PROPOSID"]==program and
             p["EXPTIME"]==40 and p["DETECTOR"]=="WFC" and p["FILTER1"]=="F606W" and
             p["EXPFLAG"]=="NORMAL" and p["CCDGAIN"]==2 and not p["SUBARRAY"],root)
        hdus={}
        for sci in (x for x in h if x.name=="SCI"):
            k=sci.header["CCDCHIP"]
            need(k not in hdus and sci.shape==(2048,4096),root)
            hdus[k]=(WCS(sci.header,fobj=h),4096,2048)
        need(set(hdus)=={1,2},root)
    record=dict(sha256=hash_path(path),bytes=path.stat().st_size,program=program,root=root)
    return record,hdus


def retrieve(root):
    name=f"{root}_flc.fits"
    path=input_dir/name
    partial=path.with_suffix(".partial")
    url=cloud+f"hst/public/jfln/{root}/{name}"
    digest=sha256()
    total=0
    with urlopen(url,timeout=20) as response,partial.open("xb") as file:
        declared=int(response.headers["Content-Length"])
        need(response.geturl()==url and 100*1024**2<declared<200*1024**2,url)
        while buffer:=response.read(1024**2):
            total+=len(buffer)
            need(total<=declared,url)
            digest.update(buffer)
            file.write(buffer)
    need(total==declared and total%2880==0,url)
    record,hdus=projected_geometry(partial,root,17979)
    need(record["sha256"]==digest.hexdigest(),root)
    partial.rename(path)
    return root,dict(record,url=url),hdus


def fraction(a,b):
    values=geom["sample"](a,b)
    n=sum([x["originPoints"] for x in values.values()])
    hits=sum([x["originPoints"]-x["outside"] for x in values.values()])
    return dict(points=n,matched=hits,fraction=hits/n)


def main():
    census=json.loads((base/"censimento-17979.json").read_bytes())
    need(census["completedRepeatedVisits"]==["05","06"],"Visit census")
    roots=census["short40Candidates"]["06"]
    need(len(roots)==6 and len(set(roots))==6,"Six short exposures required")
    verify=sys.argv[1:]==["--verify"]
    if verify:
        observations=[(root,*projected_geometry(input_dir/f"{root}_flc.fits",root,17979))
                      for root in roots]
        observations=[(root,dict(record,url=cloud+f"hst/public/jfln/{root}/{root}_flc.fits"),images)
                      for root,record,images in observations]
    else:
        need(not sys.argv[1:],"Unknown argument")
        input_dir.mkdir()
        with ThreadPoolExecutor(max_workers=4) as pool:
            observations=list(pool.map(retrieve,roots))
    prior=json.loads((positive/"riscontro-astrometria-ngc104.json").read_bytes())
    paths={
        "jdg302ctq":Path(r"O:\BKL046-GO14949-nuovo-puntamento-v1\jdg302ctq_flc.fits"),
        "jfdp02vwq":Path(r"O:\BKL046-NGC104-recupero-carica-validazione-v1\jfdp02vwq_flc.fits"),
    }
    reference={}
    records={}
    for root,path in paths.items():
        program=14949 if root=="jdg302ctq" else 17656
        record,reference[root]=projected_geometry(path,root,program)
        need(record["sha256"]==prior["exposures"][root]["sha256"],root)
        records[root]=record
    pairs=[]
    for root,record,images in observations:
        for rid,ref in reference.items():
            one,two=fraction(images,ref),fraction(ref,images)
            pairs.append(dict(root=root,reference=rid,forward=one,reverse=two,
                              rank=min(one["fraction"],two["fraction"])))
    pairs.sort(key=lambda x:(-x["rank"],x["root"],x["reference"]))
    result=dict(censusSha256=hash_path(base/"censimento-17979.json"),
                files={r:f for r,f,_ in observations},references=records,pairs=pairs,
                astrometricMatchesMeasured=False,photometryQualified=False,scientificClosures=0)
    data=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    report=base/"riscontro-flc-17979.json"
    if verify:
        need(report.read_bytes()==data,"Replay differs")
    else:
        with report.open("xb") as stream:
            stream.write(data)
    print(json.dumps(dict(exposures=len(observations),ranking=[(x["root"],x["reference"],x["rank"]) for x in pairs])))


if __name__=="__main__":
    main()
