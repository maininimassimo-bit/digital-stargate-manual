from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from math import hypot
from pathlib import Path
import runpy
import sys

CODE_SHA = "c275b936b3c5851ae90bc9d7c881812987b47b1f6bf8c9d3717fc3fec83313ff"
CONTROL_SHA = "cb46c7677d2dc9257e40c75e2f036c6b40deb9e623a62a0e51b108be1228a63b"
STELLAR_CODE_SHA = "8d14a444e8982151e6fc89fa847dafa98c366473fdb5a45417aa59e698bb3aaa"
CENSUS_SHA = "919c3c30a6390defda76b69f6498f796ae024787dfdee6b41796cc1297fea9b9"
FIRST = "20190620354757"
FIRST_SHA = {
    "sciimg": "ac8910bacebc907e4b1e32ac917a108d78ebb6455afd3d1f59907fb08675fa3b",
    "mskimg": "eed79c4b8e0720e52494d59718f5dcc085c44db9a163b5efb2f17535235ebfba",
}


def pinned(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected digest for {path.name}")
    return data


def wide_reader(q, inputs):
    def image(ref, kind):
        path, digest = inputs[ref, kind]
        data = pinned(path, digest)
        if data.startswith(b"\x1f\x8b"):
            data = q["gzip"].decompress(data)
        with q["fits"].open(q["BytesIO"](data)) as f:
            f.verify("exception")
            h = f[0].header
            if (h["CCD_ID"] != 8 or h["FIELDID"] != 282 or h["FILTER"] != "ZTF_r"
                    or abs(h["OBSJD"] - float(q["meta"][ref]["obsjd"])) > 2e-7
                    or min(h["NAXIS1"], h["NAXIS2"]) < 2400):
                raise ValueError("Unexpected M20 wide image")
            visit = q["visit"](ref)
            if kind == "sciimg" and ((h["CCDID"], h["QID"]) != (8, 1)
                                    or abs(h["MAGZP"] - visit["zpMag"]) > 1e-5):
                raise ValueError("Unexpected photometric reference")
            return f[0].data.copy(), h, q["WCS"](h).celestial
    return image


def main(folder, original, supplements):
    source = original / "fit-congiunto-stack.py"
    stellar_source = original / "stelle-orione.py"
    pinned(source, CODE_SHA)
    pinned(stellar_source, STELLAR_CODE_SHA)
    reference = json.loads(pinned(original / "riscontro-fit-congiunto.json", CONTROL_SHA))
    names = ("ritagli", "profondita.json", "metadati-2019.csv", "ps1.csv", "iniezioni-cieche.json",
             "psf", "posizioni-note.json", "bilineare.json", "composta.json", "stack.json")
    sys.argv[1:] = [str(original / n) for n in names]
    capture = StringIO()
    with redirect_stdout(capture):
        q = runpy.run_path(str(source))
    if json.loads(capture.getvalue()) != reference:
        raise ValueError("M20 blank-stamp control changed")
    stellar = runpy.run_path(str(stellar_source))
    np = q["np"]
    stars = [dict(id=s["id"], sky=[s["ra"], s["dec"]], r=s["ps1r"])
             for s in json.loads(pinned(folder / "riscontro.json", CENSUS_SHA))["broad"]["isolatedStars"]
             if hypot(s["dxArcsec"], s["dyArcsec"]) <= 21 * 60]
    if len(stars) != 31:
        raise ValueError("M20 expanded roster changed")
    manifest = pinned(folder / "acquisizione-42arcmin.json",
                      "6144dddec0c94d7afa5cd8f33f4a3fb325cd09b8f673452ed051e07d1e6710d2")
    recovery = pinned(folder / "recupero-42arcmin.json",
                      "e02df7fd1b6d50cf3b30662340c59288a82f55ea2ea8e4099807e5aad428848a")
    inputs = {(FIRST, kind): (folder / f"prima-visita-{kind}.fits.gz", digest)
              for kind, digest in FIRST_SHA.items()}
    packs = [(folder / "altre-visite", manifest), (folder / "altre-visite", recovery)]
    secondary = (
        ("visite", "acquisizione-43-44arcmin.json", "f5650d8dbb11fcf4180065584a77b772f7368d1d2112e2d01b9066593c4f745d"),
        ("visite-aggiunte", "acquisizione-44-46arcmin.json", "4d2f9abb2eed5f3d6daeb24acbd0f2b6c90f1fd2010fdea33cac11c451fd7e4a"),
        ("visite-finali", "acquisizione-47-50arcmin.json", "61896084a6d7d3f55c5963a8ac5a084b943f5ff5c186327ea54ace6d88871682"),
        ("ultima-visita", "acquisizione-ultima.json", "8f034d55687acce7325f893c914bf2bbde24fbf82d5c88cd1d32170a0f3ee960"),
    )
    for subdir, index, digest in secondary:
        packs.append((supplements / subdir, pinned(supplements / index, digest)))
    for directory, index in packs:
        for entry in json.loads(index):
            if "file" not in entry:
                continue
            leaf = entry["file"]
            ref, kind = entry["ref"], entry["kind"]
            expected = f"ztf_{ref}_000282_zr_c08_o_q1_{kind}.fits"
            if leaf not in (expected, expected + ".gz") or (ref, kind) in inputs:
                raise ValueError("Unexpected or duplicate archive member")
            inputs[ref, kind] = directory / leaf, entry["sha256"]
    if len(inputs) != 20:
        raise ValueError("Frozen wide visit objects incomplete")
    visits = {pair[side]["ref"]: pair[side] for pair in q["pairs"] for side in ("bright", "dark")}
    if len(visits) != 10 or any(ref not in visits for ref, _ in inputs):
        raise ValueError("Changed M20 visit roster")
    q.update(visit=visits.__getitem__, image_for=wide_reader(q, inputs))
    reports = {}
    for ref in sorted(visits):
        if all((ref, kind) in inputs for kind in ("sciimg", "mskimg")):
            reports[ref] = stellar["visit_measurements"](q, ref, stars)[0]
    summaries = []
    for pair in reference["pairs"]:
        first, second = sorted((pair["bright"], pair["dark"]))
        if first not in reports or second not in reports:
            summaries.append(dict(visits=[first, second], missing=[ref for ref in (first, second) if ref not in reports]))
            continue
        by_id = {}
        for star in stars:
            a = reports[first][star["id"]]
            b = reports[second][star["id"]]
            if a["status"] == b["status"] == "ok":
                by_id[star["id"]] = dict(first=a["magnitudes"], second=b["magnitudes"], ps1r=star["r"])
        by_method = {}
        for method in ("empirical", "gaussian"):
            differences = np.array([s["second"][method] - s["first"][method] for s in by_id.values()])
            by_method[method] = stellar["metrics"](np, differences) if len(differences) else None
        summaries.append(dict(visits=[first, second], commonStars=len(by_id), measurements=by_id,
                              byMethod=by_method, enoughStarsForComparison=len(by_id) >= 20,
                              statuses={ref: dict(Counter(item["status"] for item in reports[ref].values()))
                                        for ref in (first, second)}))
    shared_sets = [set(pair["measurements"]) for pair in summaries if "measurements" in pair]
    return dict(schema="BKL046_M20_WIDE_CUTOUT_STELLAR_PSF_TRANSFER_V1", candidates=31,
                visitsVerified=len(reports), allFivePairs=len(shared_sets) == 5,
                completePairs=len(shared_sets), sharedAcrossCompletePairs=len(set.intersection(*shared_sets)) if shared_sets else 0,
                pairs=summaries, manifestSha256=sha256(manifest).hexdigest(), recoverySha256=sha256(recovery).hexdigest(),
                visitStarStatuses={r:dict(Counter(item["status"] for item in values.values()))
                                   for r, values in reports.items()}, blankControlReplayed=True,
                supplementalManifestDigests={name:digest for _, name, digest in secondary},
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])), indent=2, sort_keys=True, allow_nan=False))