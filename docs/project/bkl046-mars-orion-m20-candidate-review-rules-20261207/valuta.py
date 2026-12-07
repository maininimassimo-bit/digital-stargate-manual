"""Offline assessment of candidate Orion/M20 review inputs. Never grants authority."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
SUBJECT = "8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9"
TOLERANCES = "3a8093e34f034ae4b511894156c394385c11ac1bdd4b387f3ad0c78ccbe4358f"
CANDIDATE = "3a24df2759b38dc4b715eb484094f707a67d7ffaa37717290e1884eb5528ea3d"
RAW_CONTROL = "182789c6ddb77cf8553e0670feff320b1ba85e62111c41046cb9cf7067680b66"
FAMILY = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
REASONS = (
    "NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW","INCONCLUSIVE_MISSING_ATTEMPT",
    "UNEXPECTED_REFERENCE_CHANGE","UNEXPECTED_TREATMENT_PUBLICATION","UNEXPECTED_MODEL_OUTCOME",
    "INCONCLUSIVE_MISSING_MODEL_OR_PUBLICATION_STATE","INCONCLUSIVE_MISSING_DIAGNOSTIC",
    "INCONCLUSIVE_FAILURE_REASON",
)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, expected):
    content = path.read_bytes()
    need(sha256(content).hexdigest()==expected,f"Pin differs: {path.name}")
    return content


def build():
    basedir = HERE.parent
    subject = json.loads(pinned(basedir/"BKL046-MARS-ZTF-soggetto-scientifico-v3-20261206"/"soggetto-v3.json",SUBJECT))
    tolerances = json.loads(pinned(basedir/"BKL046-MARS-ZTF-tolleranze-misura-20261206"/"riscontro.json",TOLERANCES))
    pinned(basedir/"BKL046-MARS-ZTF-Composizione-Gaia-NTFS-v3-20261207"/"candidata-pjsr.js",CANDIDATE)
    raw = json.loads(pinned(basedir/"BKL046-ZTF-M20-Raw-Controlli-20261207"/"riscontro.json",RAW_CONTROL))
    need(subject["operation"]==FAMILY and subject["nativeAcceptanceLimitsApproved"] is False
         and tolerances["nativeAcceptanceLimitsApproved"] is False and raw["nativeExecutions"]==0,
         "Source scope differs")
    rows = tolerances["fields"]["Orion"]["photometricSensitivity"]
    expected = tuple(map(Decimal,("0","0.005","0.010","0.025","0.050","0.100")))
    need(tuple(Decimal(row["injectedShiftPx"]) for row in rows)==expected,"Shift grid differs")
    return dict(schema="BKL046_MARS_ZTF_CANDIDATE_REVIEW_RULES_V1",operation=FAMILY,
                sourcePins=dict(subjectV3=SUBJECT,toleranceStudy=TOLERANCES,pjsrCandidate=CANDIDATE,
                                rawM20Control=RAW_CONTROL),
                orionFixtureGrid=[dict(shiftPx=row["injectedShiftPx"],commonStars=row["commonStars"],
                    p90Pp={aperture:row["radii"][aperture]["cumulativeObservedP90Pp"] for aperture in ("3","7")})
                    for row in rows],
                independentEndpoints=["photometry3px","photometry7px","psf","background"],
                m20TerminalOutcomes=REASONS,
                rawZtfAdmissibleForM20NativeReason=False, thresholdsApproved=False,
                scientificClosures=0,nativeAdmission=False)


def nonnegative(value):
    need(type(value) in (str,int,float),"Metric is absent or not numeric")
    parsed = Decimal(str(value))
    need(parsed.is_finite() and parsed>=0,"Metric is negative or nonfinite")
    return parsed


def orion(rules, shift, residuals):
    need(set(residuals)=={"3","7"},"Both apertures are required")
    upper = nonnegative(shift)
    values = {radius:nonnegative(value) for radius,value in residuals.items()}
    row = next((row for row in rules["orionFixtureGrid"] if Decimal(row["shiftPx"])>=upper),None)
    if row is None:
        return dict(state="OUTSIDE_SHIFT_FIXTURE_DOMAIN",registrationBoundPx=str(upper))
    endpoint = {}
    for radius,value in values.items():
        limit = nonnegative(row["p90Pp"][radius])
        endpoint[radius] = dict(fixtureP90Pp=str(limit),observedAbsP90Pp=str(value),
                                classification="ABOVE_FIXTURE_SENSITIVITY" if value>limit else
                                               "AT_OR_BELOW_FIXTURE_SENSITIVITY")
    return dict(state="REVIEW_ONLY",registrationBoundPx=str(upper),fixtureShiftPx=row["shiftPx"],
                apertures=endpoint,psf="SEPARATE_NATIVE_ENDPOINT",background="SEPARATE_NATIVE_ENDPOINT")


def m20(receipt, evidence):
    """Treat the receipt as an input to review, with verified custody required upstream."""
    if not receipt:
        return "INCONCLUSIVE_NO_NATIVE_RECEIPT"
    need(receipt.get("schema")=="BKL046_ZTF_M20_TERMINAL_RECEIPT_V2"
         and receipt.get("operation")==FAMILY and receipt.get("field")=="M20"
         and receipt.get("outcome") in REASONS, "Unexpected terminal receipt")
    if evidence is None or any(receipt.get(key)!=evidence.get(key) or not evidence.get(key)
                               for key in ("request","reservation","session","invocation","nonce","descriptorSha256",
                                           "continuationStartSha256","claimSha256")):
        return "INCONCLUSIVE_MISSING_CUSTODY_BINDING"
    need(all(re.fullmatch(r"[a-f0-9]{64}",receipt[key]) for key in
             ("descriptorSha256","continuationStartSha256","claimSha256")),"Invalid digest")
    need(type(receipt["session"]) is int and receipt["session"]>0
         and re.fullmatch(r"[a-f0-9]{32}",receipt["nonce"]), "Invalid native session or nonce")
    if not all(evidence.get(key) is True for key in ("originalProcessVerified","terminalRereadVerified",
                                                    "ordinaryExitVerified","releaseVerified")):
        return "INCONCLUSIVE_NATIVE_CUSTODY_INCOMPLETE"
    return receipt["outcome"]


def test(rules):
    cases = {}
    def check(name, actual, expected):
        need(actual==expected, f"Case differs: {name}")
        cases[name] = actual
    values = {"3":"0.3511459446199732","7":"0.066"}
    result = orion(rules,"0.025",values)
    check("orionBoundaryEquality",result["apertures"]["3"]["classification"],"AT_OR_BELOW_FIXTURE_SENSITIVITY")
    check("orionApertureDisagreement",result["apertures"]["7"]["classification"],"ABOVE_FIXTURE_SENSITIVITY")
    check("orionRoundUp",orion(rules,"0.02500001",values)["fixtureShiftPx"],"0.050")
    check("orionOutOfFixture",orion(rules,"0.101",values)["state"],"OUTSIDE_SHIFT_FIXTURE_DOMAIN")
    for key,value in (("orionMissingAperture",{"3":"0.0"}),("orionNonFinite",{"3":"0.0","7":"NaN"})):
        try:
            orion(rules,"0.01",value)
        except ValueError:
            cases[key] = "REFUSED"
        else:
            raise ValueError(f"{key} unexpectedly accepted")
    evidence = dict(request="r",reservation="l",session=2,invocation="i",nonce="d"*32,descriptorSha256="a"*64,
                    continuationStartSha256="b"*64,claimSha256="c"*64,originalProcessVerified=True,
                    terminalRereadVerified=True,ordinaryExitVerified=True,releaseVerified=True)
    identity = {key:value for key,value in evidence.items() if type(value) in (str,int)}
    receipt = dict(schema="BKL046_ZTF_M20_TERMINAL_RECEIPT_V2",operation=FAMILY,field="M20",**identity)
    for reason in REASONS:
        check(reason,m20(dict(receipt,outcome=reason),evidence),reason)
    nominal = dict(receipt,outcome=REASONS[0])
    check("m20RawOnly",m20(None,None),"INCONCLUSIVE_NO_NATIVE_RECEIPT")
    check("m20WrongReservation",m20(nominal,dict(evidence,reservation="other")),"INCONCLUSIVE_MISSING_CUSTODY_BINDING")
    check("m20WrongSession",m20(nominal,dict(evidence,session=3)),"INCONCLUSIVE_MISSING_CUSTODY_BINDING")
    check("m20WrongNonce",m20(nominal,dict(evidence,nonce="e"*32)),"INCONCLUSIVE_MISSING_CUSTODY_BINDING")
    check("m20MissingRelease",m20(nominal,dict(evidence,releaseVerified=False)),"INCONCLUSIVE_NATIVE_CUSTODY_INCOMPLETE")
    return dict(schema="BKL046_MARS_ZTF_CANDIDATE_REVIEW_FIXTURES_V1",cases=cases,simulatedEvidence=True,
                approvedThresholds=False,nativeExecutions=0,scientificClosures=0)


if __name__=="__main__":
    rules = build()
    output = Path(sys.argv[1])
    output.mkdir()
    for name,value in (("criteri.json",rules),("riscontro.json",test(rules))):
        with (output/name).open("x",encoding="utf-8",newline="\n") as writer:
            json.dump(value,writer,sort_keys=True,indent=2,allow_nan=False)
            writer.write("\n")
