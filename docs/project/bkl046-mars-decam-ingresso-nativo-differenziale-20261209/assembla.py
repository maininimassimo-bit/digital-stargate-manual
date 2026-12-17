"""Assemble the candidate PJSR library without an automatic entry point."""

from hashlib import sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
OLD = Path("O:/")
NATIVE = {
    "BKL046-MARS-DECam-produttore-ponte-v347/gaia-guard.js":
        "0cb252bd4ba3ee67fae63feeb32ebc008b50bf38d50c18e637fbaf780171b5aa",
    "BKL046-MARS-DECam-XISF-integrita-v1/spfc.js":
        "9833a8806ef65f286285be9fffc2545a50989a66c9f6a16fe600a311c1b6dc62",
    "BKL046-MARS-DECam-XISF-integrita-v1/rileggi-spfc.js":
        "7173679dde8f9a81276b559d2a48baef6cc7261ce77302ad01256b7cdd3e210f",
    "BKL046-MARS-DECam-XISF-integrita-v1/calibra.js":
        "ba863cac408d891b2a4ec8da4950e797140ab80903d58a93ed5080bf5bd73867",
    "BKL046-MARS-DECam-MGC-riscontro-v1/configura-mgc.js":
        "2a5968ef55f32f620df4c9b47d91d3fa2038ea5edbf810c8f9ae2377a4d6bcc1",
    "BKL046-MARS-DECam-MGC-riscontro-v1/rileggi-modello.js":
        "724dd32c54b193b5bdeab9f52d47b528149a60b9e0c3da845b3cbd55ee4adaa4",
    "BKL046-MARS-DECam-MGC-riscontro-v1/invoca.js":
        "e155079037149b84f3cf058bdd22dec6ebaea8b92e5d795888188c870029d17f",
    "BKL046-MARS-DECam-ricevute-PJSR-20261203/ricevute.js":
        "9d9c1d352814c43e70590e0999aa9628321b78b13cf0ddcb0aa136ad229fe385",
}
DIFFERENTIAL = {
    "BKL046-MARS-DECam-Artefatti-Differenziali-20261209/artefatti.js":
        "47bf837ba2b5e6537d6aa8d8ed6672655a250f2d0b761fdd86780e999de1ba07",
    "BKL046-MARS-DECam-Produttore-Differenziale-20261209/produttore.js":
        "57fd0a1f23d326f3a91b22b6be7c65781a5807f0d5c29325d7e611960ed54e5d",
    "BKL046-MARS-DECam-Pipe-PJSR-Differenziale-20261209/ponte.js":
        "86b5391b57b9276c2666213e80df3501d7c5d286c803a82eb283672eaff25e83",
}
WIRE = "BKL046-MARS-DECam-upload-PJSR-20261203/pipe-attestazione.js"
WIRE_SHA = "90fd53d7a59621a9fe71ed0e30d16313447cf517b7a2b68f991971b6085d52b0"


def load(file, pin):
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Fixed dependency differs: {file.name}")
    return raw.decode("utf-8-sig")


def main(output):
    source = load(OLD / WIRE, WIRE_SHA)
    start = source.index("function openDecamPjsrPipe(endpoint)")
    end = source.index("function runDecamPjsrStages", start)
    own = {name: (ROOT / name).read_bytes() for name in ("operazioni-native.js", "ingresso.js")}
    pieces = [load(OLD / name, pin) for name, pin in NATIVE.items()]
    pieces.extend(load(ROOT.parent / name, pin) for name, pin in DIFFERENTIAL.items())
    pieces.append(source[start:end])
    pieces.extend(raw.decode("utf-8-sig") for raw in own.values())
    bundle = ("\n\n".join(text.strip() for text in pieces) + "\n").encode()
    output.mkdir()
    (output / "libreria.js").write_bytes(bundle)
    result = {"buildSha256": sha256(bundle).hexdigest(), "bundleBytes": len(bundle), "sources": NATIVE | DIFFERENTIAL
              | {WIRE: WIRE_SHA} | {name: sha256(raw).hexdigest() for name, raw in own.items()},
              "boundOperation": "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001",
              "reviewed": False, "admissionRequested": False}
    (output / "manifest.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n",
                                          encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
