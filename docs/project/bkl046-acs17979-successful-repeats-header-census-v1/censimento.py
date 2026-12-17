"""Census archived GO17979 exposure headers for completed HST visits 05 and 06."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

base=Path(__file__).resolve().parent
sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
s3="https://stpubdata.s3.amazonaws.com/"
stsc="https://www.stsci.edu/hst-program-info/visits/?program=17979"
fields=("ROOTNAME","ASN_ID","PROPOSID","TARGNAME","DETECTOR","EXPTIME","FILTER1",
        "FILTER2","CCDGAIN","EXPFLAG","EXPSTART","APERTURE","SUBARRAY")


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def listing(visit, verify):
    prefix=f"hst/public/jfln/jfln{visit}"
    path=base/f"prefix-{visit}.xml"
    url=s3+"?"+urlencode({"list-type":"2","prefix":prefix,"delimiter":"/","max-keys":"250"})
    if verify:
        data=path.read_bytes()
    else:
        with urlopen(url,timeout=12) as stream:
            need(stream.geturl()==url,url)
            data=stream.read(100000)
        with path.open("xb") as out:
            out.write(data)
    xml=ElementTree.fromstring(data)
    need(xml.findtext("{*}IsTruncated")=="false" and xml.findtext("{*}Prefix")==prefix,visit)
    roots=[]
    for folder in xml.findall("{*}CommonPrefixes/{*}Prefix"):
        root=folder.text.strip("/").rsplit("/",1)[-1]
        if re.fullmatch(f"jfln{visit}[a-z0-9]{{2}}q",root):
            roots.append(root)
    need(len(roots)==len(set(roots)) and roots,visit)
    return roots,sha256(data).hexdigest()


def header(job):
    root,verify=job
    name=f"{root}_flt.fits"
    url=s3+f"hst/public/jfln/{root}/{name}"
    path=base/f"{root}.bin"
    if verify:
        payload=path.read_bytes()
    else:
        req=Request(url,headers={"Range":"bytes=0-57599"})
        with urlopen(req,timeout=12) as response:
            need(response.status==206 and response.geturl()==url and
                 response.headers["Content-Range"].startswith("bytes 0-57599/"),root)
            payload=response.read(57601)
        need(len(payload)==57600,root)
        with path.open("xb") as out:
            out.write(payload)
    h=fits.Header.fromfile(BytesIO(payload))
    need(h["ROOTNAME"].lower()==root and h["PROPOSID"]==17979,root)
    return dict(url=url,headerBytes=len(payload),headerSha256=sha256(payload).hexdigest(),
                values={k:h.get(k) for k in fields})


def main():
    verify=sys.argv[1:]==["--verify"]
    need(verify or not sys.argv[1:],"Unknown arguments")
    status=base/"visits-17979.html"
    if not verify:
        with urlopen(stsc,timeout=12) as response:
            need(response.geturl()==stsc,stsc)
            data=response.read(200000)
        with status.open("xb") as file:
            file.write(data)
    html=status.read_text(encoding="utf-8")
    pages={}
    findings={}
    for visit,previous in (("05","01"),("06","02")):
        row,=re.findall(r'<tr\b[^>]*>\s*<td class="center-cell">'+visit+r'</td>(.*?)</tr>',html,flags=re.S)
        need(">Archived</a>" in row and "Failed" not in row and
             f"Repeat of visit 17979:{previous}" in row and "HOPR 93584" in row,visit)
        roots,pages[visit]=listing(visit,verify)
        with ThreadPoolExecutor(max_workers=5) as pool:
            findings[visit]=list(pool.map(header,[(r,verify) for r in roots]))
    candidates={visit:[row["values"]["ROOTNAME"].lower() for row in data if
                      row["values"]["FILTER1"]=="F606W" and
                      row["values"]["EXPTIME"]==40 and row["values"]["CCDGAIN"]==2 and
                      row["values"]["EXPFLAG"]=="NORMAL" and row["values"]["TARGNAME"]=="NGC104"]
                for visit,data in findings.items()}
    report=dict(program=17979,completedRepeatedVisits=["05","06"],failedEarlierVisits=["01","02"],
                statusSource=stsc,statusSha256=sha256(status.read_bytes()).hexdigest(),
                listingsSha256=pages,observations=findings,short40Candidates=candidates,
                detectorSupportMeasured=False,photometryQualified=False)
    content=(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    p=base/"censimento-17979.json"
    if verify:
        need(p.read_bytes()==content,"Replay differs")
    else:
        with p.open("xb") as out:
            out.write(content)
    print(json.dumps(dict(considered={k:len(v) for k,v in findings.items()},short=candidates)))


if __name__=="__main__":
    main()
