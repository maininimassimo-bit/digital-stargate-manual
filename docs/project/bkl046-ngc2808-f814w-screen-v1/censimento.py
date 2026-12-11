"""Verify the public NGC2808 F814W archive inventory with FITS header ranges."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from xml.etree import ElementTree

sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits

base=Path(__file__).resolve().parent
cloud="https://stpubdata.s3.amazonaws.com/"
visits={10775:("j9l9",("47",)),10922:("j9oy",("11","12"))}


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def pull(url,path,verify,ranged=False):
    if verify:
        return path.read_bytes()
    req=Request(url,headers={"Range":"bytes=0-57599"} if ranged else {})
    with urlopen(req,timeout=15) as r:
        need(r.geturl()==url,url)
        body=r.read(500001)
        need(0<len(body)<=500000,url)
        if ranged:
            need(r.status==206 and len(body)==57600 and
                 r.headers["Content-Range"].startswith("bytes 0-57599/"),url)
    with path.open("xb") as f:f.write(body)
    return body


def metadata(pid,seed,visit,root,verify):
    suffix="_flc.fits"
    url=cloud+f"hst/public/{seed}/{root}/{root}{suffix}"
    blob=pull(url,base/f"{root}.bin",verify,True)
    h=fits.Header.fromfile(BytesIO(blob))
    need(h["ROOTNAME"].lower()==root and h["PROPOSID"]==pid,root)
    fields=("ROOTNAME","PROPOSID","TARGNAME","EXPTIME","EXPFLAG","FILTER1","FILTER2","DETECTOR",
            "CCDGAIN","EXPSTART","RA_TARG","DEC_TARG","PA_V3","ASN_ID","SUBARRAY")
    return dict(program=pid,visit=visit,sha256=sha256(blob).hexdigest(),url=url,
                header={k:h.get(k) for k in fields})


def query(pid,seed,av,verify):
    status_url=f"https://www.stsci.edu/hst-program-info/visits/?program={pid}"
    page=pull(status_url,base/f"visite-{pid}.html",verify)
    detail={}
    rows=[]
    for visit in av:
        row,=re.findall(r'<tr\b[^>]*>\s*<td class="center-cell">'+visit+r'</td>(.*?)</tr>',page.decode(),re.S)
        need(">Archived</a>" in row and "Failed" not in row and "2808" in row,(pid,visit))
        prefix=f"hst/public/{seed}/{seed}{visit}"
        url=cloud+"?"+urlencode({"list-type":2,"prefix":prefix,"delimiter":"/","max-keys":250})
        blob=pull(url,base/f"prefisso-{pid}-{visit}.xml",verify)
        xml=ElementTree.fromstring(blob)
        need(xml.findtext("{*}IsTruncated")=="false" and xml.findtext("{*}Prefix")==prefix,visit)
        roots=[]
        for item in xml.findall("{*}CommonPrefixes/{*}Prefix"):
            root=item.text.strip("/").rsplit("/",1)[-1]
            if re.fullmatch(seed+visit+r"[a-z0-9]{2}q",root):
                roots.append(root)
        need(roots and len(roots)==len(set(roots)),visit)
        with ThreadPoolExecutor(max_workers=4) as pool:
            subset=list(pool.map(lambda root: metadata(pid,seed,visit,root,verify),sorted(roots)))
        rows.extend(subset)
        detail[visit]=sha256(blob).hexdigest()
    return dict(program=pid,visits=av,statusSha256=sha256(page).hexdigest(),
                inventorySha256=detail,observations=rows)


def main():
    verify=sys.argv[1:]==["--verify"]
    need(verify or not sys.argv[1:],"Invalid argument")
    tables=[query(pid,seed,visit,verify) for pid,(seed,visit) in visits.items()]
    rows=[r for t in tables for r in t["observations"] if r["header"]["FILTER1"]=="F814W" or
          r["header"]["FILTER2"]=="F814W"]
    filtered=[r for r in rows if r["header"]["DETECTOR"]=="WFC" and
              r["header"]["EXPFLAG"]=="NORMAL" and not r["header"]["SUBARRAY"]]
    report=dict(archiveProgramReceipt=[dict(program=id,sha256=sha256((base/f"mast-filtro-{id}.json").read_bytes()).hexdigest())
                                      for id in visits],
                programs=tables,candidates=filtered,apertureSupportMeasured=False,
                photometryQualified=False,scientificClosures=0)
    body=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    path=base/"censimento-f814w-ngc2808.json"
    if verify:
        need(path.read_bytes()==body,"Replay differs")
    else:
        with path.open("xb") as f:f.write(body)
    print(json.dumps([(r["program"],r["visit"],r["header"]["ROOTNAME"],r["header"]["EXPTIME"],
                       r["header"]["CCDGAIN"],r["header"]["RA_TARG"],r["header"]["DEC_TARG"])
                      for r in filtered]))


if __name__=="__main__":
    main()
