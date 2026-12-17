"""Verify exact public WFC3/UVIS F814W exposure members of NGC2808 GO-11665."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

base=Path(__file__).resolve().parent
sys.path.insert(0,r"O:\BKL046-ACS-WFC-runtime-7.2.0")
from astropy.io import fits
cloud="https://stpubdata.s3.amazonaws.com/"
official="https://www.stsci.edu/hst-program-info/visits/?program=11665"
visits=("01","03","05")
feed="https://mast.stsci.edu/search/hst/api/v0.1/search"


def sha(raw):
    return sha256(raw).hexdigest()


def pull(url,path,verify,range_bytes=None):
    if verify:
        return path.read_bytes()
    headers={"Range":f"bytes=0-{range_bytes-1}"} if range_bytes else {}
    with urlopen(Request(url,headers=headers),timeout=20) as resp:
        assert resp.geturl()==url
        raw=resp.read(500001)
        assert 0<len(raw)<500001
        if range_bytes:
            assert resp.status==206 and len(raw)==range_bytes
            assert resp.headers["Content-Range"].startswith(f"bytes 0-{range_bytes-1}/")
    with path.open("xb") as f:
        f.write(raw)
    return raw


def read_data(context,verify):
    visit,root=context
    url=cloud+f"hst/public/ib46/{root}/{root}_flc.fits"
    blob=pull(url,base/f"{root}.header",verify,57600)
    h=fits.Header.fromfile(BytesIO(blob))
    assert h["ROOTNAME"].lower()==root and h["PROPOSID"]==11665
    keys=("INSTRUME","DETECTOR","FILTER","APERTURE","CCDAMP","CCDGAIN","BINAXIS1","BINAXIS2",
          "EXPTIME","SUBARRAY","EXPFLAG","ASN_ID","TARGNAME","EXPSTART","RA_TARG","DEC_TARG","PCTECORR","PHOTCORR")
    return dict(root=root,visit=visit,sha256=sha(blob),url=url,
                metadata={k:h.get(k) for k in keys})


def main():
    verify=sys.argv[1:]==["--verify"]
    reuse=sys.argv[1:]==["--replay-inputs"]
    assert verify or reuse or not sys.argv[1:]
    inv=base/"mast-11665.json"
    raw_mast=inv.read_bytes()
    mast=json.loads(raw_mast)
    assert len(mast["results"])==mast["totalResults"]
    chosen=[r for r in mast["results"] if r["sci_spec_1234"]=="F814W" and r["sci_instrume"].strip()=="WFC3"]
    catalog={r["sci_data_set_name"].lower():r for r in chosen}
    assert set(catalog)=={f"ib46{v}090" for v in visits}
    page=pull(official,base/"visite-11665.html",verify or reuse)
    products=[]
    metadata={}
    for v in visits:
        line,=re.findall(r'<tr\b[^>]*>\s*<td class="center-cell">'+v+r'</td>(.*?)</tr>',page.decode(),re.S)
        assert ">Archived</a>" in line and "Failed" not in line and "NGC2808" in line
        prefix=f"hst/public/ib46/ib46{v}"
        url=cloud+"?"+urlencode({"list-type":2,"prefix":prefix,"delimiter":"/","max-keys":250})
        listing=pull(url,base/f"prefisso-{v}.xml",verify or reuse)
        parsed=ET.fromstring(listing)
        assert parsed.findtext("{*}IsTruncated")=="false"
        assert parsed.findtext("{*}Prefix")==prefix
        roots=[p.text.strip("/").rsplit("/",1)[-1] for p in parsed.findall("{*}CommonPrefixes/{*}Prefix")]
        roots=[r for r in roots if re.fullmatch("ib46"+v+r"[a-z0-9]{2}q",r)]
        assert roots and len(roots)==len(set(roots))
        products.extend((v,root) for root in sorted(roots))
        a=catalog[f"ib46{v}090"]
        metadata[v]=dict(status="Archived",listingSha256=sha(listing),association=a["sci_data_set_name"],
                         associationRA=a["sci_ra"],associationDec=a["sci_dec"])
    with ThreadPoolExecutor(6) as pool:
        rows=list(pool.map(lambda context:read_data(context,verify or reuse),products))
    f814w=[r for r in rows if r["metadata"]["FILTER"]=="F814W"]
    assert len(f814w)==18
    assert all(r["metadata"]["ASN_ID"].lower()==f"ib46{r['visit']}090" for r in f814w)
    assert all(r["metadata"]["DETECTOR"]=="UVIS" and r["metadata"]["PCTECORR"]=="COMPLETE" for r in f814w)
    for v in visits:
        group=[r for r in f814w if r["visit"]==v]
        assert len(group)==6
        assert len([r for r in group if r["metadata"]["EXPTIME"]==.48])==2
        assert len([r for r in group if 45<=r["metadata"]["EXPTIME"]<=55])==2
        assert len([r for r in group if 1100<=r["metadata"]["EXPTIME"]<=1250])==2
    report=dict(go=11665,sourceMast=feed,mastSha256=sha(raw_mast),visitStatus=official,visitStatusSha256=sha(page),
                visits=metadata,sourceExposuresExamined=len(rows),candidates=f814w,
                astrometryMeasured=False,photometryMeasured=False,scientificClosures=0)
    body=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-censimento-uvis-f814w.json"
    if verify:
        assert out.read_bytes()==body
    else:
        with out.open("xb") as f:
            f.write(body)
    print(json.dumps([(r["visit"],r["root"],r["metadata"]["EXPTIME"],r["metadata"]["EXPFLAG"],
                       r["metadata"]["BINAXIS1"],r["metadata"]["BINAXIS2"],r["metadata"]["CCDGAIN"],
                       r["metadata"]["SUBARRAY"]) for r in f814w]))

if __name__=="__main__":
    main()
