from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
from urllib.request import Request, urlopen


API="https://astroarchive.noirlab.edu/api"
RAW={
    728257: ("20180308", "2018A-0369", "180309_003457"),
    728258: ("20180308", "2018A-0369", "180309_003756"),
    819786: ("20190204", "2018B-0122", "190205_020031"),
    819787: ("20190204", "2018B-0122", "190205_020329"),
}


def read(url, limit, payload=None):
    req=Request(url, data=payload, headers={"Content-Type":"application/json"} if payload else {})
    with urlopen(req, timeout=30) as reply:
        raw=reply.read(limit+1)
    if len(raw)>limit:
        raise ValueError(f"Oversize response {url}")
    return raw


def query(fields, search, kind):
    url=API+"/adv_search/find/?limit=100"+("&rectype=hdu" if kind=="hdu" else "")
    request=dict(outfields=fields,search=search)
    response=read(url,1024*1024,json.dumps(request).encode("utf-8"))
    rows=json.loads(response)
    if not isinstance(rows,list) or not rows or "META" not in rows[0]:
        raise ValueError("Unexpected archive search format")
    return request,response,rows[1:]


def fetch(item):
    exp,(night,program,observed)=item
    path=f"/net/archive/mtn/{night}/ct4m/{program}/c4d_{observed}_ori.fits.fz"
    q0,reply0,files=query(["md5sum","archive_filename","dateobs_center","obs_type","proc_type","prod_type","ifilter","proposal"],
             [["instrument","decam"],["proc_type","raw"],["archive_filename",path]],"file")
    one,=[r for r in files if r["archive_filename"]==path and r["proposal"]==program]
    key=one["md5sum"]
    if not re.fullmatch(r"[a-f0-9]{32}",key) or one["ifilter"].split()[0]!="r":
        raise ValueError("Archive source is not the selected band and exposure")
    q1,reply1,rows=query(["md5sum","archive_filename","hdu:hdu_idx","hdu:EXTNAME","hdu:CCDNUM","hdu:NAXIS1","hdu:NAXIS2"],
                 [["instrument","decam"],["proc_type","raw"],["md5sum",key]],"hdu")
    wanted=[r for r in rows if (r["hdu:EXTNAME"],int(r["hdu:CCDNUM"])) in (("N5",36),("N17",48))]
    if len(wanted)!=2:
        raise ValueError("Expected N5 and N17 CCD extensions")
    indices=sorted(int(r["hdu:hdu_idx"]) for r in wanted)
    url=f"{API}/retrieve/{key}/?hdus="+",".join(map(str,indices))
    raw=read(url,55*1024*1024)
    if not raw.startswith(b"SIMPLE  =") or len(raw)%2880:
        raise ValueError(f"Unexpected FITS structure for {exp}")
    report=dict(exposure=exp,archiveFilename=path,source=url,archiveMd5=key,file=f"{exp}-N5-N17-raw.fits",
                sha256=sha256(raw).hexdigest(),bytes=len(raw),selectedHdus=wanted,
                archiveQuerySha256=[sha256(r).hexdigest() for r in (reply0,reply1)])
    return report,raw,[(q0,reply0),(q1,reply1)]


def main():
    directory=Path(sys.argv[1])
    with ThreadPoolExecutor(max_workers=3) as executor:
        results=list(executor.map(fetch,RAW.items()))
    for r,raw,queries in results:
        with (directory/r["file"]).open("xb") as f:
            f.write(raw)
        for i,(query_spec,reply) in enumerate(queries):
            with (directory/f'{r["exposure"]}-query-{i}.json').open("x",encoding="utf-8") as f:
                json.dump(query_spec,f,indent=2)
            with (directory/f'{r["exposure"]}-reply-{i}.json').open("xb") as f:
                f.write(reply)
    with (directory/"acquisizione.json").open("x", encoding="utf-8",newline="\n") as f:
        json.dump(dict(schema="BKL046_ORION_DECAM_EXACT_RAW_SUBSETS_V1",assets=[r for r,_,_ in results]),
                  f,indent=2,allow_nan=False)
        f.write("\n")
    print([(r["exposure"],r["bytes"]) for r,_,_ in results])


if __name__=="__main__":
    main()

