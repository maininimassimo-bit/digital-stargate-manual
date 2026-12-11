from copy import deepcopy
from hashlib import sha256
import json

from test_storico import fixture, set_console
from verifica_decam import CATALOG, INPUTS, PIXINSIGHT, evaluate_decam


def put_receipt(case, role, **changes):
    record = case[role]
    scope = record["scope"]
    fields = {key: value for key, value in scope.items() if key != "spfcReceiptSha256"}
    receipt = dict(scope=fields, executeGlobal=True, isValid=True,
                   endOrdinal=0 if role == "positive" else 4)
    receipt.update(changes)
    raw = json.dumps(receipt, sort_keys=True).encode()
    case["calibration_bytes"][scope["field"]] = raw
    scope["spfcReceiptSha256"] = sha256(raw).hexdigest()
    dependent = (case["model_readback"] if role == "positive"
                 else record["terminalDiagnostic"])
    dependent["scope"] = deepcopy(scope)


def decam_fixture():
    case = fixture()
    case.update(calibration_bytes={}, settings_sha256="a"*64,
                calibrated_images={field: field.encode() for field in INPUTS})
    for role, field, start in (("positive", "Orion", 1), ("negative", "M20", 5)):
        case[role]["scope"].update(field=field, inputSha256=INPUTS[field],
                                   catalogSha256=CATALOG, pixInsightSha256=PIXINSIGHT,
                                   calibratedImageSha256=sha256(case["calibrated_images"][field]).hexdigest())
        case[role]["startOrdinal"] = start
        put_receipt(case, role)
    return case


checks = (
    (lambda c: None, "NEGATIVE_COVERAGE_DIAGNOSTIC_PASS"),
    (lambda c: c["calibration_bytes"].pop("M20"), "!DECAM_SPFC_PAIR_REQUIRED"),
    (lambda c: put_receipt(c, "negative", isValid=False), "!DECAM_SPFC_NOT_VALID"),
    (lambda c: put_receipt(c, "negative", isValid=1), "!DECAM_SPFC_NOT_VALID"),
    (lambda c: put_receipt(c, "positive", executeGlobal=False), "!DECAM_SPFC_NOT_VALID"),
    (lambda c: put_receipt(c, "negative", scope=c["positive"]["scope"]), "!DECAM_SPFC_SCOPE"),
    (lambda c: c["calibration_bytes"].update(M20=c["calibration_bytes"]["Orion"]), "!DECAM_SPFC_RECEIPT_BYTES"),
    (lambda c: c["calibrated_images"].update(M20=b"altered"), "!DECAM_SPFC_OUTPUT_BYTES"),
    (lambda c: c["negative"]["scope"].update(
        calibratedImageSha256=c["positive"]["scope"]["calibratedImageSha256"]),
     "!DECAM_SPFC_OUTPUT_REUSED"),
    (lambda c: c["positive"].update(endOrdinal=1), "!DECAM_INVOCATION_ORDER"),
    (lambda c: put_receipt(c, "negative", endOrdinal=5), "!DECAM_SPFC_ORDER"),
    (lambda c: put_receipt(c, "negative", endOrdinal=3), "!DECAM_SPFC_ORDER"),
    (lambda c: c.update(settings_sha256="f"*64), "!DECAM_FROZEN_SCOPE"),
    (lambda c: c["negative"]["scope"].update(inputSha256=INPUTS["Orion"]), "!DECAM_FROZEN_SCOPE"),
    (lambda c: c["positive"]["scope"].update(catalogSha256="f"*64), "!DECAM_FROZEN_SCOPE"),
    (lambda c: c["negative"]["scope"].update(pixInsightSha256="f"*64), "!DECAM_FROZEN_SCOPE"),
    (lambda c: c["positive"].update(isValid=False), "NO_VALID_POSITIVE"),
    (lambda c: c.update(model_readback=None), "NO_VALID_POSITIVE"),
    (lambda c: c.update(model_bytes=b"altered"), "!MARS_MODEL_BYTES"),
    (lambda c: c["reviewed_rules"].clear(), "NEGATIVE_CAUSE_UNPROVEN"),
    (lambda c: set_console(c,"negative",b"fixture bad calibration\n",0), "NEGATIVE_CAUSE_UNPROVEN"),
    (lambda c: c["negative"].update(executeGlobal=True,isValid=True), "NEGATIVE_UNEXPECTED_MODEL"),
)

for mutate, expected in checks:
    case = decam_fixture()
    mutate(case)
    try:
        actual = evaluate_decam(**case)
    except ValueError as exc:
        actual = "!" + str(exc)
    if actual != expected:
        raise AssertionError((expected, actual))

print(json.dumps(dict(decamCasesPassed=len(checks), nativeExecutions=0,
                      actualDiagnosticRulesQualified=0, scientificClosures=0)))