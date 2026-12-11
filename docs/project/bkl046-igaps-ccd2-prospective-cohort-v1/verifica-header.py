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
ACQUISITION = "aeea944575f3d0bfdce84747b96079c599995775d013d79f1fbaac3ca1ffe4cc"


def checked(file,row):
    raw = file.read_bytes()
    if len(raw) != row["bytes"] or sha256(raw).hexdigest() != row["sha256"]:
        raise ValueError(f"Unexpected bytes for {file.name}")


def main(root):
    raw = (root/"acquisizione.json").read_bytes()
    if sha256(raw).hexdigest() != ACQUISITION:
        raise ValueError("Acquisition pin differs")
    receipt = json.loads(raw)
    cohort = json.loads((root/"coorte.json").read_bytes())
    exact = {(row["run"],row["ccd"]):row for field in cohort["fields"] for row in field["files"]}
    assert len(exact)==64
    observed = []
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
            assert actual.to_datetime().date()==stamp.date()
            observed.append(dict(file=file.name,run=key[0],ccd=key[1],indexHeaderTimeDeltaSeconds=elapsed,dateObsIndexDeltaSeconds=direct_delta,
                                indexExposureSeconds=row["exposureSeconds"],
                                headerExposureSeconds=float(h["EXPTIME"])))
    assert not exact
    maps=[]
    assert {row["confmap"] for row in receipt["frames"]} == set(receipt["confidence"])
    for name,row in sorted(receipt["confidence"].items()):
        file = root/"confmap"/row["file"]
        checked(file,row)
        with fits.open(file,lazy_load_hdus=False,memmap=True) as hdus:
            shapes=[[hdu.header["NAXIS1"],hdu.header["NAXIS2"]] for hdu in hdus if hdu.header["NAXIS"]==2]
            assert len(shapes)==4 and all(min(shape)>0 for shape in shapes)
        maps.append(dict(indexKey=name,file=file.name,imageExtensions=len(shapes),dimensions=shapes))
    report=dict(acquisitionSha256=ACQUISITION,framesVerified=len(observed),mapsVerified=len(maps),
                headerDatesAllMatch=True,maximumIndexHeaderTimeDeltaSeconds=max(
                    row["indexHeaderTimeDeltaSeconds"] for row in observed),
                mjdDivergentRuns=sorted({row["run"] for row in observed if row["indexHeaderTimeDeltaSeconds"]>10}),
                maximumDateObsIndexTimeDeltaSeconds=max(row["dateObsIndexDeltaSeconds"] for row in observed),
                framesWithExposureDifferenceOverOneCentisecond=sum(abs(
                    row["headerExposureSeconds"]-row["indexExposureSeconds"])>0.01 for row in observed),
                exposureHeaderDifferences=sum(row["headerExposureSeconds"] != row["indexExposureSeconds"]
                                              for row in observed),
                frameHeaders=observed,mapHeaders=maps,pixelArraysRead=0)
    data=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    with (root/"verifica-header.json").open("xb") as output:
        output.write(data)
    print(json.dumps({key: value for key,value in report.items() if key not in ("frameHeaders","mapHeaders") }))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
