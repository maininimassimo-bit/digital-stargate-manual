"""Freeze the canonical, unsigned, observation-only subject from exact R3 assets."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import runpy
import sys

PACKAGE=Path("O:/BKL046-MARS-ZTF-V9-Vincolo-Interattivo-SCM-20261208-r3")
MANIFEST="4b6b3eeafd3c3e2cac1c53b06a55f2e1b7148cc3550e5c120eb45813640a8e62"
LOADER="cca0e926f0c083d189cee3b3ab55bcb7ebc2576293d638515a02f839cb8245b8"
R4_MANIFEST="61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"
R4_COORDINATOR="d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"
EXECUTABLE_PIN="76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943"
FIELDS_PIN="974d8d14180eb65727b6d55805b705a0383fc10d8f3587df2f887ec869dccb12"


def sha(raw):
    return sha256(raw).hexdigest()


def write(path,raw):
    with path.open("xb") as stream:
        stream.write(raw)


def main(output):
    loader=PACKAGE/"carica_scm.py"
    assert sha(loader.read_bytes())==LOADER
    ns=runpy.run_path(str(loader))
    with ns["open_package"](PACKAGE,MANIFEST,expose_guard=True) as (count,confirm):
        from avvia_sonda import EXECUTABLE,ProbeFiles
        from conferma import wire
        from controller_dispatch import R4
        from preflight_autorita import canonical_subject, installed_pins
        from verifica import FIELDS,OPERATION,frames
        assert count==58 and sha((R4/"coordinator.py").read_bytes())==R4_COORDINATOR
        assets=dict(launcherSha256=PACKAGE/"manifest-scm.json",pixInsightSha256=EXECUTABLE,
                    r4ManifestSha256=R4/"MANIFEST-R4.json",frozenInputsSha256=PACKAGE/"probe/piano-statico.json")
        pins=installed_pins(assets)
        assert pins==dict(launcherSha256=MANIFEST,pixInsightSha256=EXECUTABLE_PIN,
                          r4ManifestSha256=R4_MANIFEST,frozenInputsSha256=FIELDS_PIN)
        field_rows=frames()
        verified=[]
        with ProbeFiles(PACKAGE,confirm) as inputs:
            for field in FIELDS:
                row=field_rows[field]
                expected=row["reference"]["input"]["byteLength"]
                inputs.hold(Path(row["inputFits"]),expected,row["inputFitsSha256"])
                verified.append(dict(field=field,bytes=expected,sha256=row["inputFitsSha256"]))
            inputs.verify()
            subject=canonical_subject(pins)
            expected=sha(subject)
            arb_body=wire(dict(schema="ZTF_ORIENTATION_REVIEW_V1",operation=OPERATION,
                               subjectSha256=expected,decision="APPROVED",role="ARB"))
            output.mkdir()
            write(output/"subject.json",subject)
            write(output/"arb-body-to-sign.json",arb_body)
            write(output/"pin.json",wire(dict(subjectSha256=expected,arbBodySha256=sha(arb_body),
                manifestsVerified=count,fieldsVerified=verified,operationalTrustAttested=False,
                signaturesProduced=False,admissionRequested=False,pixInsightStarted=False))+b"\n")
        print(expected)


if __name__=="__main__":
    main(Path(sys.argv[1]))
