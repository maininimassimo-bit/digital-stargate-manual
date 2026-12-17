import hashlib
import json
from pathlib import Path
import runpy
import sys
from astropy.io import fits

work=Path(sys.argv[1])
index=work.parent/"BKL046-NGC1850-MAST-impronte-SIAv2-20261205"/"eso-halfa-617.csv"
original=work/"acquisizione.json"
assert hashlib.sha256(original.read_bytes()).hexdigest()=="199c59251152f4966dc1b14c83288910906c3d9d55d4af8de570da76695ed7ce"
new_id="ivo://eso.org/ID?ADP.2019-02-13T00:15:36.639"
assert new_id in index.read_text(encoding="utf-8")
plan=json.loads((work/"piano.json").read_bytes())
originals=json.loads(original.read_bytes())["files"]
header=lambda p: fits.getheader(work/p)
combined=header("visita-1.fits")
single=header("visita-2.fits")
assert combined["MJD-OBS"]<single["MJD-OBS"] and combined["MJD-END"]==single["MJD-END"]
print("Combined includes date of reference; separate archival observation requested.",flush=True)
script=runpy.run_path(str(work/"acquisisci.py"))
new=script["acquire"](work,(3,new_id),plan["bandMeters"],plan["centreDeg"],plan["sodaRadiusDeg"])
earlier=header("visita-3.fits")
assert earlier["MJD-END"]<single["MJD-OBS"]
def fields(f,h):
 return f|{"mjdStart":float(h["MJD-OBS"]),"mjdEnd":float(h["MJD-END"]),"ncombine":int(h["NCOMBINE"])}
result=dict(schema="BKL046_HBETA_MUSE_OBSERVATION_OVERLAP_V1",
            combined=fields(originals[0],combined),
            later=fields(originals[1],single), earlier=fields(new,earlier),
            combinedIntervalOverlapsLater=True,earlierAndLaterDisjoint=True,
            commonDetectorCoverageVerified=False, extractionPerformed=False)
with (work/"intervalli.json").open("x",encoding="utf-8",newline="\n") as f:
 json.dump(result,f,indent=2,sort_keys=True)
 f.write("\n")
print(new)
