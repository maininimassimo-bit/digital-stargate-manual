"""Specialize the pinned CAL-9560 renderer and ticket protocol for G191B2B."""
from hashlib import sha256
from pathlib import Path
import sys


ORIGINALS = {
    "source_factory.cjs": "103e39a1b22e10ace69d2c511d15d061500dfad5902619ae58741a56d13b138d",
    "ticket.cjs": "7b2f85330c835e5c559c596e5382e910be2c8a56dcbe9e2d188527025b27005a",
    "ticket-issuer.cjs": "35b18fe503cabc2ab9da371cffed8528ad2ce3c1994b753b6bdcc70ddbdff826",
}
FIXTURE = "5206a2839be5afc607b29aba869646f9334db583a6952afa16c955048d7c4e19"


def swap(code, old, new, count=1):
    if code.count(old) != count:
        raise ValueError(f"Different source around {old}")
    return code.replace(old, new)


def main(renderer, issuer, destination):
    for leaf, expected in ORIGINALS.items():
        path = (issuer if leaf == "ticket-issuer.cjs" else renderer) / leaf
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"Unverified {leaf}")
        source = raw.decode().replace("\r\n", "\n")
        source = swap(source, "BKL046_SATURATION_CAL9560_DSG_SHARED_001",
                      "BKL046_G191B2B_9661_DSG_SHARED_001")
        if leaf == "source_factory.cjs":
            source = swap(source, "BKL046_CAL9560_NATIVE_RENDER_CANDIDATE",
                          "BKL046_G191B2B_NATIVE_RENDER_CANDIDATE")
            source = swap(source, "BKL046_CAL9560_GENERATED_DESCRIPTOR_V1",
                          "BKL046_G191B2B_GENERATED_DESCRIPTOR_V1", 2)
            source = swap(source, "BKL046_CAL9560_NATIVE_RUNTIME",
                          "BKL046_G191B2B_NATIVE_RUNTIME", 2)
            source = swap(source, "'bootstrap.js','terminal.js'", "'bootstrap.js','terminale.js'")
            source = swap(source, "'adattatore.js','evaluate.js'", "'adattatore.js','valuta.js'")
            source = swap(source, "finishSaturationNumericalBootstrap", "finishG191B2BApertureBootstrap")
            old = "subject.operation==='BKL046_G191B2B_9661_DSG_SHARED_001'"
            source = swap(source, old, old + "&&\n    subject.inputManifestSha256==='" + FIXTURE + "'")
        else:
            source = swap(source, "BKL046_CAL9560_BOOTSTRAP_ROLE_TRUST_V1", "BKL046_G191B2B_BOOTSTRAP_ROLE_TRUST_V1")
            source = swap(source, "BKL046_CAL9560_BOOTSTRAP_TICKET_V1", "BKL046_G191B2B_BOOTSTRAP_TICKET_V1")
        with (destination / leaf).open("xb") as stream:
            stream.write(source.encode())


if __name__ == "__main__":
    main(*(Path(arg) for arg in sys.argv[1:]))
