"""Read only FITS metadata and compare selection identities to downloaded bytes."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,sys.argv.pop(1))
from astropy.io import fits
from astropy.time import Time
from astropy.utils import iers

iers.conf.auto_download = False
COHORT = "f24d266b05e6848a6b8dcbd5d5c772123f27443db8979a85038867a3368e5bf5"


def checked(file,row):
    raw = file.read_bytes()
    if len(raw) != row["bytes"] or sha256(raw).hexdigest() != row["sha256"]:
        raise ValueError(f"Unexpected bytes for {file.name}")


def main(root, acquisition_pin):
    raw = (root/"acquisizione.json").read_bytes()
    if sha256(raw).hexdigest() != acquisition_pin:
        raise ValueError("Acquisition pin differs")
    receipt = json.loads(raw)
    cohort_raw = (root/"coorte.json").read_bytes()
    assert sha256(cohort_raw).hexdigest()==COHORT
    cohort = json.loads(cohort_raw)
    pairs=[night[role] for night in cohort["nights"] for role in ("nominalFirst","offsetFirst")]
    assert receipt["cohortSha256"]==COHORT
    exact = {(row["run"],row["ccd"]):row for field in pairs for row in field["files"]}
    assert len(exact)==176
    observed = []
    times = {}
    for row in receipt["frames"]:
        key = (row["run"],row["ccd"])
        expected = exact.pop(key)
        assert all(row[k] == value for k,value in expected.items())
        file = root/"frames"/row["file"]
        checked(file,row)
        with fits.open(file,lazy_load_hdus=True,memmap=True) as hdus:
            h = hdus[1].header
            assert h["RUN"]==row["run"] and h["IMAGEID"]==row["ccd"]
            stamp=datetime.fromisoformat(row["utc"])
            date_obs=datetime.fromisoformat(h["DATE-OBS"])
            direct_delta=abs((date_obs-stamp).total_seconds())
            assert date_obs.date()==stamp.date() and direct_delta<1
            actual=Time(h["MJD-OBS"],format="mjd",scale="utc")
            elapsed=abs(float((actual-Time(stamp,scale="utc")).to_value("sec")))
            times[key]=date_obs
            observed.append(dict(file=file.name,run=key[0],ccd=key[1],indexHeaderTimeDeltaSeconds=elapsed,dateObsIndexDeltaSeconds=direct_delta,
                                indexExposureSeconds=row["exposureSeconds"],
                                headerExposureSeconds=float(h["EXPTIME"])))
    assert not exact
    chronology=[]
    for pair in pairs:
        a,b=pair["runs"]
        group_a=[times[a,ccd] for ccd in (1,2,3,4)]
        group_b=[times[b,ccd] for ccd in (1,2,3,4)]
        if pair["type"]=="nominalFirst":
            gap=(min(group_b)-max(group_a)).total_seconds()
        else:
            gap=(min(group_a)-max(group_b)).total_seconds()
        assert gap>0 and abs(gap-pair["gapSeconds"])<2
        chronology.append(dict(runs=[a,b],type=pair["type"],headerGapSeconds=gap))
    maps=[]
    assert {row["confmap"] for row in receipt["frames"]} == set(receipt["confidence"])
    for name,row in sorted(receipt["confidence"].items()):
        file = root/"confmap"/row["file"]
        checked(file,row)
        with fits.open(file,lazy_load_hdus=False,memmap=True) as hdus:
            shapes=[[hdu.header["NAXIS1"],hdu.header["NAXIS2"]] for hdu in hdus if hdu.header["NAXIS"]==2]
            assert len(shapes)==4 and all(min(shape)>0 for shape in shapes)
        maps.append(dict(indexKey=name,file=file.name,imageExtensions=len(shapes),dimensions=shapes))
    report=dict(acquisitionSha256=acquisition_pin,framesVerified=len(observed),mapsVerified=len(maps),
                headerDatesAllMatch=True,maximumIndexHeaderTimeDeltaSeconds=max(
                    row["indexHeaderTimeDeltaSeconds"] for row in observed),
                mjdDivergentRuns=sorted({row["run"] for row in observed if row["indexHeaderTimeDeltaSeconds"]>10}),
                maximumDateObsIndexTimeDeltaSeconds=max(row["dateObsIndexDeltaSeconds"] for row in observed),
                framesWithExposureDifferenceOverOneCentisecond=sum(abs(
                    row["headerExposureSeconds"]-row["indexExposureSeconds"])>0.01 for row in observed),
                exposureHeaderDifferences=sum(row["headerExposureSeconds"] != row["indexExposureSeconds"]
                                              for row in observed),
                frameHeaders=observed,mapHeaders=maps,verifiedChronology=chronology,pixelArraysRead=0)
    data=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/"verifica-header.json").open("xb") as output:
        output.write(data)
    print(json.dumps({key: value for key,value in report.items() if key not in ("frameHeaders","mapHeaders","verifiedChronology") }))


if __name__ == "__main__":
    main(Path(sys.argv[1]),sys.argv[2])
