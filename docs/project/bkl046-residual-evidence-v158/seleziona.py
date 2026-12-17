"""Select the nearest MDW DR1 field centers before using intensities."""
import csv
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from urllib.parse import urljoin, urlsplit


def check(path, expected):
    with path.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == expected, path


def geometry(volume, deps):
    program = volume/"BKL046-IC1805-IGAPS-campi-riservati-v1/verifica.py"
    check(program,"609bb81d205c28432ca666de08ab69ceb4037e8b412b5c8dc0aec42ad92a8906")
    source, marker, _ = program.read_text(encoding="utf-8").partition("    epochs =")
    assert marker
    gaia = volume/"BKL046-IC1805-Gaia-v1"
    capture = volume/"BKL046-IC1805-fondo-posizione-v1/ingressi/capture/HeartNebula.zip"
    frame = volume/"BKL046-IC1805-fondo-riferimento-v1/protocollo.json"
    args = sys.argv
    try:
        sys.argv = [str(program),str(deps),"unused","unused","unused","unused",
                    str(frame),str(gaia/"riscontro.json"),str(capture),"unused","unused"]
        scope = {"__name__":"verified_geometry"}
        exec(compile(source+"    return locals()\n",str(program),"exec"),scope)
        return scope,scope["main"]()
    finally:
        sys.argv=args


def main():
    root,volume,deps,output=map(Path,sys.argv[1:])
    scope,ctx=geometry(volume,deps)
    numpy, coord = scope["np"],scope["SkyCoord"]
    sky=ctx["sample_sky"].icrs
    mean=sky.cartesian.xyz.value.mean(axis=1)
    center=coord(x=mean[0],y=mean[1],z=mean[2],representation_type="cartesian",frame="icrs")
    pin="ad7346ee5ddb0ee1d342bf633ff861551d5b34be28d5a7a5ca646c1aa73ae33c"
    path=root/"campos.csv"
    check(path,pin)
    with path.open(newline="",encoding="utf-8-sig") as stream:
        rows=list(csv.DictReader(stream))
    centers=coord([15*float(row["RA(hours)"]) for row in rows],
                  [float(row["DEC(degrees)"]) for row in rows],unit="deg")
    near = numpy.argsort(centers.separation(center).deg,kind="stable")[:4]
    chosen=[]
    for i in near:
        entry=rows[i]
        distance=centers[i].separation(sky).deg
        urls={key:urljoin("https://mdw.astro.columbia.edu/",entry[key])
              for key in ("Calibrated","Star-Removed")}
        assert all(urlsplit(url).hostname=="mdw.astro.columbia.edu" for url in urls.values())
        chosen.append(dict(field=entry["Field"], centerDegrees=[float(centers[i].ra.deg),float(centers[i].dec.deg)],
                           centerDistanceDegrees=float(centers[i].separation(center).deg),
                           maxDistanceToSampleDegrees=float(distance.max()), urls=urls))
    result=dict(schema="BKL046_IC1805_MDW_FIELD_SELECTION_V1",indexSha256=pin,indexRows=len(rows),
                scienceCenter=[float(center.spherical.lon.deg),float(center.spherical.lat.deg)],
                sampledCells=192, candidates=chosen)
    with output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,indent=2,sort_keys=True)
        out.write("\n")
    print(json.dumps(result))


if __name__=="__main__":
    main()
