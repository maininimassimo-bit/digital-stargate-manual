from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
from urllib.request import Request, urlopen

wanted = {"ROOTNAME", "PROPOSID", "TARGNAME", "FILTER1", "FILTER2", "EXPTIME",
          "EXPFLAG", "APERTURE", "CCDGAIN", "SUBARRAY", "ASN_ID", "EXPSTART", "POSTARG1", "POSTARG2"}

def read_header(item):
    (field, root), proposal = item
    url = f"https://stpubdata.s3.amazonaws.com/hst/public/{root[:4]}/{root}/{root}_flt.fits"
    req = Request(url, headers={"Range": "bytes=0-28799", "Accept-Encoding": "identity"})
    try:
        with urlopen(req, timeout=16) as response:
            if response.status != 206 or not re.fullmatch(r"bytes 0-28799/\d+", response.headers.get("Content-Range", "")):
                raise ValueError("Unexpected HTTP range")
            raw = response.read(28801)
        if len(raw) != 28800 or not raw.startswith(b"SIMPLE  ="):
            raise ValueError("Unexpected FITS bytes")
        h = {}
        for pos in range(0, len(raw), 80):
            card = raw[pos:pos+80].decode("ascii")
            key = card[:8].strip()
            if key == "END":
                break
            if key in wanted and card[8:10] == "= ":
                value = card[10:].strip()
                h[key] = value[1:].split("'")[0].strip() if value.startswith("'") else value.split("/")[0].strip()
        else:
            raise ValueError("Primary END absent")
        if h["ROOTNAME"].lower() != root or int(h["PROPOSID"]) != proposal or "F606W" not in (h["FILTER1"], h["FILTER2"]):
            raise ValueError("FITS identity mismatch")
        if wanted - h.keys():
            raise ValueError(f"Missing cards: {sorted(wanted - h.keys())}")
        (out / f"{field}-{root}.bin").write_bytes(raw)
        return {"field":field,"root":root,"proposal":proposal,"url":url,"sha256":sha256(raw).hexdigest(),
                "header":h}
    except (OSError, ValueError, KeyError) as error:
        return {"field":field,"root":root,"proposal":proposal,"url":url,"error":str(error)}


out = Path(sys.argv[1])
sel = json.loads((out / 'selection.json').read_bytes())
items = [(('NGC104', name[:9]), 9433) for name in sel['files'] if name.endswith('_flt.fits')]
with ThreadPoolExecutor(max_workers=8) as pool:
    rows = list(pool.map(read_header, items))
if len(rows) != 13 or any('error' in row for row in rows):
    raise RuntimeError(rows)
groups = defaultdict(list)
for row in rows:
    h = row['header']
    if h['CCDGAIN'] != '2' or h['EXPFLAG'] != 'NORMAL' or h['SUBARRAY'] != 'F':
        raise ValueError(row)
    groups[row['root'][4:6]].append({'root':row['root'], 'exptime':float(h['EXPTIME']), 'startMjd':float(h['EXPSTART']),
                                     'offset':[float(h['POSTARG1']),float(h['POSTARG2'])]})
report = {'proposal':9433,'visitStatus': 'https://www.stsci.edu/hst-program-info/visits/?program=9433',
          'proposalPlan':'https://www.stsci.edu/hst-program-info/download/hst/list/9433/',
          'reference':'https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/acs/documentation/instrument-science-reports-isrs/_documents/isr0401.pdf',
          'archiveQuerySha256':sel['archiveQuerySha256'],'productQuerySha256':sel['productQuerySha256'],
          'productRootVisitCodes':groups,'exposures':rows,'sciencePixelsAnalyzed':False,'scientificClosures':0}
(out / 'headers.json').write_text(json.dumps(report,indent=2,sort_keys=True),encoding='utf-8')
print(json.dumps({key:dict(Counter(r['exptime'] for r in group)) for key,group in groups.items()}))