"""Check which archived ZTF footprints contain the SIMBAD M20 coordinate."""
from contextlib import redirect_stdout
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import sys

WIDE_DRIVER = "56abb715205d4d604bfde207e478b42a649df66e12fd5de74801ac35731fd8d8"
WIDE_RESULT = "f7ced88d7603d03aa7579f1f71a092b392cf7c62a95aab5895a48acd92b2babe"
PAIRS_RESULT = "fe6ae786aa8f8d09c35a13d3bb0be2985509445b66a3ee95938897224bdb4935"
SIMBAD_SEXAGESIMAL = ("18h02m42.0s", "-22d58m18s")


def checked(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path.name}")
    return raw


def main(census, initial, supplements, narrow, pairs, output):
    sys.path.insert(0, "O:/BKL046-ACS-WFC-runtime-7.2.0")
    from astropy.coordinates import SkyCoord
    from astropy.io import fits
    from astropy.wcs import WCS
    import numpy as np

    target = SkyCoord(*SIMBAD_SEXAGESIMAL, frame="icrs")
    audit = SkyCoord(269.86, -24.78, unit="deg", frame="icrs")

    def footprint(ref, image_shape, wcs):
        height, width = image_shape
        center = wcs.pixel_to_world((width - 1) / 2, (height - 1) / 2)
        x, y = wcs.world_to_pixel(target)
        px, py = float(x), float(y)
        require_finite = np.isfinite([px, py]).all()
        if not require_finite:
            raise ValueError("NONFINITE_WCS")
        return dict(ref=ref, dims=[width, height], centerIcrsDegrees=[float(center.ra.deg), float(center.dec.deg)],
                    centerSeparationDegrees=float(target.separation(center).deg), targetPixel=[px, py],
                    containsM20=bool(-.5 <= px < width - .5 and -.5 <= py < height - .5))

    wide = []
    def inspect_wide(q, visits):
        for ref in sorted(visits):
            image, _, wcs = q["image_for"](ref, "sciimg")
            wide.append(footprint(ref, image.shape, wcs))

    source = checked(supplements / "misura.py", WIDE_DRIVER).decode()
    historical = json.loads(checked(supplements / "riscontro.json", WIDE_RESULT))
    hook = '    q.update(visit=visits.__getitem__, image_for=wide_reader(q, inputs))'
    assert source.count(hook) == 1
    scope = dict(__name__="field_audit", observe=inspect_wide)
    exec(compile(source.replace(hook, hook + "\n    observe(q,visits)"), str(supplements / "misura.py"), "exec"), scope)
    argv = sys.argv
    try:
        with redirect_stdout(StringIO()):
            replay = scope["main"](census, initial, supplements)
    finally:
        sys.argv = argv
    assert replay == historical and len(wide) == 10

    roster = {}
    manifest_hashes = {}
    for name in ("acquisizione.json", "recupero.json", "recupero-finale.json", "recupero-maschere.json"):
        raw = (narrow / name).read_bytes()
        manifest_hashes[name] = sha256(raw).hexdigest()
        for row in json.loads(raw.decode("utf-8-sig")):
            if row["kind"] == "sciimg" and not row.get("unavailable"):
                assert row["ref"] not in roster
                roster[row["ref"]] = row
    assert set(roster) == {row["ref"] for row in wide}
    small = []
    for ref, row in sorted(roster.items()):
        raw = checked(narrow / row["file"], row["sha256"])
        data = gzip.decompress(raw) if raw.startswith(b"\x1f\x8b") else raw
        with fits.open(BytesIO(data), memmap=False) as files:
            h, pixels = files[0].header, files[0].data
            assert h["FIELDID"] == 282
            small.append(footprint(ref, pixels.shape, WCS(h).celestial))

    pairs_report = json.loads(checked(pairs, PAIRS_RESULT))
    points = np.array([position for row in pairs_report["candidates"] for position in row["positions"]])
    assert len(points) == 58
    separation = target.separation(SkyCoord(points[:, 0], points[:, 1], unit="deg", frame="icrs")).deg
    assert not any(row["containsM20"] for row in small + wide)
    report = dict(schema="BKL046_ZTF_FIELD282_IDENTITY_AUDIT_V1",
                  referenceM20=dict(authority="SIMBAD CDS", id="M 20", coordinateIcrsDegrees=[target.ra.deg,target.dec.deg]),
                  testCenterIcrsDegrees=[audit.ra.deg,audit.dec.deg], testCenterToM20Degrees=target.separation(audit).deg,
                  wideBaselineReplayExact=True, fieldId=282, narrowManifestSha256=manifest_hashes,
                  narrowFootprints=small, wideFootprints=wide, catalogPositions=len(points),
                  catalogSeparationFromM20Degrees=[float(separation.min()), float(separation.max())],
                  nativeExecutions=0, scientificClosures=0)
    with output.open("x", encoding="utf-8", newline="\n") as result:
        json.dump(report, result, sort_keys=True, indent=2, allow_nan=False)
        result.write("\n")


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))