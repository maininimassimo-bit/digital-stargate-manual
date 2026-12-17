"""Rebuild the differential entry with the profile exchange on the same pipe."""

from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCES = {
    ROOT / "BKL046-MARS-DECam-Ingresso-Nativo-Differenziale-20261209/finali/libreria.js":
        "4893de0c2a19a4982c8efd86594fd60d8c09cf31c97412f64c533267a81ff888",
    Path("O:/BKL046-MARS-DECam-Gaia-ingresso-v1/configura-gaia.js"):
        "b6bbbacb90c4c98796a392c3c4199efd048d28b5a4f08e8e0fef28b052cc9aa1",
    ROOT / "BKL046-MARS-DECam-profilo-XSPD-20261203/profilo.js":
        "50c03f438417fa8f8e8cbb3bedc97a461d11c91f84f69ae4f31a174c65318e19",
    ROOT / "BKL046-MARS-DECam-profilo-PJSR-20261203/ingresso-profilo.js":
        "0b486afbef4908337f6ed7f4dd81b86bad946e8ff351d53a0daa9e42a4fa433b",
}


def main(output):
    source = []
    for path, want in SOURCES.items():
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != want:
            raise ValueError(f"DECAM_PROFILE_SOURCE_PIN:{path.name}")
        source.append(raw.decode("utf-8-sig"))
    differential, gaia, xspd, client = source
    own = (HERE / "ingresso.js").read_bytes()
    components = (differential.split("function runDecamDifferentialEntry(", 1)[0], gaia, xspd,
                  client.split("function runDecamPjsrEntry(", 1)[0], own.decode("utf-8"))
    bundle = ("\n\n".join(piece.strip() for piece in components) + "\n").encode("utf-8")
    output.mkdir()
    (output / "libreria.js").write_bytes(bundle)
    evidence = {"librarySha256": sha256(bundle).hexdigest(), "entrySha256": sha256(own).hexdigest(),
                "sourceSha256": {path.name: pin for path, pin in SOURCES.items()},
                "pixInsightStarted": False, "admissionRequested": False, "reviewed": False}
    (output / "manifest.json").write_text(json.dumps(evidence, indent=2, sort_keys=True) + "\n",
                                          encoding="ascii", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
