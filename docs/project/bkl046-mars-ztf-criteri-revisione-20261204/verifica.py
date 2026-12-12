from hashlib import sha256
from pathlib import Path
import json
import sys

SUITE = {
    "plan": ("piano-scientifico-20261203", "piano.json",
             "546e083275b4eb6e3087f76826c18f41f1f29121e0942f95a8dd8c0eb71bb8ef"),
    "spfc": ("legame-SPFC-20261204", "riscontro.json",
             "ecf0ca288eae41d5e1147067d0afaaccb7236440a6fa051c8294d9d16f52c008"),
    "stage": ("oracolo-post-SPFC-20261203", "riscontro.json",
              "ffff9b8620ef4d90691ab75281ec14a35484c30e6153c5c80e94eee803665512"),
    "shift": ("oracolo-registrazione-20261203", "riscontro.json",
              "9a7aa8afe1cf4418c0edd6b5cb78ac4be90377771a84d804978afd2dedcf4f9a"),
    "grid": ("oracolo-fasi-lattice-20261203", "riscontro.json",
             "cb498fb5c872a377212a232967a4eb549ef7ea8260fa93b2dad4696175c343a5"),
    "negative": ("controllo-copertura-M20-20261203", "riscontro.json",
                 "7113b4a835320920d15728e5d62046d1cec322ef0e01d5c75fbc41b47939a064"),
}

ENDPOINTS = [
    dict(id="ORION_SAME_STAGE", evidence="Post-SPFC DN baseline, separate identity and MGC exports, pinned inputs, WCS and native lineage.",
         fail="Stage, mapping or provenance differs.", decision="REQUIRED_INVARIANT"),
    dict(id="ORION_PIXEL_REGISTRATION", evidence="Independent pixel-derived vector shift, per-anchor diagnostics and curvature-adjusted estimate.",
         fail="If outside the reviewed injection domain, stop photometric interpretation and extend validation.",
         decision="NATIVE_ALLOWANCE_PENDING_REVIEW"),
    dict(id="ORION_STELLAR_FLUX", evidence="Paired per-anchor gain adjusted for sky and registration, complementary aperture result and spatial distribution.",
         fail="If model and aperture disagree, do not attribute the entire aperture change to flux.",
         decision="NATIVE_ALLOWANCE_PENDING_REVIEW"),
    dict(id="ORION_BACKGROUND", evidence="Report DN changes by scale, phase and sector on the same eligible support. Link to the actual model and retain residuals.",
         fail="Weak detection below method sensitivity is inconclusive; overlapping boxes do not support independent errors.",
         decision="NATIVE_ALLOWANCE_PENDING_REVIEW"),
    dict(id="M20_NO_COVERAGE", evidence="Same qualified chain, independent M20 attempt, explicit attributable native atlas/model refusal, unchanged separate snapshots.",
         fail="Generic refusal, absent attempt or diagnostics: inconclusive. Valid model or published treatment: unexpected; retain evidence.",
         decision="REQUIRED_INVARIANT"),
    dict(id="R4_LINEAGE", evidence="Exact admitted operation, original process/window identity and immutable terminal records with normal exit and release.",
         fail="Any missing identity or release link leaves native evidence unqualified.",
         decision="REQUIRED_INVARIANT"),
]


def load(root):
    records = {}
    for key, (folder, name, pin) in SUITE.items():
        data = (root / f"BKL046-MARS-ZTF-{folder}" / name).read_bytes()
        if sha256(data).hexdigest() != pin:
            raise ValueError(f"Evidence pin differs: {key}")
        records[key] = json.loads(data)
    if any(record.get("scientificClosures") != 0 for record in records.values()):
        raise ValueError("Unexpected scientific closure in review inputs")
    if records["plan"]["scientificNativeLimitsStatus"] != "PENDING_INDEPENDENT_REVIEW":
        raise ValueError("Unexpected prior plan status")
    if records["spfc"]["nativeVerified"] or records["negative"]["admittedRunVerified"]:
        raise ValueError("Unexpected native attestations in offline inputs")
    return records


def summaries(records):
    outputs = {}
    for field in ("Orion", "M20"):
        reg = records["shift"]["fields"][field]
        grid = records["grid"]["fields"][field]["results"]
        scales = {}
        for direction in grid.values():
            if direction["sectorsPerGrid"] != 16:
                raise ValueError("Incomplete grid coverage")
            for case in direction["cases"]:
                scales.setdefault(case["periodPixels"], []).append(case)
        if set(scales) != {64, 128, 512} or any(len(cases) != 4 for cases in scales.values()):
            raise ValueError("Unexpected injection coverage")
        scores = [item["scores"]["shiftAndCurvature"] for item in reg["cases"]]
        if {item["kernel"] for item in reg["cases"]} != {"bilinear", "cubicKeys"}:
            raise ValueError("Unexpected registration kernels")
        outputs[field] = {
            "anchors": reg["anchors"],
            "registrationCases": len(scores),
            "worstP95ShiftErrorPx": max(item["p95VectorShiftErrorPx"] for item in scores),
            "worstP95GainErrorPp": max(item["p95AbsoluteGainErrorPp"] for item in scores),
            "backgroundByPeriodPx": {
                str(period): {
                    "worstSinglePhaseRecovery": min(c["originalSpanFraction"] for c in cases),
                    "worstFourPhaseRecovery": min(c["fourPhaseSpanFraction"] for c in cases),
                    "worstStellarP95AbsolutePercent": max(c["stellarP95AbsolutePercent"] for c in cases),
                }
                for period, cases in scales.items()
            },
        }
    return outputs


root = Path(sys.argv[1])
records = load(root)
negative = records["negative"]["results"]
if (negative["expectedRefusal"] != "EXPECTED_REFUSAL_WITH_UNCHANGED_SNAPSHOTS"
        or not all(negative[x].startswith("INCONCLUSIVE") for x in
                   ("noConsole", "offlineScreenAlone", "genericWrapperFailure"))):
    raise ValueError("M20 negative policy differs")
document = {
    "schema": "BKL046_MARS_ZTF_SCIENCE_CRITERIA_REVIEW_DRAFT_V1",
    "evidenceSha256": {key: pin for key, (_, _, pin) in SUITE.items()},
    "fixturePerformanceOnly": summaries(records),
    "endpointDraft": ENDPOINTS,
    "m20FixtureDiagnostics": negative,
    "nativeAcceptanceLimitsApproved": False,
    "admissionRequested": False,
    "scientificClosures": 0,
}
print(json.dumps(document, sort_keys=True, indent=2, allow_nan=False))