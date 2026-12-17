"""Use the v2 renderer to supply the PJSR boundary test."""

import json
from pathlib import Path
import sys

from render import DESCRIPTOR_SHA, K_ARCHIVE, OPERATION, PLAN_SHA, canon, expected_material, pinned, render

here = Path(__file__).resolve().parent
root = here.parent
plan_file = root / "BKL046-MARS-DECam-Piano-Differenziale-20261209/piano.json"
plan = json.loads(pinned(plan_file, PLAN_SHA))
reference = Path("O:/BKL046-MARS-DECam-descrittore-Gaia-v3/descrittore-candidato-Gaia-v3.json")
descriptor = json.loads(pinned(reference, DESCRIPTOR_SHA))
archive = Path("U:/coordinatore-r4-bkl046")
assets = K_ARCHIVE / "BKL046-MARS-DECam-Custodia-FITS-20261209"
mars = archive / "MARS-DR2-download" / plan["mars"]["leaf"]
gaia = archive / "Gaia-DR3-SP-PixInsight-small-1.0.0"
scope = dict(operation=OPERATION, reservation="a0a00000-0000-4000-8000-000000000001", session=2, request="profile-fixture")
authority = {key: scope[key] for key in ("operation", "reservation", "session")} | {
    "descriptorSha256": PLAN_SHA, "currentSha256": "1"*64, "activeSha256": "2"*64, "originalSha256": "3"*64,
    "guardianPid": 111, "parentPid": 222, "callerPid": 333, "parentFiletime": "134400010000000001"}
old = root / "BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203"
result = render(plan_file=plan_file, library_file=here / "finali/libreria.js",
                review_file=root / "BKL046-MARS-DECam-Fascicolo-Differenziale-20261209/finali/soggetto.json",
                previous_descriptor=reference, scope=scope, authority=authority, nonce="8"*32,
                invocations={arm: "profile-" + arm for arm in plan["armOrder"]},
                directory=Path("O:/fixture") / scope["reservation"], scratch=K_ARCHIVE / "decam-scratch" / scope["reservation"],
                assets=assets, mars=mars, gaia=gaia, held_material=expected_material(plan, descriptor, assets, mars, gaia),
                settings_file=old / "settings-candidata.json", fragment_file=old / "decam-fragment.xspd")
payload = result["payload"].rsplit(b"\nrunDecamDifferentialEntry(", 1)[1].removesuffix(b");\n")
assert canon(json.loads(payload)) == payload
assert result["launcher"]["profileFragment"]["sha256"] == descriptor["spectralBinding"]["spectralFragmentSha256"]
sys.stdout.buffer.write(payload)
