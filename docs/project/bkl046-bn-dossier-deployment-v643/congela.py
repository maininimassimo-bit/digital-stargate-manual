"""Freeze a review dossier without enrolling a deployment authority."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT, OUT, STREAM = map(Path, sys.argv[1:])
FILES = {
    "BKL046-BN-dossier-revisione-v615": ("piano-candidato.json",),
    "BKL046-BN-staging-padre-v616": ("prepara.py",),
    "BKL046-BN-passaggio-build-v592": ("matrice-prova.json",),
    "BKL046-BN-capacita-v614": ("genera.py",),
    "BKL046-BN-ingresso-PJSR-v609": ("ingresso.js",),
    "BKL046-BN-cattura-candidata-v594": ("cattura.js",),
    "BKL046-BN-verifica-campioni-v593": ("verifica.py",),
    "BKL046-BN-custodia-candidata-v595": ("riconcilia.py",),
    "BKL046-BN-rilettura-rilascio-v603": ("rileggi.py",),
    "BKL046-BN-reperti-PJSR-v610": ("normalizza.py",),
    "BKL046-BN-XISF-R4-v607": ("sigilla.py",),
    "BKL046-BN-XISF-v606": ("verifica-xisf.py","pacchetti.json"),
    "BKL046-BN-chiusura-custode-v601": ("adattatore.cjs",),
    "BKL046-BN-dossier-R4-v604": ("archivia.py","barriera.cjs",),
    "BKL046-BN-processo-originale-v618": ("proprietario.py",),
    "BKL046-BN-testimone-Win32-v598": ("osserva.py",),
    "BKL046-BN-chiusura-interattiva-v619": ("verifica.py",),
    "BKL046-BN-finestra-live-R4-v634": ("verifica-finestra.py","riscontro-pubblicazione.json"),
    "BKL046-BN-padre-originale-v630": ("padre.py",),
    "BKL046-BN-padre-nativo-v636": ("padre-nativo.py","riscontro-padre.json"),
    "BKL046-BN-custodia-nativa-v637": ("custodia.py","riscontro.json"),
    "BKL046-BN-launcher-v638": ("launcher.cjs","worker.py","riscontro.json"),
    "BKL046-BN-peer-interattivo-v640": ("autorita.cjs","canale.cjs","riscontro-live.json"),
    "BKL046-BN-peer-R4-v642": ("continuita.cjs","collauda.cjs","preflight.cjs","riscontro-completo.json"),
    "BKL046-BN-dossier-deployment-v643": ("osservatore-nativo.cjs","collauda-osservatore.cjs","riscontro-osservatore.json"),
}
PINNED = {
    "BKL046-BN-launcher-v638/launcher.cjs":"e590961d5efc3713ce0928a2a83e84e539fd512091dc3888aac868eb1a0f2b7e",
    "BKL046-BN-launcher-v638/worker.py":"3b7fee8016c07800187b2ca63f61534cd0c10ab8a28b5406eba4d3e39e45027e",
    "BKL046-BN-passaggio-build-v592/matrice-prova.json":"eddda02d9a071707cc9da028b7fb3c52101e1c5587da615b98d69019cea10144",
    "BKL046-BN-peer-R4-v642/riscontro-completo.json":"df31524869f5073a931a343e623847e880ffc3f17413622acd2013da4d004aa6",
    "BKL046-BN-peer-R4-v642/continuita.cjs":"42a48b5b1f4fdb0abed5edf0c2c178c0f18ae089fb0f21b9e78f1920ba0a86f9",
}
digest=lambda raw:sha256(raw).hexdigest()
raws={f"{directory}/{name}":(ROOT/directory/name).read_bytes() for directory,names in FILES.items() for name in names}
pins={name:digest(raw) for name,raw in raws.items()}
assert all(pins[name]==pin for name,pin in PINNED.items())
baseline=json.loads(raws["BKL046-BN-dossier-revisione-v615/piano-candidato.json"])
for item in baseline["candidateParts"].values():
    if item["file"] in pins:
        assert pins[item["file"]]==item["sha256"]
qa=json.loads(raws["BKL046-BN-peer-R4-v642/riscontro-completo.json"])
case,=qa["cases"]
assert qa["preflightFrameReobservedAndMatchedReviewedFrame"]
assert case["releaseCommands"]==1 and case["verifiedXisfCount"]==24 and case["signedEvidence"]
assert case["readback"]["status"]=="RELEASE_CONFIRMED" and qa["pixInsightStarted"] is False
scan=json.loads(raws["BKL046-BN-launcher-v638/riscontro.json"])
assert not scan["canRequestAdmission"] and "R4_RESERVATION_RETAINED" in scan["reasons"]
legacy=json.loads(STREAM.read_bytes())
assert legacy["schema"]=="BKL046_STREAM34_OPERATOR_DEPLOYMENT_V1"
assert legacy["subjectSha256"] not in pins.values()
manifest={
  "schema":"BKL046-BN-review-dossier-v643",
  "scope":"BKL-046/BACKGROUND_NEUTRALIZATION/1719",
  "status":"REVIEW_DOSSIER_NOT_A_DEPLOYMENT_SUBJECT",
  "candidateRole":"review and compose the production binding",
  "matrixSha256":pins["BKL046-BN-passaggio-build-v592/matrice-prova.json"],
  "scientificControls":baseline["measure"],
  "artifacts":[{"path":name,"sha256":pin,"bytes":len(raws[name])} for name,pin in sorted(pins.items())],
  "testEvidence":{"peerContinuityInIsolatedR4":True,"syntheticXisfVerified":24,
    "isolatedReleaseCommands":1,"nativePixInsightRun":False},
  "otherAuthorizationChecked":{"schema":legacy["schema"],"subjectMatchesThisCandidate":False},
  "openBeforeReview":[
    "compose the deployment binding with a protected pinned authority",
    "wire the native path to the exact signed window assignment before close and verify the final peer attestation before release",
    "make preflight acceptance require identity and reviewed-frame equality and keep the peer bound through custodian exit",
    "rerun the exact integrated route under isolated R4, including failure, expiration and lost release reply",
  ],
  "openBeforeCanonicalAdmission":[
    "record independent ARB and RQ reviews for the final exact executable subject and production authority",
    "finish the qualified MARS recovery procedure and read back the canonical R4 state",
  ],
  "scientificClosure":False,"admissionRequested":False,"pixInsightStarted":False,
}
data=(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n").encode()
with (OUT/"dossier.json").open("xb") as file:
    file.write(data)
archive=OUT/"BKL046-BN-dossier-revisione-v643.zip"
with ZipFile(archive,"x",compression=ZIP_DEFLATED) as out:
    out.writestr("dossier.json",data)
    for name in sorted(raws):
        out.writestr(name,raws[name])
with ZipFile(archive) as check:
    assert check.testzip() is None
    assert len(check.namelist())==1+len(raws)
    assert check.read("dossier.json")==data
    assert all(check.read(name)==raw for name,raw in raws.items())
print(json.dumps({"dossierSha256":digest(data),"packageSha256":digest(archive.read_bytes()),
                  "filesVerified":len(raws),"deployable":False,"productionReviewsIssued":False},indent=2))
