"""Build a pending common-review subject from locally pinned sources."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
COMMON = r"K:\DigitalStarGate\pixinsight-coordination-20261114-r1"
OLD = "accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478"
BINARIES = ("coordinator.py", "original-parent-adapter.cjs", "handoff.cjs")


def digest(raw):
    return sha256(raw).hexdigest()


def emit(path, value):
    raw = (json.dumps(value, ensure_ascii=True, indent=2) + "\n").encode("ascii")
    with path.open("xb") as file:
        file.write(raw)
    return digest(raw)


def main(out):
    old_raw = (ROOT / "soggetto-r18-r2.json").read_bytes()
    assert digest(old_raw) == OLD
    old = json.loads(old_raw)
    current_raw = (ROOT / "CURRENT-r18-r2.proposto.json").read_bytes()
    assert digest(current_raw) == old["proposedCurrentSha256"]
    current = json.loads(current_raw)
    assert current["state"] == "DRAFT_REQUIRES_COMMON_ARB_RQ" and not current["reviews"]
    binaries = {leaf: digest((ROOT / "comune" / leaf).read_bytes()) for leaf in BINARIES}
    manifest = [{"Path": COMMON + "\\" + leaf, "Hash": binaries[leaf].upper()} for leaf in BINARIES[:2]]
    target = out / "MANIFEST-R4.proposto.json"
    current["manifestSha256"] = emit(target, manifest)
    current["offlineTests"] = 0
    current["archiveObserver"] = json.loads((ROOT / "pin-inventario-osservatore.json").read_bytes())
    current_pin = emit(out / "CURRENT.proposto.json", current)
    sources = [ROOT / "congela.py", ROOT / "padre-integrazione.py", ROOT / "witness.py", ROOT / "probe_common_owner_r3.cjs",
               ROOT / "pin-inventario-osservatore.json", ROOT / "persistent_launcher.cjs", ROOT / "reviewed_probe_package.cjs", ROOT / "probe_parent_channel_r2.cjs", ROOT / "coordinator_authority.cjs", ROOT / "PIANO-PROPOSTO.txt", *sorted((ROOT / "innesto").glob("*.py"))]
    subject = {
        "schema": "BKL046_R4_R18_COMMON_REVIEW_SUBJECT_R11",
        "participants": old["participants"],
        "previousSubjectSha256": "b76b590d875b586038b7ad5aaa818ee1063d33719a88aed6b81c2d00806e96b2",
        "baselineSha256": old["baselineSha256"],
        "candidateSha256": binaries,
        "proposedManifestSha256": current["manifestSha256"],
        "proposedCurrentSha256": current_pin,
        "launcherSourceSha256": {file.relative_to(ROOT).as_posix():digest(file.read_bytes()) for file in sources},
        "evidenceCommits": ["327587cc531cdd3a9e917c0a73c2c33b0417c244",
                            "7c9770cc491e9d7ebd73a44e0c57ba1ab3f580d4",
                            "be47aa2212dac564ca01b60e40db87c634287dc8",
                            "79962cec230d249b56bb8cdb17437ffe3925b02b",
                            "3df68d5ff0be476f7a43b196ba1bc4221cd6e96b",
                            "68392b5dc7f4ddb68b1434cd3f63cc107eae78c6",
                            "bb04164790a8d90c48904b31d5b79082d785c4b0",
                            "c693bf9575086c0bfef5f974e653d55b45f46ab9",
                            "7a02fec0fa941aee3b1becf52f26975332465c42",
                            "8f70753df120b6b4d79e548193938fe95931cbed",
                            "75bc725e1f9dd08305cd690f33d026377633e6d5",
                            "84f9e2424452c8450bb4d54a03482f39effddb0a",
                            "2adbd3b6f41518e1f67e5094e5173d7a45d4949b",
                            "27896abfe72f52d97f4fe3d2c765e7b77773d414",
                            "ad7624685fc19aa9e6fff83e32697c0baff62217"],
        "deploymentAuthorized": False,
        "signedReviewsProduced": False,
    }
    print(emit(out / "soggetto.json", subject))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
