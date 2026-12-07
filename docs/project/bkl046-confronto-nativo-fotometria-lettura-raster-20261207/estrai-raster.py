"""Extract the archived FITS stamps and independent previous reference magnitudes."""
import json
from hashlib import sha256
from pathlib import Path
import sys
import warnings


def read_pin(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def main(root, output):
    sys.path.insert(0, str(root / "BKL046-ACS-WFC-runtime-7.2.0"))
    from astropy.io import fits
    from astropy.wcs import WCS, FITSFixedWarning
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    data = json.loads(read_pin(root / "BKL046-Confronto-Nativo-Fotometria-Ingressi-20261207/manifest.json",
                               "c7d371c17bef7610680c4d699d09b09e9d76bb9450360013f63d9eb4c838e272"))
    psf = json.loads(read_pin(root / "BKL046-Confronto-Nativo-Fotometria-PSF-20261207/parametri.json",
                              "737cf2d2783d3ee5320c587f03181c5cac5f8bee9bc1e6bf0e02d22adb876316"))
    refs = {
        "orion": ("BKL046-ZTF-Orion-PSF-Stelle-Reali-20261207/riscontro.json",
                  "54ebcd8844687a58f7118787c1e58acc1e4680059a21e63e0527cd02a752b0d6"),
        "m20": ("BKL046-ZTF-M20-Recupero-IRSA-Alternativo-20261207/riscontro.json",
                "f7ced88d7603d03aa7579f1f71a092b392cf7c62a95aab5895a48acd92b2babe"),
    }
    visits, expected = [], {}
    for field in ("orion", "m20"):
        report = json.loads(read_pin(root / refs[field][0], refs[field][1]))
        frozen = data[field]
        if [row["visits"] for row in report["pairs"]] != frozen["pairs"]:
            raise ValueError("PAIR_SCOPE")
        stars = sorted(frozen["stars"])
        for pair in report["pairs"]:
            measurements = pair["measurements"]
            if isinstance(measurements, list):
                measurements = {row["id"]: row for row in measurements}
            for ref, side in zip(pair["visits"], ("first", "second"), strict=True):
                inputs = frozen["exposures"][ref]
                model = psf["visits"][field][ref]
                arrays, projections = [], []
                for item in (inputs["sciimg"], inputs["mskimg"]):
                    path = root / item["relativePath"]
                    read_pin(path, item["archiveSha256"])
                    with fits.open(path) as hdus:
                        arrays.append(hdus[0].data.copy())
                        projections.append(WCS(hdus[0].header).celestial)
                stamp = model["empiricalPsf"]
                source = root / stamp["relativePath"]
                read_pin(source, stamp["sha256"])
                template = fits.getdata(source).astype(float).ravel().tolist()
                visit = dict(field=field, visit=ref, empirical=template, fwhm=model["fwhmPixels"],
                             zeroPoint=model["zeroPointMag"], saturation=model["saturation"], stars=[],
                             images={role: dict(width=int(array.shape[1]), height=int(array.shape[0]),
                                                sha256=inputs[kind]["fitsSha256"])
                                     for role, kind, array in zip(("science", "mask"), ("sciimg", "mskimg"),
                                                                  arrays, strict=True)})
                for key in stars:
                    sky = frozen["stars"][key]
                    x, y = (float(value) for value in projections[0].world_to_pixel_values(*sky))
                    mx, my = (float(value) for value in projections[1].world_to_pixel_values(*sky))
                    cx, cy = round(x), round(y)
                    mcx, mcy = round(mx), round(my)
                    coordinates = ((cx, cy), (mcx, mcy))
                    for array, (px, py) in zip(arrays, coordinates, strict=True):
                        if not (4 <= px < array.shape[1]-4 and 4 <= py < array.shape[0]-4):
                            raise ValueError("OUTSIDE_REFERENCE_STAMP")
                    visit["stars"].append(dict(id=key, scienceCenter=[cx,cy], maskCenter=[mcx,mcy],
                        offset=[x-cx, y-cy], maskOffset=[mx-mcx, my-mcy]))
                    expected[f"{field}/{ref}/{key}"] = measurements[key][side]
                visits.append(visit)
    if len(visits) != 14 or len(expected) != 616:
        raise ValueError("VISIT_STAR_SCOPE")
    for name, value in (("timbri.json", visits), ("riferimento.json", expected)):
        with (output / name).open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(value, stream, ensure_ascii=False, sort_keys=True, allow_nan=False)
            stream.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
