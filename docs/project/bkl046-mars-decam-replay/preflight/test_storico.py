from copy import deepcopy
from hashlib import sha256
import json
from verifica_esiti import evaluate_pair

def digest(value):
    return sha256(value).hexdigest()

def fixture():
    # Entirely synthetic lines. No diagnostic wording is attributed to PixInsight.
    a_raw = b"fixture positive console\n"
    b_raw = b"fixture M20 start\r\nfixture no coverage\r\n"
    model = b"fixture pseudo-XISF"
    shared = dict(operation="fixture-operation", reservation="fixture-reservation", session="fixture-session", settingsSha256="a"*64,
                  catalogSha256="b"*64, pixInsightSha256="c"*64)
    def scope(field, seed):
        return dict(shared, field=field, invocation=field+"-invocation", inputSha256=seed*64,
                    spfcReceiptSha256=digest(seed.encode()))
    a = dict(scope=scope("IC1805","d"), consoleSha256=digest(a_raw),
             executeGlobal=True, isValid=True, endOrdinal=2, modelSha256=digest(model))
    b = dict(scope=scope("M20","e"), consoleSha256=digest(b_raw),
             executeGlobal=False, isValid=False, startOrdinal=4)
    b["terminalDiagnostic"] = dict(scope=deepcopy(b["scope"]), consoleSha256=digest(b_raw), lineIndex=1)
    read = dict(scope=deepcopy(a["scope"]), modelSha256=digest(model), readWithoutNormalization=True, endOrdinal=3)
    return dict(positive=a, negative=b, positive_console=a_raw, negative_console=b_raw,
                model_bytes=model, model_readback=read,
                reviewed_rules={b"fixture no coverage":"EXPLICIT_NO_REFERENCE_COVERAGE",
                                b"fixture bad field ratio":"FIELD_RATIO_REJECTED",
                                b"fixture bad calibration":"OTHER_FAILURE"})

def set_console(record, fields, value, index):
    record[fields+"_console"] = value
    record[fields]["consoleSha256"] = digest(value)
    record[fields]["terminalDiagnostic"] = dict(
        scope=deepcopy(record[fields]["scope"]), consoleSha256=digest(value), lineIndex=index)

def field_ratio(f):
    f["positive"]["executeGlobal"] = False
    set_console(f, "positive", b"fixture bad field ratio\n", 0)

def duplicate_diagnostic(f):
    set_console(f, "negative", b"fixture no coverage\nfixture bad calibration\n", 0)

checks = [
    (lambda f: None, "NEGATIVE_COVERAGE_DIAGNOSTIC_PASS"),
    (lambda f: f["reviewed_rules"].clear(), "NEGATIVE_CAUSE_UNPROVEN"),
    (lambda f: f["negative"].pop("terminalDiagnostic"), "NEGATIVE_CAUSE_UNPROVEN"),
    (lambda f: f["negative"].update(executeGlobal=True,isValid=True), "NEGATIVE_UNEXPECTED_MODEL"),
    (lambda f: f.update(model_readback=None), "NO_VALID_POSITIVE"),
    (lambda f: f["model_readback"].update(readWithoutNormalization=False), "NO_VALID_POSITIVE"),
    (field_ratio, "POSITIVE_GEOMETRIC_FIELD_LIMIT"),
    (lambda f: f["negative"].update(startOrdinal=2), "!MARS_MODEL_READBACK_ORDER"),
    (lambda f: f["model_readback"].update(endOrdinal=True), "!MARS_MODEL_READBACK_ORDER"),
    (duplicate_diagnostic, "NEGATIVE_CAUSE_UNPROVEN"),
    (lambda f: f["negative"]["scope"].update(settingsSha256="f"*64), "!MARS_PAIR_SCOPE_DRIFT"),
    (lambda f: f["negative"]["scope"].update(spfcReceiptSha256=f["positive"]["scope"]["spfcReceiptSha256"]), "!MARS_PAIR_REUSED_IDENTITY"),
    (lambda f: f["negative"]["terminalDiagnostic"].update(scope=f["positive"]["scope"]), "!MARS_DIAGNOSTIC_SCOPE"),
    (lambda f: f["negative"]["terminalDiagnostic"].update(lineIndex=900), "!MARS_DIAGNOSTIC_LINE"),
    (lambda f: f.update(negative_console=f["negative_console"]+b"x"), "!MARS_CONSOLE_BYTES"),
    (lambda f: f.update(model_bytes=f["model_bytes"]+b"x"), "!MARS_MODEL_BYTES"),
    (lambda f: f["model_readback"].update(scope=f["negative"]["scope"]), "!MARS_MODEL_SCOPE"),
]
for mutate, wanted in checks:
    fields = fixture()
    mutate(fields)
    try:
        actual = evaluate_pair(**fields)
    except ValueError as err:
        actual = "!" + str(err)
    if actual != wanted:
        raise AssertionError((actual, wanted))
print(json.dumps(dict(casesPassed=len(checks), syntheticNativeRecords=True,
                      actualDiagnosticRulesQualified=0, nativeExecutions=0, scientificClosures=0)))
