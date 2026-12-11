import csv
from hashlib import file_digest,sha256
import gzip
import io
import json
from pathlib import Path
import runpy
import sys

from astropy.io import fits
from astropy.time import Time
import astropy.units as u
import numpy as np


def pinned(path,want):
    with path.open("rb") as stream:
        assert file_digest(stream,"sha256").hexdigest()==want,path.name
    return path


def main(work,root,out,table):
    source=root/"BKL046-M20-VPHAS-Confidenza-Centro-20261209"
    code=pinned(source/"verifica.py","c8f8b4b05b63e553241336ca98413302166c6edf529af38ea7f4a292dbc3c3fe")
    helpers=runpy.run_path(str(code))
    archives={row["role"]:row for row in json.loads((work/"acquisizione.json").read_bytes())}
    assert set(archives)=={"iScience","iWeight","iCut"}
    sci,w,cut=(archives[k] for k in ("iScience","iWeight","iCut"))
    assert sci["pid"]==cut["pid"]=="ADP.2016-08-09T11:09:49.561"
    assert all((work/row["file"]).stat().st_size==row["bytes"] for row in archives.values())
    helpers["association"](work/"i-datalink.xml",sci,w)
    cut_file=pinned(work/cut["file"],cut["sha256"])
    grids=helpers["get_grids"](root)
    i,geometry=helpers["sample"](pinned(work/sci["file"],sci["sha256"]),pinned(work/w["file"],w["sha256"]),
                                  cut_file,grids,sci,w,"i_SDSS")
    red_cut=root/"BKL046-M20-VPHAS-Centro-Catalografico-20261209"/"r.fits"
    hdr=fits.getheader(cut_file)
    red=fits.getheader(pinned(red_cut,"afc855c5beb2978adc88f994cd494a90708e5b090f52871841fc38aea68f820c"))
    utc=hdr["DATE-OBS"]
    elapsed=float(abs((Time(utc)-Time(red["DATE-OBS"])).to_value(u.min)))
    assert elapsed<=115
    with gzip.open(pinned(source/"campioni.csv.gz","748873203cd7a2a0e2c4a33c8b715e63549ddba96149115a0b4369e0bf75556a"),"rt",newline="") as stream:
        samples={key:[] for key in grids}
        for row in csv.DictReader(stream):
            samples[row["group"]].append(row)
    thresholds=(1,90,100)
    grouped={}
    data=io.StringIO(newline="")
    writer=csv.writer(data,lineterminator="\n")
    writer.writerow(["group","gridIndex","ccd","x","y","fourFinite","conf00","conf01","conf10","conf11"])
    for key,grid in grids.items():
        prior=samples[key]
        ir=i[key]
        assert [int(r["gridIndex"]) for r in prior]==list(range(grid.size))
        both=np.asarray([r["ha_fourFinite"]==r["r_fourFinite"]=="1" for r in prior])
        common=both&ir["valid"]
        conf_hr=np.asarray([min(int(r[f"{role}_conf{j}"]) for role in ("ha","r") for j in ("00","01","10","11")) for r in prior])
        conf_i=ir["confidence"].min(axis=1)
        grouped[key]=dict(samples=grid.size,pairFinite=int(both.sum()),tripleFinite=int(common.sum()),
                          pairByThreshold={str(t):int((both&(conf_hr>=t)).sum()) for t in thresholds},
                          tripleByThreshold={str(t):int((common&(conf_hr>=t)&(conf_i>=t)).sum()) for t in thresholds})
        for n in range(grid.size):
            row=prior[n]
            ra,dec=f"{grid[n].ra.deg:.12f}",f"{grid[n].dec.deg:.12f}"
            assert (ra,dec)==(row["raDeg"],row["decDeg"])
            writer.writerow([key,n,ir["det"][n],*ir["pixel"][n],int(ir["valid"][n]),*ir["confidence"][n]])
    encoded=data.getvalue().encode()
    compressed=gzip.compress(encoded,compresslevel=9,mtime=0)
    assert gzip.decompress(compressed)==encoded
    with table.open("xb") as stream:
        stream.write(compressed)
    report=dict(schema="BKL046_M20_VPHAS_TRIFID_THREE_BAND_SUPPORT_V1",groups=grouped,geometry=geometry,
                date=utc,minutesFromR=elapsed,sourceProduct=sci["pid"],weightProduct=w["pid"],archiveMembers=archives,
                archivedIConfidenceSha256=sha256(compressed).hexdigest(),
                photometricContinuumQualified=False,nativeExecutions=0,scientificClosures=0)
    with out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,indent=2,sort_keys=True,allow_nan=False)
        stream.write("\n")


if __name__=="__main__":
    main(*(Path(v) for v in sys.argv[1:]))
