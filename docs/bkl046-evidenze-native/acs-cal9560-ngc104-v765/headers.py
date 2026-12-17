from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
from urllib.request import Request, urlopen

wanted = {"ROOTNAME", "PROPOSID", "TARGNAME", "FILTER1", "FILTER2", "EXPTIME",
          "EXPFLAG", "APERTURE", "DETECTOR", "CCDAMP", "CCDGAIN", "SUBARRAY", "ASN_ID", "EXPSTART", "RA_TARG", "DEC_TARG", "PA_V3", "POSTARG1", "POSTARG2"}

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
        if h["ROOTNAME"].lower() != root or int(h["PROPOSID"]) != proposal:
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
items = [(('NGC104', name[:9]), 9560) for name in sorted(sel['files']) if name.endswith('_flt.fits')]
with ThreadPoolExecutor(max_workers=10) as pool:
    rows = list(pool.map(read_header, items))
if not rows:
    raise ValueError('No single-exposure FLT products')
groups = defaultdict(list)
for row in rows:
    if 'header' in row:
        h = row['header']
        groups[row['root'][4:6],int(h['CCDGAIN']),h['APERTURE'],h['SUBARRAY'],h['DETECTOR'],h['CCDAMP'],h['FILTER1'],h['FILTER2']].append(h)
summary=[]
for (visit, gain, aperture, subarray, detector, amplifier, first_filter, second_filter), headers in sorted(groups.items()):
    times=Counter(float(h['EXPTIME']) for h in headers if h['EXPFLAG']=='NORMAL')
    matches=[(a,b) for a in times for b in times if a>0 and b/a>=5 and times[a]>=2 and times[b]>=2]
    summary.append({'visit':visit,'gain':gain,'aperture':aperture,'subarray':subarray,'detector':detector,'amplifier':amplifier,'filter1':first_filter,'filter2':second_filter,
                    'durations':dict(sorted(times.items())),'passesDurationScreen':bool(matches),'passingDurations':matches})
report={'proposal':9560,'catalogPins':[sel['archiveQuerySha256'],sel['productQuerySha256']],
        'counts':{'exposures':len(rows),'errors':sum('error' in r for r in rows)},'groups':summary,'exposures':rows,
        'reference':'https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/acs/documentation/instrument-science-reports-isrs/_documents/isr0401.pdf',
        'sciencePixelsAnalyzed':False,'scientificClosures':0}
(out / 'headers.json').write_text(json.dumps(report,indent=2,sort_keys=True),encoding='utf-8')
print(json.dumps({'counts':report['counts'],'groups':summary}))