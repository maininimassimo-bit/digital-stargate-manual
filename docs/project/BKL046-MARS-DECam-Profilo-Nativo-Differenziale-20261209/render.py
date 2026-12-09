"""Render the Orion PJSR startup material and exact target for a launch mandate."""

from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import UUID


OPERATION = "BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001"
PLAN_SHA = "44295affa83d40494c39610e7f807b8473bd4cce20658d47eb9d34fb2deee63a"
LIBRARY_SHA = "bdb18a2c039cf7a8ca95340954db7b9b30d5d47550a80a2758a8f9e03fcafef0"
REVIEW_SHA = "9501c2a3fe6090b5942b7ec6d7de555398abf609af764d553a7ff7268a84c35c"
DESCRIPTOR_SHA = "87de96a7244cae86df004de20f01e372c4c9ccc5421d292d11b8cec9c3fe5b32"
ARMS = ("original", "gradientOnly", "gradientAndSources")
K_ARCHIVE = Path(r"\\172.30.246.1\DSG-K-Work$\BKL046-archivi-scientifici")
PI = Path(r"C:\Program Files\PixInsight\bin\PixInsight.exe")
HEX = re.compile("[0-9a-f]{64}")
TOKEN = re.compile("[A-Za-z0-9._:-]{1,200}")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def canon(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")).encode("ascii")


def pinned(file, expected):
    data = file.read_bytes()
    need(sha256(data).hexdigest() == expected, f"DECAM_RENDER_PIN:{file.name}")
    return data


def pin(value):
    return type(value) is str and HEX.fullmatch(value) is not None


def check_launch_scope(scope, authority, nonce, invocations):
    fields = {"operation", "reservation", "session", "request"}
    expected_authority = {"operation", "reservation", "session", "currentSha256", "activeSha256",
                          "originalSha256", "guardianPid", "parentPid", "callerPid", "parentFiletime",
                          "descriptorSha256"}
    need(set(scope) == fields and scope["operation"] == OPERATION and set(authority) == expected_authority
         and type(scope["reservation"]) is str and str(UUID(scope["reservation"])) == scope["reservation"]
         and type(scope["session"]) is int and scope["session"] > 0
         and all(type(authority[k]) is type(scope[k]) and authority[k] == scope[k]
                 for k in ("operation", "reservation", "session"))
         and authority["descriptorSha256"] == PLAN_SHA
         and all(pin(authority[k]) for k in ("currentSha256", "activeSha256", "originalSha256"))
         and isinstance(scope["request"], str) and TOKEN.fullmatch(scope["request"])
         and isinstance(nonce, str) and re.fullmatch("[a-f0-9]{32}", nonce)
         and isinstance(authority["parentFiletime"], str) and re.fullmatch("[1-9][0-9]{0,19}", authority["parentFiletime"]),
         "DECAM_RENDER_SCOPE")
    pids = [authority[k] for k in ("guardianPid", "parentPid", "callerPid")]
    need(all(type(pid) is int and 0 < pid <= 0xffffffff for pid in pids) and len(set(pids)) == 3,
         "DECAM_RENDER_PROCESS_IDS")
    need(set(invocations) == set(ARMS) and all(isinstance(value, str) and TOKEN.fullmatch(value)
         for value in invocations.values()) and len(set(invocations.values())) == 3, "DECAM_RENDER_INVOCATIONS")


def material_record(path, reference):
    return {"path": path.as_posix(), "byteLength": reference["bytes"], "sha256": reference["sha256"]}


def expected_material(plan, descriptor, assets, mars, gaia):
    need(assets == K_ARCHIVE / "BKL046-MARS-DECam-Custodia-FITS-20261209" and mars.is_absolute()
         and mars.name == plan["mars"]["leaf"] and gaia.is_absolute(), "DECAM_RENDER_DATA_LOCATION")
    fits = {}
    for arm in ARMS:
        stage = plan["stages"][arm]
        fits[arm] = material_record(assets / stage["spfc"]["inputFits"], {
            "bytes": stage["fitsBytes"], "sha256": stage["spfc"]["inputFitsSha256"],
        })
    catalog = []
    for row in descriptor["gaiaDr3Sp"]:
        catalog.append(material_record(gaia / row["name"], {"bytes": row["byteLength"], "sha256": row["sha256"]}))
    need([Path(item["path"]).name for item in catalog] == plan["gaiaLeaves"], "DECAM_RENDER_GAIA_ROSTER")
    return {"fits": fits, "gaia": catalog, "mars": material_record(mars, plan["mars"])}


def render(*, plan_file, library_file, review_file, previous_descriptor, scope, authority, nonce,
           invocations, directory, scratch, assets, mars, gaia, held_material, settings_file, fragment_file):
    check_launch_scope(scope, authority, nonce, invocations)
    review = json.loads(pinned(review_file, REVIEW_SHA))
    plan = json.loads(pinned(plan_file, PLAN_SHA))
    library = pinned(library_file, LIBRARY_SHA)
    descriptor = json.loads(pinned(previous_descriptor, DESCRIPTOR_SHA))
    need(review["operation"] == OPERATION and plan["armOrder"] == list(ARMS), "DECAM_RENDER_REVIEW_SCOPE")
    need(directory.is_absolute() and directory.drive.upper() == "O:" and directory.name == scope["reservation"]
         and ".." not in directory.parts and scratch == K_ARCHIVE / "decam-scratch" / scope["reservation"],
         "DECAM_RENDER_WORK_DIRECTORIES")
    material = expected_material(plan, descriptor, assets, mars, gaia)
    need(canon(held_material) == canon(material), "DECAM_RENDER_CUSTODY_MATERIAL")
    settings_raw = pinned(settings_file, plan["settingsSha256"])
    settings = json.loads(settings_raw)
    need(canon(settings) == settings_raw and settings["spectralBinding"] == descriptor["spectralBinding"]
         and sha256(canon(settings["gaiaDr3Sp"])).hexdigest() == plan["configuredGaiaSha256"]
         and settings["consolePayloadRules"] == [], "DECAM_RENDER_PROFILE")
    fragment_pin = settings["spectralBinding"]["spectralFragmentSha256"]
    fragment = pinned(fragment_file, fragment_pin)
    profile = {"slot": plan["isolatedSlot"], "reservation": scope["reservation"], "descriptorSha256": PLAN_SHA,
               "settings": settings, "settingsSha256": plan["settingsSha256"],
               "configuredGaiaSha256": plan["configuredGaiaSha256"]}
    installed = descriptor["runtime"]["PixInsight.exe"]["sha256"]
    stages, inputs = {}, {}
    for arm in ARMS:
        row = plan["stages"][arm]
        fits = material["fits"][arm]
        output = (directory / row["spfc"]["outputXisf"]).as_posix()
        stages[arm] = {"invocation": invocations[arm], "spfc": dict(row["spfc"], inputFits=fits["path"], outputXisf=output),
                       "mgc": dict(row["mgc"], inputXisf=output,
                                   outputXisf=(directory / row["mgc"]["outputXisf"]).as_posix(),
                                   databaseTable=[[True, material["mars"]["path"]]])}
        inputs[arm] = {"fits": fits, "binding": dict(inputSha256=fits["sha256"],
                       settingsSha256=plan["settingsSha256"], pixInsightSha256=installed,
                       configuredGaiaSha256=profile["configuredGaiaSha256"])}
    frozen = {"plan": {"scope": scope, "nonce": nonce, "descriptorSha256": PLAN_SHA, "stages": stages,
                        "gaiaPaths": [item["path"] for item in material["gaia"]]},
              "directory": directory.as_posix()+"/", "inputs": inputs, "authority": authority, "profile": profile,
              "requestWaitMs": 30000, "endpoint": r"\\.\pipe\BKL046-MARS-PIPE-" + nonce}
    payload = (b"#engine v8\n" + library + b"\nrunDecamDifferentialEntry(" + canon(frozen) + b");\n")
    launcher = {"argv": [str(PI), f'--new={plan["isolatedSlot"]}', "--automation-mode", "--no-startup-check-updates",
                        "--startup-script=" + str(directory / "decam-orion-startup.js")],
                "cwd": str(directory), "tempEnvironment": {"TEMP": str(scratch), "TMP": str(scratch)},
                "reviewSha256": REVIEW_SHA, "planSha256": PLAN_SHA, "librarySha256": LIBRARY_SHA,
                "authority": authority, "physicallyHeldMaterial": material, "installedRuntimeSha256": installed,
                "profileFragment": {"path": (directory / "decam-fragment.xspd").as_posix(),
                                    "sha256": fragment_pin, "byteLength": len(fragment)}}
    mandate_target = {"action": "START_NATIVE", "operation": OPERATION, "reservation": scope["reservation"],
                      "session": scope["session"], "slot": plan["isolatedSlot"],
                      "bindingSha256": sha256(canon(launcher)).hexdigest(), "entrySha256": sha256(payload).hexdigest()}
    return {"payload": payload, "fragment": fragment, "launcher": launcher, "mandateTarget": mandate_target}
