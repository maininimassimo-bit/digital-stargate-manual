"""Freeze the Orion review subject from independently reread GitHub bytes."""

import base64
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent
REPO = "maininimassimo-bit/digital-stargate-manual"
SOURCES = {
    "Piano-Differenziale": ("b3027d6a55634af71e24f41562f85ca45d97b699", (
        ("piano.json", "plan/piano.json", "44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a"),)),
    "Ingresso-Nativo-Differenziale": ("9522e62e210c0cce893d29203a7b4b574628992f", (
        ("finali/libreria.js", "pjsr/libreria.js", "4893de0c2a19a4982c8efd86594fd60d8c09cf31c97412f64c533267a81ff888"),
        ("finali/manifest.json", "pjsr/manifest.json", "cac5253a33e7f7b319fda9401d4cf6c2fc265f6e921fd6c2f2ea24e9523c22ca"))),
    "Padre-Differenziale": ("f7474f59ab26f22ff154ecfb1bf959140dce7f31", (
        ("padre.py", "parent/padre.py", "f62c2da1d04881b1814fce6271741f0b74b07f63025052bb4096f24709a5882c"),
        ("artefatti_integrati.py", "parent/artefatti_integrati.py", "3499220153dc646792a4e71bc26610787d5c2f6e412ee0538c92885bf10a56fe"),
        ("riscontro.json", "test/integrato.json", "303691de4081081a699b891999a8a9f71583a3a1bf596b47bc3191dd0f8041e6"))),
    "Pipe-PJSR-Differenziale": ("4b611bb1ccfa837405e4c449101220ba40b5fbe9", (
        ("server.py", "parent/server.py", "b9e145afd5a45cb25b96249d909efb7bfb52a660dcec3e2c58391eac2e8decfb"),)),
    "Pubblicazione-Differenziale": ("5a2877413a0f3111e7ae5d441792e3ff849cc327", (
        ("pubblica.py", "parent/pubblica.py", "82a90b602542db1a700f312baa8ee38c0abb75c8915b297c194f2a5d1f8b0199"),)),
    "Trasporto-Differenziale": ("d2433ee02aa22c19f9a1c9e19021fef05a0cd021", (
        ("trasporto.py", "parent/trasporto.py", "a51ab7aeedf302441287a4fbee2b74aeaebd8c824fd70d2de6193bb46ac825af"),)),
    "Callback-Differenziale": ("2d73f19e439fa2d43f8bf975b993a3057d987ffe", (
        ("verifica_prodotto.py", "parent/verifica_prodotto.py", "37c5f6cde05704bc48529d7bab1c61e1bc8e95b47acc43d06d695f61a5406c8f"),)),
    "Custodia-Differenziale": ("3cf845aec414f1e385dc1d48799d7566c17a981d", (
        ("custodia.py", "parent/custodia.py", "723d9f9a804f35ad39579790203ba7f3db9a554450c86fc0f2b19cb5360a68a3"),
        ("verifica_xisf.py", "parent/verifica_xisf.py", "2718f158c560d349e24bacd99b6f52c12b1475ea360c1aea185634c85e8b1835"))),
}
ANALYSIS = (
    ("BKL046-MARS-MGC-Scala-Comune-20261209", "a887f1f183a37495bd2cb4dda90ca9702512ba88", (
        ("verifica.cjs", "analysis/verifica_scala.cjs", "0bd02ad3927a67b5158a21a91e583b4bc0e04135a3a29017862cb200216585ad"),)),
    ("BKL046-MARS-MGC-Differenziale-Bitstream-20261209", "77596d8e1e7875e7e67fa97521a89c9fa2db5853", (
        ("valuta.py", "analysis/valuta_bitstream.py", "a9c9e127c6db5ac9a436b87d03a90992c6e1fdb7c72fa8de64d0d03b65350d6e"),)),
)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def read_member(item):
    folder, commit, file, target, wanted = item
    local = (ROOT.parent / folder / file).read_bytes()
    remote_path = f"docs/project/{folder.lower()}/{file}"
    result = subprocess.run(["gh", "api", f"repos/{REPO}/contents/{remote_path}?ref={commit}"],
                            check=True, capture_output=True, timeout=30)
    record = json.loads(result.stdout)
    if record.get("encoding") != "base64" or record.get("type") != "file" or record.get("path") != remote_path:
        raise ValueError(f"Unexpected remote object: {remote_path}")
    raw = base64.b64decode("".join(record["content"].split()), validate=True)
    git_blob = sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()
    if raw != local or digest(raw) != wanted or git_blob != record["sha"] or len(raw) != record["size"]:
        raise ValueError(f"Pinned content differs: {remote_path}")
    return target, raw, {"commit": commit, "path": remote_path, "sha256": wanted, "bytes": len(raw), "gitBlob": git_blob}


def subject(metadata, files):
    plan = json.loads(files["plan/piano.json"])
    pjsr = json.loads(files["pjsr/manifest.json"])
    tested = json.loads(files["test/integrato.json"])
    if (plan["armOrder"] != ["original", "gradientOnly", "gradientAndSources"]
            or pjsr["buildSha256"] != digest(files["pjsr/libreria.js"])
            or pjsr["boundOperation"] != "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
            or tested["stagesReviewed"] != 3 or tested["filesRetainedUntilOriginalProcessExit"] != 12
            or not tested["admissionSimulated"] or tested["nativeExecutions"] != 0):
        raise ValueError("Invalid review subject lineage")
    output_bytes = 3*(2*80*1024**2 + 1024**2 + 32768 + 65536)
    input_bytes = sum(row["fitsBytes"] for row in plan["stages"].values())
    return {"schema": "BKL046_DECAM_ORION_DIFFERENTIAL_REVIEW_SUBJECT_V1",
            "operation": pjsr["boundOperation"], "members": metadata,
            "data": {"inputManifestSha256": plan["sourceManifestSha256"], "mars": plan["mars"]},
            "comparison": {"nativeModelUnitsMustBeVerified": True, "spfcCommonScaleMustBeVerified": True,
                           "nativeEvidenceRequired": True},
            "capacityLowerBoundsBytes": {"productsAndReplies": output_bytes,
                                         "withThreeStagedFITS": input_bytes+output_bytes},
            "requirementsOutstanding": ["signed launch mandate for these exact bytes",
                "production launcher and qualified R4 binding with live reservation",
                "independent ARB and RQ reviews", "verify deployed dependencies and scratch capacity",
                "PixInsight native test and scientific acceptance"],
            "launchAuthorized": False, "admissionRequested": False, "nativeExecutions": 0}


def main(output):
    groups = [(f"BKL046-MARS-DECam-{name}-20261209", commit, rows) for name, (commit, rows) in SOURCES.items()]
    groups.extend(ANALYSIS)
    jobs = [(folder, commit, *row) for folder, commit, rows in groups for row in rows]
    with ThreadPoolExecutor(max_workers=8) as pool:
        verified = list(pool.map(read_member, jobs))
    data = {target: raw for target, raw, _ in verified}
    meta = {target: details for target, _, details in verified}
    review = encode(subject(meta, data))
    output.mkdir()
    (output / "soggetto.json").write_bytes(review)
    data["soggetto.json"] = review
    archive = output / "fascicolo.zip"
    with ZipFile(archive, "x", compression=ZIP_DEFLATED, compresslevel=9) as bundle:
        for name, raw in sorted(data.items()):
            record = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            bundle.writestr(record, raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(archive) as bundle:
        if sorted(bundle.namelist()) != sorted(data) or any(bundle.read(name) != raw for name, raw in data.items()):
            raise ValueError("Round-trip package differs")
    receipt = {"membersVerifiedFromGitHub": len(meta), "subjectSha256": digest(review),
               "archiveSha256": digest(archive.read_bytes()), "nativeExecutions": 0}
    (output / "riscontro.json").write_bytes(encode(receipt))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
