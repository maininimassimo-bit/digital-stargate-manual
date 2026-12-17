"""Check whether both full FITS objects are readable for the two closest failed pairs."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import URLError

root=Path(__file__).parent
prior=root.parent/"BKL046-ZTF-PSF-Trasferimento-Multiennale-20261208"/"riscontro-esplorativo.json"
raw=prior.read_bytes()
assert sha256(raw).hexdigest()=="ce671da89ce1b0dc3292d6ef7ef045d19c65eb62c23017be2cf96b9daa74780c"
report=json.loads(raw)
# Use the largest common stellar support among previously unscored control pairs.
candidates=[row for row in report["pairs"] if row["group"]=="control" and "sharedStars" in row and "widths" not in row]
limit=max(row["sharedStars"] for row in candidates)
refs=sorted(ref for row in candidates if row["sharedStars"]==limit for ref in row["visits"])

def check(item):
    ref,kind=item
    name=f"ztf_{ref}_000282_zr_c11_o_q2_{kind}.fits"
    address=f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{ref[:4]}/{ref[4:8]}/{ref[8:]}/{name}"
    seen=[]
    for url in (address,address+"?download=1",
                address.replace("irsa.ipac.caltech.edu","irsawebops2.ipac.caltech.edu")):
        try:
            request=Request(url,headers={"Range":"bytes=0-2879","User-Agent":"DigitalStarGate-archive-research/1.0"})
            with urlopen(request,timeout=10) as response:
                prefix=response.read(2880)
                status=response.status
                if len(prefix)!=2880 or not prefix.startswith(b"SIMPLE  ="):
                    raise ValueError("Invalid FITS prefix")
                seen.append({"url":url,"status":status,"contentRange":response.headers.get("Content-Range"),
                             "firstBlockSha256":sha256(prefix).hexdigest()})
            return {"ref":ref,"kind":kind,"fitsPrefixRead":True,"attempts":seen}
        except (URLError,TimeoutError,ValueError,OSError) as exc:
            seen.append({"url":url,"error":str(exc)})
    return {"ref":ref,"kind":kind,"fitsPrefixRead":False,"attempts":seen}

with ThreadPoolExecutor(max_workers=6) as pool:
    records=list(pool.map(check,[(ref,kind) for ref in refs for kind in ("sciimg","mskimg")]))
with (root/"sonda-quadranti.json").open("x",encoding="utf-8",newline="\n") as file:
    json.dump({"referenceSha256":sha256(raw).hexdigest(),"tieAtOriginalStars":limit,"probes":records},file,
              indent=2,sort_keys=True)
    file.write("\n")
print("VALID_PREFIXES",sum(row["fitsPrefixRead"] for row in records),"OF",len(records))