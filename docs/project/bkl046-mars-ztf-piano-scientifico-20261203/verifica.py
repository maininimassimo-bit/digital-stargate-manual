from hashlib import file_digest, sha256
from pathlib import Path
import json
import sys
from zipfile import ZipFile


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def verify(store, plan_path, report):
    plan = json.loads(plan_path.read_bytes())
    require(plan["status"] == "REVIEW_DRAFT_NO_NATIVE_AUTHORITY", "Dossier scope")
    verified = {}
    local = {}
    for key, record in plan["inputs"].items():
        path = store / record["path"]
        readback = digest(path)
        require(readback == record["sha256"], f"Pin differs: {key}")
        size = path.stat().st_size
        require("byteLength" not in record or size == record["byteLength"], f"Byte length differs: {key}")
        verified[key] = {"sha256": readback, "byteLength": size}
        local[key] = path

    with ZipFile(local["pair"]) as package:
        acquisition = json.loads(package.read("acquisizione.json"))
    with ZipFile(local["curve"]) as primary, ZipFile(local["curveReplica"]) as duplicate:
        member = plan["inputs"]["curve"]["member"]
        curve = primary.read(member)
        require(curve == duplicate.read(member), "Archived filter replicas differ")
    geometry, pos, neg, dossier = (json.loads(local[key].read_bytes())
                                  for key in ("geometry", "positiveFixture", "negativeFixture", "uiDossier"))
    require(geometry["catalogSha256"] == verified["atlas"]["sha256"], "Geometry does not bind atlas")
    phases = {}
    fields = plan["domains"]
    for field in (fields["positive"], fields["negative"]):
        source = acquisition[field]
        require(source["ccd"] == fields["ccd"] and source["quadrant"] == fields["quadrant"], "Detector differs")
        pin_set = {}
        for role, suffix in (("science", "sci"), ("mask", "dq")):
            name = f"{field}-{suffix}.fits"
            path = store / "BKL046-MARS-ZTF-coppia-continua-v1-input" / name
            expected = source[role]
            require(digest(path) == expected["sha256"] and path.stat().st_size == expected["byteLength"],
                    f"FITS pin differs: {name}")
            pin_set[role] = {"sha256": expected["sha256"], "byteLength": expected["byteLength"]}
        field_geometry = geometry["fields"][field]
        require(field_geometry["fitsSha256"] == pin_set["science"]["sha256"], "Geometry field pin differs")
        channel = field_geometry["bands"][fields["channel"]]
        phases[field] = dict(input=pin_set, frame=source["surveyField"],
                             coveredSamples=channel["coveredGridPoints"],
                             eligibleTiles=sum(tile["withinScreen"] for tile in channel["fullTiles"]))
    require(phases[fields["positive"]]["coveredSamples"] == geometry["gridSamples"], "Orion loss of coverage")
    require(phases[fields["positive"]]["eligibleTiles"] == 2, "Orion eligible tile count differs")
    require(phases[fields["negative"]]["coveredSamples"] == 0, "M20 coverage differs")
    require(pos["syntheticFITS"] and pos["results"]["referenceStage"] == "POST_SPFC_BEFORE_MGC",
            "Wrong positive fixture scope")
    require(not neg["admittedRunVerified"] and neg["results"]["expectedRefusal"] ==
            "EXPECTED_REFUSAL_WITH_UNCHANGED_SNAPSHOTS", "Wrong negative fixture scope")
    require(not dossier["productionApproved"] and not dossier["nativeAdmissionRequested"],
            "Unexpected UI qualification status")
    result = dict(schema="BKL046_MARS_ZTF_SCIENTIFIC_DRAFT_READBACK_V1", draftSha256=digest(plan_path),
                  verifiedMaterials=verified, curveMemberSha256=sha256(curve).hexdigest(),
                  fields=phases, fieldGridSamples=geometry["gridSamples"],
                  scientificNativeLimitsStatus=plan["scientificNativeLimitsStatus"],
                  qualificationOfScientificSubject=False, admissionRequested=False, scientificClosures=0)
    with report.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, sort_keys=True, indent=2)
        f.write("\n")


if __name__ == "__main__":
    verify(*(Path(x) for x in sys.argv[1:]))
