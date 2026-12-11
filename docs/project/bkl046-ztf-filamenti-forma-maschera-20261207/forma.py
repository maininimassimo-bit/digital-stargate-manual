"""Compare aperture morphology with donor-night mask offsets removed."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

NULL_CODE = "95d4f419803cda851d282797ba47348d9d07fabfe3f54bb38990702db186d08b"
NULL_REPORT = "8b42ccd64e5bb77439f55da515309a161c75c8c3f71b9112d75eb17f3cdb1e97"
ATTRIBUTION = "d64ddef58dcc1b9568d95852d17614b5618e657e5105af0c22153ca7a3d1f18d"
SITE = "                frozen = residual(donor_only[hold], design, starting[hold])"
INSERT = """                compare_profile(field, key, label, visits[hold][0], design, aperture,
                                original[hold], injected[hold], starting[hold], night_mask,
                                no_injection[hold], result, benchmark, residual, np)
"""


def pinned(path, expected):
    value = path.read_bytes()
    if sha256(value).hexdigest() != expected:
        raise ValueError(f"{path.name}: pin differs")
    return value


def main(source, previous, runtime, injection, mask, cygnus, donor, attribution, work):
    driver = donor / "controllo-nullo.py"
    text = pinned(driver, NULL_CODE).decode()
    if text.count(SITE) != 1:
        raise ValueError("Unexpected control site")
    known = json.loads(pinned(attribution, ATTRIBUTION))
    prior = {(field, r["profile"], r["amplitude"], r["night"]): r
             for field, info in known["fields"].items() for r in info["rows"]}
    manifest = json.loads((source / "acquisizione-v3.json").read_bytes())
    missing = {}
    for entry in manifest["inputs"]:
        if not (source / "ritagli" / entry["path"]).is_file():
            missing.setdefault(entry["field"], []).append(entry["path"])
    observed = {}

    def record(field, profile, amp, night, basis, aperture, original, injected, old, updated,
               initial_fit, blank_fit, benchmark, residual, np):
        key = field, profile, amp, night
        registered = prior[key]
        if key in observed or aperture.sum() != registered["apertureCells"]:
            raise ValueError("Changed support or duplicate")
        actual = (injected-original)[aperture]
        if abs(actual.sum()-benchmark) > 1e-12 or not (np.linalg.norm(actual) > 0):
            raise ValueError("Changed injected signal")
        full = residual(injected, basis, updated)
        adaptive = residual(injected-original, basis, updated)
        frozen = residual(injected-original, basis, old)
        np.testing.assert_allclose((full-blank_fit), adaptive, rtol=0, atol=1e-10)
        values = (("apparentAdaptive", (full-initial_fit)[aperture]),
                  ("signalOnlyAdaptive", adaptive[aperture]),
                  ("fixedOriginalMask", frozen[aperture]))
        modes = {}
        for mode, response in values:
            flux = float(response.sum()/benchmark)
            if abs(flux-registered[mode]) > 1e-11:
                raise ValueError("Flux attribution changed")
            l2 = float(np.linalg.norm(response-actual)/np.linalg.norm(actual))
            shape = float(np.linalg.norm(response/flux-actual)/np.linalg.norm(actual)) if flux > 0 else None
            modes[mode] = dict(flux=flux, l2=l2, normalizedShapeL2=shape,
                               jointPass=abs(flux-1) <= .05 and l2 <= .05)
        observed[key] = dict(profile=profile, amplitude=amp, night=night, apertureCells=int(aperture.sum()),
                             changedMaskCells=registered["changedMaskCells"], modes=modes)

    loop = 'for field in tools["protocol"]["fields"]:'
    if text.count(loop) != 1:
        raise ValueError("Unexpected field loop")
    text = text.replace(loop, loop + '\n    if field in missing_fields:\n        continue')
    env = {"__name__": "instrumented", "compare_profile": record, "missing_fields": missing}
    saved = sys.argv
    try:
        with TemporaryDirectory(prefix="donatrici-", dir=work) as temporary:
            output = Path(temporary) / "riscontro.json"
            sys.argv = [str(driver), *map(str, (source, previous, runtime, injection, mask, cygnus, output))]
            exec(compile(text.replace(SITE, INSERT + SITE), str(driver), "exec"), env)
            original = json.loads(pinned(donor / "riscontro.json", NULL_REPORT))
            replayed = json.loads(output.read_bytes())
            for field in missing:
                del original["fields"][field]
            if replayed != original:
                raise ValueError("Donor-only baseline changed on verified fields")
    finally:
        sys.argv = saved
    if set(observed) != {key for key in prior if key[0] not in missing}:
        raise ValueError("Incomplete attribution roster")
    results = {}
    for field in known["fields"]:
        if field in missing:
            continue
        rows = [r for key, r in sorted(observed.items()) if key[0] == field]
        joint = Counter(("pass" if r["modes"]["apparentAdaptive"]["jointPass"] else "fail") +
                        ("ToPass" if r["modes"]["signalOnlyAdaptive"]["jointPass"] else "ToFail") for r in rows)
        counts = {mode: dict(fluxPass=sum(abs(r["modes"][mode]["flux"]-1) <= .05 for r in rows),
                             l2Pass=sum(r["modes"][mode]["l2"] <= .05 for r in rows),
                             jointPass=sum(r["modes"][mode]["jointPass"] for r in rows),
                             undefinedShape=sum(r["modes"][mode]["normalizedShapeL2"] is None for r in rows),
                             normalizedShapePass=sum(0 <= (r["modes"][mode]["normalizedShapeL2"]
                                                        if r["modes"][mode]["normalizedShapeL2"] is not None
                                                        else -1.) <= .05 for r in rows))
                  for mode in rows[0]["modes"]}
        results[field] = dict(rows=rows, counts=counts, jointTransitions=dict(joint),
                              rejected=known["fields"][field]["rejected"])
    return dict(schema="BKL046_ZTF_DIFFUSE_DONOR_MASK_MORPHOLOGY_V1", fields=results,
                donorFieldsExactReplay=True, measuredFluxAttributionReplayed=True, appliesApertureOnly=True,
                notEvaluatedMissingPinnedInputs=missing,
                nativeExecutions=0, scientificClosures=0)


if __name__ == "__main__":
    print(json.dumps(main(*(Path(k) for k in sys.argv[1:])), indent=2, sort_keys=True, allow_nan=False))
