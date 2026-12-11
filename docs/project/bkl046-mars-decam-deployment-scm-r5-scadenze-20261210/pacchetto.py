"""Rebuild the deployment runtime against the reviewed operator timing inputs."""
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import runpy
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PREFIX = "BKL046-MARS-DECam-"
PREVIOUS = BASE / (PREFIX + "Pacchetto-Deployment-SCM-R5-20261210")
OLD_OPERATOR = PREFIX + "Pacchetto-SCM-V4-R5-20261210"
OPERATOR = PREFIX + "Pacchetto-SCM-R5-Scadenze-20261210"
OPERATOR_PIN = "3a48755453cb0d939bd313646219ebfd9e3f2ca9897c018693824fb448a904ce"


def build():
    builder = PREVIOUS / "pacchetto.py"
    # Load the historical verifier only after checking its exact bytes.
    from hashlib import sha256

    if sha256(builder.read_bytes()).hexdigest() != BUILDER_PIN:
        raise ValueError("DEPLOYMENT_BASE_BUILDER_PIN")
    prior = runpy.run_path(str(builder))
    digest, need, checked = (prior[key] for key in ("digest", "need", "checked"))
    prior["verify_external"]()
    manifest = checked(PREVIOUS / "manifest-runtime.json",
                       "64a4a5a89aa192478f54d124b3fc209d7af18e7ea2d24a9fabff3c3f05820ef2")
    archive = checked(PREVIOUS / "deployment-runtime.zip",
                      "71ce5d761482638fc2565cc53fcc8fc9c25c1cadbb19d11bbedb3c0856f32720")
    prior["verify"](manifest, archive)
    review = checked(BASE / OPERATOR / "manifest-installazione.json", OPERATOR_PIN)
    row = json.loads(manifest)
    with ZipFile(BytesIO(archive)) as source:
        files = {entry["path"]: source.read(entry["path"]) for entry in row["files"]
                 if not entry["path"].startswith(OLD_OPERATOR + "/")}
    files[f"{OPERATOR}/manifest-installazione.json"] = review
    for entry in json.loads(review)["files"]:
        leaf = entry["file"]
        need(PurePosixPath(leaf).parts == (leaf,) and "/" not in leaf and "\\" not in leaf
             and f"{OPERATOR}/{leaf}" not in files, "DEPLOYMENT_OPERATOR_MEMBER")
        files[f"{OPERATOR}/{leaf}"] = checked(BASE / OPERATOR / leaf, entry["sha256"])

    def replace(name, *pairs):
        member = PREFIX + name
        original = files[member]
        updated = original
        for before, after in pairs:
            literal = before.encode("ascii")
            need(updated.count(literal) == 1, f"DEPLOYMENT_PIN_NOT_UNIQUE {member}")
            updated = updated.replace(literal, after.encode("ascii"))
        files[member] = updated
        return digest(original), digest(updated)

    mandate = replace("Mandato-SCM-R5-20261210/mandato.cjs",
                      (OLD_OPERATOR, OPERATOR), (row["operatorReviewInputsSha256"], OPERATOR_PIN))
    custody = replace("Custodia-Deployment-R5-20261210/custodia-deployment.cjs", mandate)
    signer = replace("Lettore-Deployment-R5-20261210/firmatario.cjs", mandate, custody)
    owner = replace("Attestazione-Servizio-R5-20261210/collega.cjs", signer)
    entry = replace("Dispatch-Deployment-R5-20261210/emissione.cjs", owner)
    replace("Dispatch-Deployment-R5-20261210/dispatcher.py", entry, (OLD_OPERATOR, OPERATOR),
            ("cf99e666c213c38a161175e206611c73bed751d1b392d1e47390f42a6deaf9c9",
             digest(files[f"{OPERATOR}/controllo.py"])))
    row["operatorReviewInputsSha256"] = OPERATOR_PIN
    row["files"] = [{"path": name, "length": len(raw), "sha256": digest(raw)}
                    for name, raw in sorted(files.items())]
    manifest = prior["encode"](row)
    target = BytesIO()
    with ZipFile(target, "w") as out:
        for name, raw in sorted({"manifest.json": manifest, **files}.items()):
            item = ZipInfo(name)
            item.compress_type = ZIP_DEFLATED
            out.writestr(item, raw)
    archive = target.getvalue()
    prior["verify"](manifest, archive)
    return manifest, archive


BUILDER_PIN = "055d7e2be8c1ff5484e5baacbacc78bfd2c570123d9f3d18f174c6aa580c22a1"


if __name__ == "__main__":
    from hashlib import sha256

    manifest, archive = build()
    if build() != (manifest, archive):
        raise ValueError("DEPLOYMENT_RUNTIME_REBUILD_DRIFT")
    for name, raw in (("manifest-runtime.json", manifest), ("deployment-runtime.zip", archive)):
        target = HERE / name
        if target.exists():
            if target.read_bytes() != raw:
                raise ValueError(f"DEPLOYMENT_OUTPUT_DRIFT {name}")
        else:
            with target.open("xb") as stream:
                stream.write(raw)
        print(f"{name} {sha256(raw).hexdigest()}")
