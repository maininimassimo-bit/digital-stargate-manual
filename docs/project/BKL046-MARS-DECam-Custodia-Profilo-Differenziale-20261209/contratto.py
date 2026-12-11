"""Describe pre-launch profile evidence; live export hashes are post-launch facts."""

import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from collaudo import DESCRIPTOR_SHA, PLAN_SHA, ROOT, digest, exercise_profile, pinned


def main(output):
    profile_root = Path(os.environ["APPDATA"]) / "Pleiades"
    if os.environ["COMPUTERNAME"].upper() != "DSG-SHARED" or not profile_root.is_dir():
        raise ValueError("DECAM_PROFILE_HOST")
    historical = json.loads(pinned(Path("O:/BKL046-MARS-DECam-Gaia-slot-v1/riscontro-profilo.json"),
                                  "ed7d73f55d7a9d05dc8f7fb5622d57528eb1ab61a3e14198ee836ba543ef1546"))
    plan = json.loads(pinned(ROOT / "BKL046-MARS-DECam-Piano-Differenziale-20261209/piano.json", PLAN_SHA))
    descriptor = json.loads(pinned(Path("O:/BKL046-MARS-DECam-descrittore-Gaia-v3/"
                                       "descrittore-candidato-Gaia-v3.json"), DESCRIPTOR_SHA))
    historical_hashes = historical["existingSettingsSha256"]

    def ordinary_hashes():
        paths = {path.name: path for path in profile_root.glob("*.settings")}
        return {name: digest(path.read_bytes()) for name, path in paths.items()}

    ordinary = ordinary_hashes()
    static = exercise_profile(plan, descriptor)
    if ordinary_hashes() != ordinary:
        raise ValueError("DECAM_PROFILE_ORDINARY_SETTINGS_DRIFT_DURING_READ")
    evidence = {
        "schema": "BKL046_DECAM_ORION_PROFILE_PREFLIGHT_V1",
        "slot": plan["isolatedSlot"], "planSha256": PLAN_SHA,
        "settingsSha256": static["settingsSha256"],
        "configuredGaiaSha256": static["configuredGaiaSha256"],
        "factoryCatalogSha256": static["installedFactorySha256"],
        "fragmentSha256": static["fragmentSha256"],
        "spectralBinding": descriptor["spectralBinding"],
        "ordinarySettingsObservedSha256": ordinary,
        "ordinarySettingsPriorSha256": historical_hashes,
        "ordinarySettingsChanged": sorted(name for name in set(ordinary) | set(historical_hashes)
                                           if ordinary.get(name) != historical_hashes.get(name)),
        "slotFileAbsent": historical["settingsSlotFile"] not in ordinary,
        "requiredAttestationsAfterStart": ["GaiaConfiguredPathsReadback", "FilterBaselineExportReadback",
                                          "FilterMergedExportReadback", "OriginalProcessProfileConfirmation"],
        "productionQualified": False,
        "admissionRequested": False,
    }
    with output.open("x", encoding="ascii") as file:
        json.dump(evidence, file, sort_keys=True, indent=2)
        file.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
