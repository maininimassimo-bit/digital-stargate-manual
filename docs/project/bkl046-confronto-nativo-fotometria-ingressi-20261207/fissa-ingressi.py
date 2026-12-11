"""Freeze and verify the data inputs for a future native photometric comparison."""
from hashlib import file_digest, sha256
import csv
import gzip
from io import StringIO
import json
from pathlib import Path
import re
import sys


ORION = "BKL046-ZTF-Orion-Poisson-GLS-20261207/fonti"
WIDE = "BKL046-ZTF-M20-Censimento-Regione-Ampia-20261207"
RECOVERED = "BKL046-ZTF-M20-Recupero-IRSA-Alternativo-20261207"
ORION_REPORT = "BKL046-ZTF-Orion-PSF-Stelle-Reali-20261207/riscontro.json"
M20_PACKS = (
    (WIDE, "altre-visite", "acquisizione-42arcmin.json", "6144dddec0c94d7afa5cd8f33f4a3fb325cd09b8f673452ed051e07d1e6710d2"),
    (WIDE, "altre-visite", "recupero-42arcmin.json", "e02df7fd1b6d50cf3b30662340c59288a82f55ea2ea8e4099807e5aad428848a"),
    (RECOVERED, "visite", "acquisizione-43-44arcmin.json", "f5650d8dbb11fcf4180065584a77b772f7368d1d2112e2d01b9066593c4f745d"),
    (RECOVERED, "visite-aggiunte", "acquisizione-44-46arcmin.json", "4d2f9abb2eed5f3d6daeb24acbd0f2b6c90f1fd2010fdea33cac11c451fd7e4a"),
    (RECOVERED, "visite-finali", "acquisizione-47-50arcmin.json", "61896084a6d7d3f55c5963a8ac5a084b943f5ff5c186327ea54ace6d88871682"),
    (RECOVERED, "ultima-visita", "acquisizione-ultima.json", "8f034d55687acce7325f893c914bf2bbde24fbf82d5c88cd1d32170a0f3ee960"),
)
FIRST = "20190620354757"
FIRST_PINS = {
    "sciimg": "ac8910bacebc907e4b1e32ac917a108d78ebb6455afd3d1f59907fb08675fa3b",
    "mskimg": "eed79c4b8e0720e52494d59718f5dcc085c44db9a163b5efb2f17535235ebfba",
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(root, relative, expected):
    raw = (root / relative).read_bytes()
    require(sha256(raw).hexdigest() == expected, "SOURCE_PIN:" + relative)
    return raw


def check_exposure(root, relative, expected):
    path = root / relative
    with path.open("rb") as stream:
        archive_sha = file_digest(stream, "sha256").hexdigest()
    require(archive_sha == expected, "EXPOSURE_PIN:" + relative)
    read = gzip.open if path.suffix == ".gz" else open
    with read(path, "rb") as image:
        first = image.read(2880)
        require(first.startswith(b"SIMPLE  =") and len(first) == 2880, "FITS_HEADER:" + relative)
        content = sha256(first)
        size = len(first)
        for block in iter(lambda: image.read(1 << 20), b""):
            content.update(block)
            size += len(block)
        require(size % 2880 == 0, "FITS_BLOCK_BOUNDARY:" + relative)
    return dict(relativePath=relative, archiveSha256=archive_sha,
                fitsSha256=content.hexdigest(), fitsBytes=size)


def register(mapping, key, leaf, role_path, pin, field):
    reference, role = key
    require(re.fullmatch(r"[0-9]{14}", reference) and role in ("sciimg", "mskimg"),
            "EXPOSURE_ID")
    prefix = f"ztf_{reference}_{field}_zr_c08_o_q1_{role}.fits"
    require(leaf in (prefix, prefix + ".gz"), "EXPOSURE_NAME")
    require(key not in mapping, "DUPLICATE_IMAGE")
    mapping[key] = (role_path + "/" + leaf, pin)


def assemble_field(root, mapping, pairs, ids, positions, total, catalogue):
    visits = {visit for pair in pairs for visit in pair}
    require(len(visits) == 2*len(pairs) and len(ids) == total
            and set(mapping) == {(visit, role) for visit in visits for role in ("sciimg", "mskimg")},
            "FIELD_SUPPORT")
    require(ids <= positions.keys(), "CATALOG_SUPPORT")
    partitions = {}
    for axis, coordinate in (("ra", 0), ("dec", 1)):
        ranked = sorted(ids, key=lambda identifier: (positions[identifier][coordinate], identifier))
        half = len(ranked)//2
        interleaved = (ranked[1::2], ranked[::2]) if total % 2 else (ranked[::2], ranked[1::2])
        for method, (a, b) in (("blocked", (ranked[:half], ranked[half:])), ("interleaved", interleaved)):
            require(len(a) == half and not set(a).intersection(b) and set(a+b) == ids,
                    "PARTITION_SUPPORT")
            partitions[f"{method}-{axis}"] = [
                dict(training=a, held=b), dict(training=b, held=a)]
    images = {visit: {role: check_exposure(root, *mapping[visit, role])
                      for role in ("sciimg", "mskimg")} for visit in sorted(visits)}
    return dict(pairs=pairs, sharedStars=total, partitions=partitions, exposures=images,
                stars={key: positions[key] for key in sorted(ids)}, catalogue=catalogue)


def assemble(root):
    orion_catalogue = ORION + "/ps1.csv"
    orion_pin = "98b85bc4c4ccfad644f0db1cec28b6ba984c7e6acba714350ad05bd5a76008b3"
    catalog = list(csv.DictReader(StringIO(pinned(root, orion_catalogue, orion_pin).decode("utf-8-sig"))))
    positions = {row["objID"]: [float(row["raMean"]), float(row["decMean"])] for row in catalog}
    require(len(positions) == len(catalog) == 2000, "ORION_CATALOGUE")
    profile = json.loads(pinned(root, ORION_REPORT,
                               "54ebcd8844687a58f7118787c1e58acc1e4680059a21e63e0527cd02a752b0d6"))
    pairs = [row["visits"] for row in profile["pairs"]]
    orion_ids = set.intersection(*({star["id"] for star in row["measurements"]} for row in profile["pairs"]))
    inputs = {}
    roster = json.loads(pinned(root, ORION + "/acquisizione-v3.json",
                               "89d7b856c9d2c24017503382e4aa2102ae81da54da2e4b3d4f5131100e70254a"))
    visits = {visit for pair in pairs for visit in pair}
    for obj in roster["inputs"]:
        if obj["field"] == "Orion" and obj["referenceId"] in visits:
            role = {"science": "sciimg", "mask": "mskimg"}[obj["role"]]
            register(inputs, (obj["referenceId"], role), obj["path"], ORION + "/ritagli", obj["sha256"], "000408")
    orion = assemble_field(root, inputs, pairs, orion_ids, positions, 79,
                           dict(relativePath=orion_catalogue, sha256=orion_pin))
    m20_catalogue = WIDE + "/ps1.csv"
    m20_pin = "f1c3587bc33f4c4614dde2f6bafeae09d9a9f1177eaed95d178c49966af645c8"
    m20_rows = list(csv.DictReader(StringIO(pinned(root, m20_catalogue, m20_pin).decode("utf-8-sig"))))
    m20_positions = {row["objID"]: [float(row["raMean"]),float(row["decMean"])] for row in m20_rows}
    census = json.loads(pinned(root, WIDE + "/riscontro.json",
                              "919c3c30a6390defda76b69f6498f796ae024787dfdee6b41796cc1297fea9b9"))
    positions_used = {row["id"]: [row["ra"], row["dec"]] for row in census["broad"]["isolatedStars"]}
    profile = json.loads(pinned(root, RECOVERED + "/riscontro.json",
                               "f7ced88d7603d03aa7579f1f71a092b392cf7c62a95aab5895a48acd92b2babe"))
    pairs = [row["visits"] for row in profile["pairs"]]
    m20_ids = set.intersection(*(set(row["measurements"]) for row in profile["pairs"]))
    require(all(identifier in m20_positions and positions_used[identifier] == m20_positions[identifier]
                for identifier in m20_ids), "M20_CATALOGUE_COORDINATES")
    inputs = {(FIRST, role): (WIDE + f"/prima-visita-{role}.fits.gz", pin) for role, pin in FIRST_PINS.items()}
    for parent, subdir, index, pin in M20_PACKS:
        for obj in json.loads(pinned(root, parent + "/" + index, pin)):
            if "file" in obj:
                register(inputs, (obj["ref"], obj["kind"]), obj["file"], parent + "/" + subdir,
                         obj["sha256"], "000282")
    m20 = assemble_field(root, inputs, pairs, m20_ids, positions_used, 30,
                         dict(relativePath=m20_catalogue, sha256=m20_pin))
    return dict(schema="BKL046_NATIVE_PHOTOMETRY_DATA_MANIFEST_V1",
                orion=orion, m20=m20, nativeAdmissionRequested=False,
                nativeLaunchAllowed=False, scientificClosures=0)


if __name__ == "__main__":
    result = assemble(Path(sys.argv[1]))
    raw = (json.dumps(result, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()
    target = Path(sys.argv[2])
    if len(sys.argv) == 4 and sys.argv[3] == "--verify":
        require(target.read_bytes() == raw, "MANIFEST_CHANGED")
    else:
        require(len(sys.argv) == 3, "UNEXPECTED_ARGUMENTS")
        with target.open("xb") as stream:
            stream.write(raw)
    print(sha256(raw).hexdigest())
