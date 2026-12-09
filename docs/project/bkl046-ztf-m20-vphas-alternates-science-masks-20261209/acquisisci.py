"""Acquire only the ESO extensions needed to qualify the remaining M20 candidate."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import Request,urlopen
import json
import sys


def verified(path,digest):
    data = path.read_bytes()
    if sha256(data).hexdigest()!=digest:
        raise ValueError(f"Hash mismatch: {path}")
    return data


root = Path(__file__).parent
authority = "4260c3b916748a6edc80319426b060ed5d5da1d70ea16b7e83c6673a2048fc0e"
plan = json.loads(verified(root/"protocollo.json",authority))
previous,runtime = map(Path,sys.argv[1:])
index = json.loads(verified(previous/"intestazioni.json",plan["headerIndexSha256"]))
confidence = json.loads(verified(previous/"confidenza.json",plan["confidenceReportSha256"]))
sys.path.insert(0,str(runtime))
from astropy.io import fits

products = {r["id"]:r for r in index["products"]}
science = [confidence["candidate"][k] for k in ("ha","r")]
weights = sorted({r["confidence"] for r in confidence["rawRanges"]})
chips = sorted({r["chip"] for r in confidence["rawRanges"]})
if not confidence["confidenceOnlyCouldQualify"] or len(chips)!=2 or len(weights)!=2:
    raise ValueError("Unexpected qualification inputs")
out = root/"ccd"
out.mkdir()


def get_range(product,first,last):
    url = "https://dataportal.eso.org/dataPortal/file/"+product["id"]
    expected = f"bytes {first}-{last}/{product['fileSize']}"
    req = Request(url,headers={"Range":f"bytes={first}-{last}","Accept-Encoding":"identity"})
    with urlopen(req,timeout=60) as res:
        if res.status!=206 or res.geturl()!=url or res.headers.get("Content-Range")!=expected:
            raise OSError("Unverified HTTP range")
        body = res.read(last-first+2)
    if len(body)!=last-first+1:
        raise OSError("Unverified HTTP response length")
    return body


def one(item):
    ref,chip = item
    product = products[ref]
    key = f"ESO_CCD_#{chip}"
    ext = product["extensions"][key]
    first = ext["offsetHeader"]
    last = ext["offsetData"]+ext["dataSpan"]-1
    if not 0<first<last<product["fileSize"] or last-first+1>17000000:
        raise ValueError("Unexpected native extension range")
    prefix = (previous/(ref.replace(":","-")+".head")).read_bytes()
    primary_end = min(x["offsetHeader"] for x in product["extensions"].values())
    if not 0<primary_end<=len(prefix):
        raise ValueError("Incomplete primary header")
    body = get_range(product,first,last)
    matched_ranges = []
    for earlier in confidence["rawRanges"]:
        if earlier["confidence"] != ref or earlier["chip"]!=chip:
            continue
        limits = earlier["contentRange"].split()[1].split("/")[0]
        a,b = map(int,limits.split("-"))
        raw = verified(previous/"confidenza-bande"/earlier["leaf"],earlier["sha256"])
        if not first<=a<=b<=last or body[a-first:b-first+1]!=raw:
            raise ValueError("Full confidence extension differs from earlier range")
        matched_ranges.append(earlier["sha256"])
    leaf = ref.replace(":","-")+f"-CCD-{chip}.fits"
    path = out/leaf
    data = prefix[:primary_end]+body
    with path.open("xb") as writer:
        writer.write(data)
    with fits.open(path,memmap=False) as image:
        if len(image)!=2 or image[1].name!=key or list(image[1].shape)!=ext["shape"]:
            raise ValueError("Native FITS extension reconstruction failed")
        if image[0].header.get("FILTER")!=product["filter"]:
            raise ValueError("Primary filter changed")
        cards = image[1].header.tostring(sep="\n",endcard=True,padding=False)
        if cards!=ext["header"]:
            raise ValueError("Native FITS extension header changed")
    return {"id":ref,"chip":chip,"member":leaf,"bytes":len(data),"sha256":sha256(data).hexdigest(),
            "rangeStart":first,"rangeEnd":last,"earlierConfidenceRangesMatched":matched_ranges}


with ThreadPoolExecutor(max_workers=4) as pool:
    records = list(pool.map(one,[(ref,chip) for ref in science+weights for chip in chips]))
if len(records)!=8 or sum(len(i["earlierConfidenceRangesMatched"]) for i in records)!=4:
    raise ValueError("Acquisition custody incomplete")
with (root/"acquisizione.json").open("x", encoding="utf-8", newline="\n") as writer:
    writer.write(json.dumps({"protocolSha256":authority,"selectedScienceProducts":science,"files":records},
                            sort_keys=True,indent=2,allow_nan=False)+"\n")
print("EXTENSIONS",len(records),"BYTES",sum(i["bytes"] for i in records))

