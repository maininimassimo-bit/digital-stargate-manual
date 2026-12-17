"""Verify public ACS F502N exposures at two established historical CTE epochs."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from xml.etree import ElementTree as ET

base=Path(__file__).resolve().parent
sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
cloud="https://stpubdata.s3.amazonaws.com/"
visits={14398:("jd1y",("01","02")),17656:("jfdp",("02",))}


def sha(raw):
    return sha256(raw).hexdigest()


def pull(url,path,verify,limit=None):
    if verify:
        return path.read_bytes()
    kwargs={"Range":f"bytes=0-{limit-1}"} if limit else {}
    with urlopen(Request(url,headers=kwargs),timeout=20) as resp:
        assert resp.geturl()==url
        data=resp.read(500001)
        assert 0<len(data)<500001
        if limit:
            assert len(data)==limit and resp.status==206 and resp.headers["Content-Range"].startswith(f"bytes 0-{limit-1}/")
    with path.open("xb") as f:f.write(data)
    return data


def exposure(job,verify):
    pid,visit,root=job
    url=cloud+f"hst/public/{root[:4]}/{root}/{root}_flc.fits"
    blob=pull(url,base/f"{root}.header",verify,57600)
    h=fits.Header.fromfile(BytesIO(blob))
    assert h["ROOTNAME"].lower()==root and h["PROPOSID"]==pid
    info={k:h.get(k) for k in ("DETECTOR","FILTER1","FILTER2","EXPTIME","EXPFLAG","EXPSTART","RA_TARG","DEC_TARG",
                              "CCDGAIN","SUBARRAY","ASN_ID","POSTARG1","POSTARG2","PA_V3","PCTECORR")}
    return dict(program=pid,visit=visit,root=root,url=url,headerSha256=sha(blob),metadata=info)


def main():
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    calls=[]
    history={}
    for pid,(prefix,wanted) in visits.items():
        raw=(base/f"{pid}-response.json").read_bytes()
        mast=json.loads(raw)
        assert len(mast["results"])==mast["totalResults"]
        assert all(int(r["sci_pep_id"])==pid for r in mast["results"])
        page=pull(f"https://www.stsci.edu/hst-program-info/visits/?program={pid}",base/f"{pid}-visite.html",verify)
        visits_seen={}
        for number in wanted:
            line,=re.findall(r'<tr\b[^>]*>\s*<td class="center-cell">'+number+r'</td>(.*?)</tr>',page.decode(),re.S)
            assert "104" in line and ">Archived</a>" in line and "Failed" not in line,(pid,number)
            path=f"hst/public/{prefix}/{prefix}{number}"
            url=cloud+"?"+urlencode({"list-type":2,"prefix":path,"delimiter":"/","max-keys":250})
            response=pull(url,base/f"{pid}-{number}-prefisso.xml",verify)
            tree=ET.fromstring(response)
            assert tree.findtext("{*}Prefix")==path and tree.findtext("{*}IsTruncated")=="false"
            roots=[x.text.strip("/").rsplit("/",1)[-1] for x in tree.findall("{*}CommonPrefixes/{*}Prefix")]
            roots=[r for r in roots if re.fullmatch(prefix+number+r"[a-z0-9]{2}q",r)]
            assert roots and len(roots)==len(set(roots))
            calls.extend((pid,number,r) for r in sorted(roots))
            visits_seen[number]=dict(listSha256=sha(response),count=len(roots),status="Archived")
        history[str(pid)]=dict(mastSha256=sha(raw),visitStatusSha256=sha(page),visits=visits_seen)
    with ThreadPoolExecutor(6) as pool:
        rows=list(pool.map(lambda job:exposure(job,verify),calls))
    selected=[r for r in rows if "F502N" in (r["metadata"]["FILTER1"],r["metadata"]["FILTER2"])]
    applicable=[r for r in selected if r["metadata"]["DETECTOR"]=="WFC" and not r["metadata"]["SUBARRAY"]
         and r["metadata"]["CCDGAIN"]==2 and r["metadata"]["EXPFLAG"]=="NORMAL"]
    result=dict(programs=history,rowsRead=len(rows),normalF502n=applicable,invalidF502n=len(selected)-len(applicable),
                photometryMeasured=False,scientificClosures=0)
    data=(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"censimento-f502n-storico.json"
    if verify:
        assert out.read_bytes()==data
    else:
        with out.open("xb") as f:f.write(data)
    print(json.dumps([(r["program"],r["visit"],r["root"],r["metadata"]["EXPTIME"],
                      r["metadata"]["RA_TARG"],r["metadata"]["DEC_TARG"],r["metadata"]["POSTARG2"])
                     for r in applicable]))

if __name__=="__main__":
    main()
