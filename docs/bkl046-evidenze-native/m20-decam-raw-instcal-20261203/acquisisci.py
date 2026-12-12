from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import re
import sys
from urllib.request import Request, urlopen


API="https://astroarchive.noirlab.edu/api"
RAW={
    1292120: ("20240423", "2024A-537967", "240424_062001"),
    1292121: ("20240423", "2024A-537967", "240424_062302"),
    1290036: ("20240418", "2024A-537967", "240419_065544"),
    1290037: ("20240418", "2024A-537967", "240419_065845"),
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
    wanted=[r for r in rows if (r["hdu:EXTNAME"],int(r["hdu:CCDNUM"])) in (("N5",36),("N11",42))]
    if len(wanted)!=2:
        raise ValueError("Expected N5 and N11 CCD extensions")
    indices=sorted(int(r["hdu:hdu_idx"])+1 for r in wanted)
    url=f"{API}/retrieve/{key}/?hdus="+",".join(map(str,indices))
    raw=read(url,55*1024*1024)
    if not raw.startswith(b"SIMPLE  =") or len(raw)%2880:
        raise ValueError(f"Unexpected FITS structure for {exp}")
    from astropy.io import fits
    with fits.open(BytesIO(raw),disable_image_compression=True) as images:
        if len(images)!=3 or int(images[0].header["EXPNUM"])!=exp:
            raise ValueError("Unexpected M20 exposure")
        actual={(h.header["EXTNAME"],int(h.header["CCDNUM"])) for h in images[1:]}
        if actual!={("N5",36),("N11",42)}:
            raise ValueError(f"Different M20 detectors {actual}")
        checks=[{k:fn() for k,fn in (("CHECKSUM",h.verify_checksum),("DATASUM",h.verify_datasum))
                 if k in h.header} for h in images]
        if any(v!=1 for r in checks for v in r.values()):
            raise ValueError("Bad original FITS checksum")
    report=dict(verifiedStoredHdus=checks,actualDetectors=sorted(actual),exposure=exp,archiveFilename=path,source=url,archiveMd5=key,file=f"{exp}-N5-N11-raw.fits",
                sha256=sha256(raw).hexdigest(),bytes=len(raw),selectedHdus=wanted,
                archiveQuerySha256=[sha256(r).hexdigest() for r in (reply0,reply1)])
    return report,raw,[(q0,reply0),(q1,reply1)]


def main():
    sys.path.insert(0,sys.argv[2])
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
        json.dump(dict(schema="BKL046_M20_DECAM_EXACT_RAW_SUBSETS_V1",assets=[r for r,_,_ in results]),
                  f,indent=2,allow_nan=False)
        f.write("\n")
    print([(r["exposure"],r["bytes"]) for r,_,_ in results])


if __name__=="__main__":
    main()

