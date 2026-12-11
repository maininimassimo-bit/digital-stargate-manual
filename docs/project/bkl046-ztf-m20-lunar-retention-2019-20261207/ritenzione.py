"""Report retained Zubercal PSF measurements for a previous-year reference sample."""
from collections import Counter, defaultdict
import csv
from hashlib import file_digest, sha256
from io import StringIO
import json
from pathlib import Path
from statistics import median
import sys

cohort, zuber = map(Path,sys.argv[1:])
sys.path[:0] = [str(zuber/"runtime"),"O:/BKL046-ACS-WFC-runtime-7.2.0"]
import numpy as np
import pyarrow.parquet as pq
from astropy import units as u
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.time import Time
from astropy.utils import iers
iers.conf.auto_download = False

pins = {
    "piano.json":"b17bc3cb0065f186ae9099f1fa17032aa522844e46444cca43ab5c4d5407e210",
    "metadati-2019.csv":"146d2f31c18730edfb97d3a70c139b6edaaa9704339ba9229c16e88ce9fc6fc1",
    "ztf_2695_0780_r.parquet":"1327e3f276878e5072d2f54df7b21e2b0208729927da5b1365941dc24d21871a",
}
def pinned(name):
    raw = (cohort/name).read_bytes()
    if sha256(raw).hexdigest() != pins[name]:
        raise ValueError(f"{name}: wrong SHA256")
    return raw

pairs = json.loads(pinned("piano.json"))["strict"]
metadata = list(csv.DictReader(StringIO(pinned("metadati-2019.csv").decode("utf-8-sig"))))
assert len(pairs) == 5 and len(metadata) == 160
meta_index = {row["filefracday"]: i for i,row in enumerate(metadata)}
name = "ztf_2695_0780_r.parquet"
path = zuber/"inputs"/name
with path.open("rb") as reader:
    if file_digest(reader,"sha256").hexdigest() != pins[name]:
        raise ValueError("Unexpected Zubercal tile")
cols = ["objectid","mjd","mag","magerr","objra","objdec","flag","info"]
tile = pq.read_table(path,columns=cols,filters=[
    ("fieldid","=",282),("rcidin","=",28),("objra",">=",269.72),("objra","<=",270.0),
    ("objdec",">=",-24.94),("objdec","<=",-24.62)
])
data = {key:tile[key].to_numpy() for key in cols}
good = (data["info"] & (1<<25) == 0) & np.isfinite(data["mag"])
for key in data:
    data[key] = data[key][good]
times = data["mjd"]
obj = data["objectid"]
mag = data["mag"]
strict = (data["flag"] == 0) & (data["magerr"] > 0) & (data["magerr"] <= 500)
# Reference selection uses only 2018 measurements and one median per date.
refs = defaultdict(lambda:defaultdict(list))
for i in np.flatnonzero((times >= 58119) & (times < 58484) & strict):
    refs[int(obj[i])][int(times[i])].append(float(mag[i]))
ref_mag = {oid:median([median(v) for v in visits.values()]) for oid,visits in refs.items() if len(visits) >= 5}
site = EarthLocation.from_geodetic(-116.863*u.deg,33.356*u.deg,1706*u.m)
center = SkyCoord(269.86*u.deg,-24.78*u.deg)
visit = Time([float(r["obsjd"]) for r in metadata],format="jd",scale="utc",location=site)
visit += np.array([float(r["exptime"]) for r in metadata])*.5*u.s
arrival = (visit + visit.light_travel_time(center)).utc.mjd
selected = {p[k]["ref"] for p in pairs for k in ("bright","dark")}
matches = {}
any_matches = {}
flag_matches = {}
error_matches = {}
ambiguous = set()
visit_audit = {}
for ref in sorted(selected):
    idx = meta_index[ref]
    nearby = np.flatnonzero(np.abs(times-arrival[idx]) < 14/86400)
    coords = SkyCoord(data["objra"][nearby]*u.deg,data["objdec"][nearby]*u.deg)
    t = visit[idx]
    exact = (t+t.light_travel_time(coords)).utc.mjd
    keep = nearby[np.abs(times[nearby]-exact)*86400 <= 10]
    # Check that the selected window cannot overlap a different observation.
    if np.min(np.abs(np.delete(arrival,idx)-arrival[idx]))*86400 <= 22:
        raise ValueError(f"{ref}: time window not exclusive")
    count = Counter(int(i) for i in obj[keep])
    repeated = {oid for oid,n in count.items() if n > 1}
    ambiguous.update(repeated)
    if len(keep) < 100:
        raise ValueError(f"{ref}: unexpectedly empty visit")
    timing = (times[nearby]-exact)*86400
    visit_audit[ref] = dict(rows=len(keep),repeatedIds=len(repeated),
                            medianOffsetSeconds=float(np.median(timing[np.abs(timing)<=10])))
    any_matches[ref] = set(count)
    flag_matches[ref] = {int(oid) for oid in obj[keep[data["flag"][keep] == 0]]}
    error_matches[ref] = {int(oid) for oid in obj[keep[(data["magerr"][keep] > 0) & (data["magerr"][keep] <= 500)]]}
    matches[ref] = {int(oid) for oid in obj[keep[strict[keep]]]}
bins = [(15,17),(17,18),(18,18.5),(18.5,19),(19,19.5),(19.5,20),(20,20.5)]
rows = []
for low,high in bins:
    group = {oid for oid,v in ref_mag.items() if low <= v < high and oid not in ambiguous}
    result = []
    for pair in pairs:
        bright,dark = (pair[k]["ref"] for k in ("bright","dark"))
        a,b = (group & matches[ref] for ref in (bright,dark))
        any_a,any_b = (group & any_matches[ref] for ref in (bright,dark))
        flag_a,flag_b = (group & flag_matches[ref] for ref in (bright,dark))
        err_a,err_b = (group & error_matches[ref] for ref in (bright,dark))
        result.append(dict(bright=bright,dark=dark,brightCount=len(a),darkCount=len(b),
                           both=len(a&b),brightOnly=len(a-b),darkOnly=len(b-a),
                           brightAnyCount=len(any_a),darkAnyCount=len(any_b),
                           brightFlagCount=len(flag_a),darkFlagCount=len(flag_b),
                           brightErrorCount=len(err_a),darkErrorCount=len(err_b),
                           anyDeltaPp=100*(len(any_a)-len(any_b))/len(group) if group else None,
                           deltaPp=100*(len(a)-len(b))/len(group) if group else None))
    rows.append(dict(range=[low,high],referenceCount=len(group),pairs=result,
                     medianDeltaPp=median(x["deltaPp"] for x in result) if group else None,
                     medianAnyDeltaPp=median(x["anyDeltaPp"] for x in result) if group else None))
print(json.dumps(dict(schema="BKL046_ZTF_M20_LUNAR_RETENTION_2019_V1",pins=pins,
                      footprint=[269.72,270,-24.94,-24.62], referenceDistinctDaysMinimum=5,
                      referenceYear=2018, field=282, readoutChannel=28, results=rows,
                      visits=visit_audit, excludedAmbiguousIds=len(ambiguous), joinWindowSeconds=10, nativeExecutions=0,
                      scientificClosures=0),sort_keys=True,indent=2))

