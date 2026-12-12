"""Rank S12 pairs from public header metadata. Full TPV and DQ remain to be tested."""
from collections import defaultdict
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,"O:/BKL046-ACS-WFC-runtime-7.2.0")
import numpy as np
from astropy.wcs import WCS

here = Path(__file__).parent
raw_file,raw_hdu = ((here/name).read_bytes() for name in ("ricerca.reply.json","s12.reply.json"))
f,h = (json.loads(raw) for raw in (raw_file,raw_hdu))
assert len(f)-1==len(h)-1==91
assert {row["md5sum"] for row in f[1:]} == {row["md5sum"] for row in h[1:]}
rx = re.compile(r"(c4d_[0-9]{6}_[0-9]{6})_ooi_r_(v[0-9]+|ls[0-9]+)\.fits\.fz")
valid=[]
for row in h[1:]:
    match=rx.fullmatch(Path(row["archive_filename"]).name)
    if not match or row["release_date"]>"2026-12-02" or row["exposure"]<30:
        continue
    assert row["hdu:EXTNAME"]=="S12" and int(row["hdu:CCDNUM"])==23
    assert (int(row["hdu:NAXIS1"]),int(row["hdu:NAXIS2"]))==(2046,4094)
    assert (row["hdu:CTYPE1"],row["hdu:CTYPE2"])==("RA---TPV","DEC--TPV")
    w = WCS(naxis=2)
    w.wcs.ctype=["RA---TAN","DEC--TAN"]
    w.wcs.crval=[row["hdu:CRVAL1"],row["hdu:CRVAL2"]]
    w.wcs.crpix=[row["hdu:CRPIX1"],row["hdu:CRPIX2"]]
    w.wcs.cd=[[row[f"hdu:CD{x}_{y}"] for y in (1,2)] for x in (1,2)]
    valid.append((row,match[1],w))

buckets=defaultdict(list)
for item in valid:
    row=item[0]
    buckets[(row["caldat"],row["proposal"],row["exposure"])].append(item)
y,x=np.indices((4094//16,2046//16)).reshape(2,-1)*16+8
distance=lambda v,u:np.minimum.reduce([u,2046-u,v,4094-v])
d=distance(y,x)
edge=d<64
center=d>=256
candidates=[]
tested=0
for group,items in sorted(buckets.items()):
    for (r,rv,rw),(t,tv,tw) in permutations(items,2):
        if rv==tv:
            continue
        tested+=1
        u,v=rw.world_to_pixel_values(*tw.pixel_to_world_values(x,y))
        match=distance(v,u)>=256
        nedge=int((match&edge).sum())
        ncenter=int((match&center).sum())
        if nedge<24 or ncenter<500:
            continue
        candidates.append({"targetVisit":tv,"referenceVisit":rv,"date":group[0],"proposal":group[1],
            "exposureSeconds":group[2],"approxEdgeToCenterBlocks":nedge,"approxCenterToCenterBlocks":ncenter,
            "targetScienceMd5":t["md5sum"],"referenceScienceMd5":r["md5sum"],
            "targetHdu":int(t["hdu:hdu_idx"]),"referenceHdu":int(r["hdu:hdu_idx"])})
candidates.sort(key=lambda row:(-row["approxEdgeToCenterBlocks"],-row["approxCenterToCenterBlocks"],
                                 row["targetVisit"],row["referenceVisit"],row["targetScienceMd5"]))
out={"schema":"BKL046_DECAM_S12_ARCHIVE_EDGE_GEOMETRY_V1","catalogueRows":91,"eligibleRows":len(valid),
     "testedOrderedPairs":tested,"approximatePairs":len(candidates),"geometry":"TAN approximation to TPV",
     "minEdgeBlocks":24,"minCenterBlocks":500,"blockPixels":16,"sameNightProposalExposure":True,
     "fileReplySha256":sha256(raw_file).hexdigest(),"hduReplySha256":sha256(raw_hdu).hexdigest(),
     "sciencePixelsRead":False,"scientificClosure":False,"candidates":candidates}
path=Path(sys.argv[1])
with path.open("x",encoding="utf-8",newline="\n") as file:
    json.dump(out,file,sort_keys=True,indent=2)
    file.write("\n")
print(json.dumps({**{k:v for k,v in out.items() if k!="candidates"},"best":candidates[:3]},sort_keys=True))