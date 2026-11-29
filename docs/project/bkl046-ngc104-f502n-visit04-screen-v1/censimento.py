"""Catalogue short and long ACS F502N exposures from successful dedicated visits."""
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
cases={14949:"jdg3",17656:"jfdp",17979:"jfln"}
cloud="https://stpubdata.s3.amazonaws.com/"
status_url="https://www.stsci.edu/hst-program-info/visits/"


def demand(ok,detail):
    if not ok:
        raise ValueError(detail)


def read(url,leaf,verify,range_=None):
    path=base/leaf
    if verify:
        return path.read_bytes()
    request=Request(url,headers={"Range":range_} if range_ else {})
    with urlopen(request,timeout=18) as r:
        demand(r.geturl()==url,url)
        data=r.read(512000)
        demand(0<len(data)<512000,url)
        if range_:
            demand(r.status==206 and len(data)==57600 and
                   r.headers["Content-Range"].startswith("bytes 0-57599/"),url)
    with path.open("xb") as f:
        f.write(data)
    return data


def group(prog,seed,verify):
    source=status_url+"?"+urlencode({"program":prog})
    page=read(source,f"visite-{prog}.html",verify)
    row,=re.findall(r'<tr\b[^>]*>\s*<td class="center-cell">04</td>(.*?)</tr>',page.decode(),flags=re.S)
    demand(">Archived</a>" in row and "Failed" not in row and "NGC104-F502N" in row,prog)
    prefix=f"hst/public/{seed}/{seed}04"
    url=cloud+"?"+urlencode({"list-type":2,"prefix":prefix,"delimiter":"/","max-keys":250})
    data=read(url,f"prefisso-{prog}.xml",verify)
    xml=ElementTree.fromstring(data)
    demand(xml.findtext("{*}IsTruncated")=="false" and xml.findtext("{*}Prefix")==prefix,prog)
    candidates=[]
    for tag in xml.findall("{*}CommonPrefixes/{*}Prefix"):
        root=tag.text.strip("/").rsplit("/",1)[-1]
        if re.fullmatch(seed+r"04[a-z0-9]{2}q",root):
            candidates.append(root)
    demand(len(candidates)==len(set(candidates))==4,prog)
    records=[]
    for root in sorted(candidates):
        leaf=f"{root}.bin"
        url=cloud+f"hst/public/{seed}/{root}/{root}_flc.fits"
        frame=read(url,leaf,verify,"bytes=0-57599")
        primary=fits.Header.fromfile(BytesIO(frame))
        fields=("ROOTNAME","PROPOSID","TARGNAME","EXPTIME","EXPSTART","EXPFLAG",
                "FILTER1","FILTER2","CCDGAIN","ASN_ID","APERTURE","SUBARRAY","POSTARG1","POSTARG2")
        header={k:primary[k] for k in fields}
        demand(header["ROOTNAME"].lower()==root and header["PROPOSID"]==prog and
               header["FILTER1"]=="F502N" and header["FILTER2"]=="CLEAR2L" and
               header["CCDGAIN"]==2 and header["EXPFLAG"]=="NORMAL" and not header["SUBARRAY"],root)
        records.append(dict(header=header,url=url,headerSha256=sha256(frame).hexdigest()))
    return dict(program=prog,visit="04",status="Archived",
                statusUrl=source,statusSha256=sha256(page).hexdigest(),
                inventorySha256=sha256(data).hexdigest(),exposures=records)


def main():
    verify=sys.argv[1:]==["--verify"]
    demand(verify or not sys.argv[1:],"Unknown argument")
    with ThreadPoolExecutor(3) as pool:
        tables=list(pool.map(lambda pair:group(*pair,verify),cases.items()))
    result=dict(programs=tables,filter="F502N",visitIds=["04"],
                commonSupportMeasured=False,photometryQualified=False,scientificClosures=0)
    data=(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    report=base/"censimento-f502n-visite04.json"
    if verify:
        demand(report.read_bytes()==data,"Replay differs")
    else:
        with report.open("xb") as out:out.write(data)
    print(json.dumps({x["program"]:[[y["header"][k] for k in ("ROOTNAME","EXPTIME","POSTARG1","POSTARG2")]
                                    for y in x["exposures"]] for x in tables}))


if __name__=="__main__":
    main()
