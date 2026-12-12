from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen


DATA={
    "2018":("BKL046-MARS-DECam-campi-estesi-v1-input/Orion-science.fits",
            "af989450b559c9bde11703dd3529351d326d8a685026c2dbac0bd5b44e167fcd"),
    "2019":("BKL046-MARS-DECam-supporto-SCI-v1-input/Orion-3-sci.fits",
            "908a366e9ffd928e6dd047d9ca551356c4d0d1b09e6feb291a19e9d025b4e05d"),
}
API="https://astroarchive.noirlab.edu/api"
QUERIES=[
    ("2018-night","2018-03-04","2018-03-08",{"dome flat","zero"}),
    ("2019-night","2019-01-29","2019-02-02",{"dome flat","zero"}),
    ("2019-main","2019-02-02","2019-02-07",{"dome flat","zero"}),
    ("2018-illum","2018-02-16","2018-02-21",{"phot flat","illumcor"}),
    ("2019-illum","2019-01-26","2019-01-31",{"phot flat","illumcor"}),
    ("star-flat","2013-08-28","2013-09-02",{"phot flat","illumcor"}),
]


def get(url,cap,body=None):
    req=Request(url,data=None if body is None else json.dumps(body).encode("utf-8"),
                headers={} if body is None else {"Content-Type":"application/json"})
    with urlopen(req, timeout=22) as reply:
        raw=reply.read(cap+1)
    if not raw or len(raw)>cap:
        raise ValueError(f"Oversize response {url}")
    return raw


def normal(name):
    name=Path(name).name
    name=re.sub(r"\.fits(?:\.fz)?$","",name,flags=re.I)
    return re.sub(r"(?:_(?:r_)?(?:36|48)|\[N(?:5|17)\])$","",name,flags=re.I)


def main():
    directory,runtime,archive=map(Path,sys.argv[1:])
    sys.path.insert(0,str(runtime))
    from astropy.io import fits

    references={}
    for year,(relative,expected) in DATA.items():
        path=archive/relative
        with path.open("rb") as f:
            if file_digest(f,"sha256").hexdigest()!=expected:
                raise ValueError("InstCal differs")
        with fits.open(path) as hdus:
            primary=hdus[0].header
            refs={}
            for detector in ("N5","N17"):
                h=hdus[detector].header
                refs[detector]={k:h[k] for k in ("CCDNUM","BIASFIL","FLATFIL","STARFIL","ILLUMCOR")}
            references[year]=dict(exposure=primary["EXPNUM"],sha256=expected,
                                  primary={k:primary[k] for k in ("SKYORDER","SKYSUB","SKYSTAT","LINCFIL","PLVER")},
                                  ccd=refs)
    targets={}
    for year,item in references.items():
        for key in ("BIASFIL","FLATFIL","STARFIL","ILLUMCOR"):
            names={normal(r[key]) for r in item["ccd"].values()}
            if len(names)!=1:
                raise ValueError(f"Different master naming on {year} {key}")
            targets[f"{year}-{key}"]=names.pop()
    previous=json.loads((directory/"provenienza.json").read_bytes())
    catalogue_cache={r["file"]:r["sha256"] for r in previous["searchWindows"]}
    primary_cache={r["file"]:r["sha256"] for r in previous["checked"]}

    def cached(name, entries, fetch):
        path=directory/name
        if name in entries:
            raw=path.read_bytes()
            if sha256(raw).hexdigest()!=entries[name]:
                raise ValueError(f"Cached bytes differ for {name}")
            return raw
        raw=fetch()
        with path.open("xb") as file:
            file.write(raw)
        return raw

    window=[]
    candidates={}
    for label,lo,hi,types in QUERIES:
        body=dict(outfields=["md5sum","archive_filename","original_filename","dateobs_center","obs_type",
                            "proc_type","prod_type","ifilter","release_date"],
                  search=[["instrument","decam"],["proc_type","mastercal"],["prod_type","image"],
                          ["dateobs_center",lo,hi]])
        name=label+"-catalogo.json"
        raw=cached(name,catalogue_cache,lambda:get(API+"/adv_search/find/?rectype=file&limit=250",2*1024*1024,body))
        rows=json.loads(raw)
        if rows[0]["PARAMETERS"]["json_payload"]!=body or len(rows)>=251:
            raise ValueError("Truncated or mismatched catalogue response")
        count=0
        for row in rows[1:]:
            filt=(row.get("ifilter") or "").split()
            kind=row["obs_type"]
            if kind not in types or (kind!="zero" and (not filt or filt[0]!="r")):
                continue
            key=row["md5sum"]
            if not re.fullmatch(r"[a-f0-9]{32}",key):
                raise ValueError("Malformed archive MD5")
            if not row.get("release_date") or str(row["release_date"])[:10]>"2026-12-03":
                continue
            candidates.setdefault(key,row)
            count+=1
        window.append(dict(label=label,query=body,file=name,sha256=sha256(raw).hexdigest(),
                           catalogueRows=len(rows)-1,retainedRows=count))

    def primary(item):
        key,row=item
        url=f"{API}/retrieve/{key}/?hdus=0"
        raw=cached(key+"-primary.fits",primary_cache,lambda:get(url,1024*1024))
        with fits.open(BytesIO(raw),lazy_load_hdus=False) as ff:
            if len(ff)!=1 or ff[0].header["NAXIS"]!=0:
                raise ValueError("Unexpected primary FITS")
            h=ff[0].header
            name=h.get("FILENAME")
        return dict(archiveMd5=key,file=key+"-primary.fits",sha256=sha256(raw).hexdigest(),source=url,
                    primaryFilename=name,observationType=row["obs_type"],
                    archiveFilename=Path(row["archive_filename"]).name,
                    originalFilename=Path(row["original_filename"]).name if row["original_filename"] else None),raw

    with ThreadPoolExecutor(max_workers=5) as executor:
        checks=list(executor.map(primary,candidates.items()))
    matches={}
    alternatives={}
    for label,name in targets.items():
        aliases={name,name+"_ci"} if label.endswith(("FLATFIL","BIASFIL")) else {name}
        matches[label]=[r for r,_ in checks if any(normal(v) in aliases for v in
                        (r["primaryFilename"],r["archiveFilename"],r["originalFilename"]) if v)]
        if label.endswith("ILLUMCOR"):
            prefix=name.removesuffix("I_ci")
            alternatives[label]=[r for r,_ in checks if r["observationType"]=="illumcor"
                                and (r["primaryFilename"] or "").startswith(prefix)]
    result=dict(schema="BKL046_ORION_DECAM_REFERENCED_MASTER_PROVENANCE_V1",
                references=references,targets=targets,searchWindows=window,
                checked=[r for r,_ in checks],exact=matches,illuminationPrefixOnly=alternatives,scientificClosures=0,pixInsightStarted=False)
    with (directory/"provenienza-estesa.json").open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,allow_nan=False)
        out.write("\n")
    print("primary",len(checks))
    for label,lst in matches.items():
        print(label,[(r["archiveMd5"],r["primaryFilename"],r["observationType"]) for r in lst])


if __name__=="__main__":
    main()

