from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError
import json
import re
import sys

out=Path(sys.argv[1])
entry="ngc1850id000000617.fits"
urls={
    "catalogue":"https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=J%2FMNRAS%2F518%2F1505%2Flist&ID=617&-out.all",
    "detail_row":"https://vizier.cfa.harvard.edu/viz-bin/VizieR-5?-source=J%2FMNRAS%2F518%2F1505%2Flist&recno=338&-out.max=10",
    "mirror_catalogue_file":"https://vizier.cfa.harvard.edu/viz-bin/getCatFile?-plus=-%2b&J/MNRAS/518/1505/./fits/"+entry,
    "cds_catalogue_file":"https://vizier.cds.unistra.fr/viz-bin/getCatFile?-plus=-%2b&J/MNRAS/518/1505/./fits/"+entry,
    "mirror_catalogue_spectrum":"https://vizier.cfa.harvard.edu/viz-bin/vizExec/w/Vgraph?-plus=-%2b&J/MNRAS/518/1505/617/"+entry+"&",
    "cds_catalogue_spectrum":"https://vizier.cds.unistra.fr/viz-bin/vizExec/w/Vgraph?-plus=-%2b&J/MNRAS/518/1505/617/"+entry+"&",
}

def read(job):
    key, address=job
    try:
        try:
            response = urlopen(Request(address, headers={"User-Agent":"BKL046 archive verification", "Accept":"*/*"}), timeout=12)
        except HTTPError as exc:
            response=exc
        with response:
            data=response.read(2_000_001)
            record=dict(url=address, finalUrl=response.geturl(), status=response.status,
                        mediaType=response.headers.get_content_type(), bytes=len(data),
                        sha256=sha256(data).hexdigest(),
                        fits=(response.status==200 and data.startswith(b"SIMPLE  =")))
    except (TimeoutError, URLError, OSError) as exc:
        return key, dict(url=address, error=type(exc).__name__)
    if len(data) > 2_000_000:
        raise ValueError(f"Oversized response: {key}")
    if key=="catalogue":
        text=data.decode("utf-8", errors="replace")
        rows=[line.strip() for line in text.splitlines() if entry in line and not line.startswith("#")]
        if len(rows) != 1 or rows[0].split()[1] != "617":
            raise ValueError("Exact source ID not verified")
        record["exactSourceRow"]=rows[0]
    elif record["fits"]:
        with (out / f"{key}.fits").open("xb") as file:
            file.write(data)
    else:
        text=data.decode("utf-8", errors="replace")
        title=re.search(r"<title[^>]*>(.*?)</title>",text,re.I|re.S)
        if title:
            record["htmlTitle"]=" ".join(title[1].split())
    return key, record

with ThreadPoolExecutor(max_workers=4) as concurrent:
    observed=dict(concurrent.map(read, urls.items()))
result=dict(schema="BKL046_NGC1850_REGISTERED_SPECTRUM_ROUTE_V1", exactSource=617,
            attempts=observed, spectraRetrieved=sum(row.get("fits",False) for row in observed.values()),
            nativePixInsightRuns=0, scientificClosures=0)
with (out/"riscontro.json").open("x", encoding="utf-8", newline="\n") as f:
    print(json.dumps(result, indent=2, sort_keys=True),file=f)
print(json.dumps(result, sort_keys=True))
