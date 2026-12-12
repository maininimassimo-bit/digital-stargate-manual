from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, sys.argv[2])
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np


SEED = "BKL046-F656N-HH24-M76-NGC6888-20261205"
EXTENDED = "BKL046-F656N-NGC6888-censimento-DQ-20261205"
STAGES = "BKL046-F656N-NGC6888-stadi-DQ-20261205"
MDRIZ = "2ck18260i_mdz.fits"
MDRIZ_SHA = "8b100756d7907510481482a2cb7a2b0151b064c6703eb90dbe4f1506ce76f9cc"
REF_KEYS = ("IDCTAB", "D2IMFILE", "NPOLFILE", "MDRIZTAB")
GRID = np.array([(x, y) for x in (100, 1000, 2000, 3000, 3995)
                 for y in (100, 550, 1025, 1500, 1950)])


def load(path, expected):
    content = path.read_bytes()
    assert sha256(content).hexdigest() == expected
    return json.loads(content)


def verify(path, expected, size=None):
    if size is not None:
        assert path.stat().st_size == size
    with path.open("rb") as file:
        assert file_digest(file, "sha256").hexdigest() == expected


def inventory(directory):
    older_pin = "fc811b363749ea881d012bd2bd65d7a0f6d1ffc5f2e963ef2c6e4641498a9991"
    newer_pin = "64cadbe654648a8911e4820fa24811d8034b7f4bc6a8d249e450ecc3110eda3e"
    flc_pin = "1f79939b5024c5f806dd0799fb4be069a180002ab4cfbc209380b98b02993782"
    assoc_pin = "b2b913df6762ed22f8c1c93cb8c2bd14b587ac56c48f998532274aa89c21cef4"
    root = directory.parent
    stages = root / STAGES
    flt = {}
    for folder, pin in ((stages, older_pin), (directory, newer_pin)):
        for row in load(folder / "ingressi.json", pin)["files"]:
            name = row["filename"]
            if name.endswith("_flt.fits"):
                assert name[:9] not in flt
                flt[name[:9]] = (folder / name, row["sha256"], row["size"])
    flc = {}
    for row in load(root / EXTENDED / "ingressi.json", flc_pin)["files"]:
        exposure = row["root"]
        folder = {"seed": SEED, "additional": EXTENDED}[row["storage"]]
        flc[exposure] = (root / folder / f"{exposure}-flc.fits", row["sha256"], row["bytes"])
    visits = load(stages / "associazioni-a.json", assoc_pin)["visits"]
    assert set(flt) == set(flc) == {name for row in visits.values() for name in row["members"]}
    return visits, flt, flc


def distortion_inventory(hdus):
    result = []
    for hdu in hdus:
        if hdu.name not in ("D2IMARR", "WCSDVARR"):
            continue
        data = np.asarray(hdu.data, dtype=">f8")
        result.append({"extname": hdu.name, "extver": hdu.ver, "shape": list(data.shape),
                       "dataSha256": sha256(data.tobytes()).hexdigest()})
    return result


def do_exposure(exposure, visit, pairs):
    archives = {}
    with ExitStack() as stack:
        for stage, (path, expected, size) in pairs.items():
            verify(path, expected, size)
            hdus = stack.enter_context(fits.open(path, memmap=True))
            hdus.verify("exception")
            header = hdus[0].header
            assert header["ROOTNAME"].lower() == exposure and header["ASN_ID"].lower() == visit
            assert (header["INSTRUME"], header["DETECTOR"], header["FILTER"]) == ("WFC3", "UVIS", "F656N")
            assert header["MDRIZTAB"] == "iref$" + MDRIZ
            archives[stage] = (hdus, {"sha256": expected, "bytes": size,
                                     "referenceNames": {key: header[key] for key in REF_KEYS},
                                     "distortionArrays": distortion_inventory(hdus), "chips": {}})
        for index, chip in ((1, 2), (2, 1)):
            sky = {}
            for stage, (hdus, info) in archives.items():
                hdu = hdus["SCI", index]
                header = hdu.header
                assert hdu.shape == (2051, 4096) and header["CCDCHIP"] == chip
                wcs = WCS(header, fobj=hdus)
                assert wcs.has_celestial and wcs.has_distortion
                coords = wcs.all_pix2world(GRID, 0)
                assert np.isfinite(coords).all()
                sky[stage] = SkyCoord(coords[:, 0], coords[:, 1], unit="deg")
                info["chips"][str(chip)] = {
                    "wcsName": header.get("WCSNAME"),
                    "shape": list(hdu.shape),
                    "scienceHeaderSha256": sha256(header.tostring().encode("ascii")).hexdigest(),
                    "alternateWcsNames": {key: header[key] for key in header
                                          if key.startswith("WCSNAME") and len(key) == 8},
                }
            mas = sky["flt"].separation(sky["flc"]).mas
            archives["flc"][1]["chips"][str(chip)]["versusFltGridSeparationMas"] = {
                "median": round(float(np.median(mas)), 8), "maximum": round(float(np.max(mas)), 8),
            }
    return {stage: info for stage, (_, info) in archives.items()}


def main():
    directory = Path(sys.argv[1])
    visits, flt, flc = inventory(directory)
    table = directory / MDRIZ
    verify(table, MDRIZ_SHA, 118080)
    with fits.open(table, memmap=False) as hdus:
        hdus.verify("exception")
        data = hdus[1].data
        row = data[41]
        assert row["filter"] == "F656N" and row["numimages"] == 2
        fields = ("filter", "numimages", "crbitval", "driz_sep_bits", "final_bits",
                  "combine_type", "driz_cr", "driz_cr_snr", "driz_cr_scale")
        settings = {key: row[key].item() if isinstance(row[key], np.generic) else row[key] for key in fields}
    result = {}
    for visit, record in visits.items():
        assert all(p["mdrizRows"] == [42] for p in record["passes"][-2:])
        result[visit] = {
            exposure: do_exposure(exposure, visit, {"flt": flt[exposure], "flc": flc[exposure]})
            for exposure in record["members"]
        }
    report = {"mdriztab": {"filename": MDRIZ, "sha256": MDRIZ_SHA, "row": 42, "parameters": settings},
              "archivedGridZeroBasedXY": GRID.tolist(), "archiveInputs": result,
              "preDrizzleWcsProven": False, "replayExecuted": False}
    with Path(sys.argv[3]).open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, indent=2, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
