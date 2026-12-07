from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE=Path(__file__).parent
O=Path("O:/")
code=runpy.run_path(str(HERE/"replica"/"risolvi.py"))
static=(O/"BKL046-MARS-ZTF-Ingressi-Piano-v9-20261207/candidato/piano-statico.json").read_bytes()
geometry=(O/"BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/geometria-coni.json").read_bytes()
material=(O/"BKL046-rendiconto-v293-preparazione/fonti/launcherInputs.json").read_bytes()
actual=json.loads(static)
reservation="7507bd82-dae9-4add-a082-e7209dee48f3"
r4=dict(operation=code["SCIENCE"],reservation=reservation,session=2,originalParentPid=37,
        activeSha256="a"*64,originalSha256="b"*64)
pipe=r"\\.\pipe\BKL046-MARS-PIPE-"
binding=dict(operation=code["SCIENCE"],subjectSha256=actual["subjectSha256"],entrySha256=actual["entrySha256"],
             request="fixture",reservation=reservation,session=2,descriptorSha256=code["DESCRIPTOR"],nonce="d"*32,
             activeSha256=r4["activeSha256"],originalSha256=r4["originalSha256"],originalParentPid=r4["originalParentPid"],
             workRoot="O:/fixture/"+reservation,xspdEndpoint=pipe+"e"*32,endpoint=pipe+"f"*32,profileSlot=221,
             orientation={field:dict(transform="flipY",pixelCenterOffset=0.5,maxArcsec=0.01)
                          for field in ("Orion","M20")},invocations={"Orion":"first","M20":"second"})


def attempt(mode):
    signed=lambda _:mode!="unsigned"
    row=deepcopy(binding)
    live=deepcopy(r4)
    if mode=="priorOperation":
        live["operation"]="BKL046_MARS_UI_QUALIFICATION_DSG_SHARED_1719_001"
    if mode=="wrongOriginal":
        live["originalSha256"]="0"*64
    if mode=="wrongSession":
        live["session"]=3
    if mode=="wrongSubject":
        row["subjectSha256"]="0"*64
    if mode=="foreignDescriptor":
        row["descriptorSha256"]="c"*64
    if mode=="aliasedEndpoint":
        row["endpoint"]=row["xspdEndpoint"]
    if mode=="foreignRoot":
        row["workRoot"]="O:/fixture/other"
    if mode=="badOrientation":
        row["orientation"]["Orion"]["maxArcsec"]=0
    if mode=="replayedInvocation":
        row["invocations"]["Orion"]=row["invocations"]["M20"]

    def paths(root,inputs,outputs):
        assert root==binding["workRoot"] and len(set(outputs))==10 and len(inputs)==8
        assert all(path.startswith(root+"/") for path in outputs)
        assert inputs[0]["sha256"]==actual["fields"]["Orion"]["inputFitsSha256"]
        return mode!="staleDestination"

    try:
        plan=code["resolve"](static,geometry,material,admitted=live,run_binding=row,verify_signed_launch=signed,verify_paths=paths)
    except ValueError as exc:
        return str(exc)
    assert plan["scope"]["reservation"]==reservation and plan["fields"]["M20"]["invocation"]=="second"
    assert plan["xspd"]["directory"]==binding["workRoot"]+"/"
    return "bound_for_fixture"


cases={"ordinary":"bound_for_fixture","unsigned":"ZTF_PLAN_AUTHORITY","priorOperation":"ZTF_PLAN_R4",
       "wrongSession":"ZTF_PLAN_R4","wrongOriginal":"ZTF_PLAN_R4","wrongSubject":"ZTF_PLAN_BINDING","aliasedEndpoint":"ZTF_PLAN_ENDPOINTS",
       "foreignRoot":"ZTF_PLAN_ROOT","badOrientation":"ZTF_PLAN_ORIENTATION","replayedInvocation":"ZTF_PLAN_FIELDS",
       "staleDestination":"ZTF_PLAN_PATH_CUSTODY","foreignDescriptor":"ZTF_PLAN_DESCRIPTOR"}
for mode,expected in cases.items():
    outcome=attempt(mode)
    assert outcome==expected,(mode,outcome)
print(json.dumps(dict(schema="BKL046_MARS_ZTF_V9_DYNAMIC_PLAN_FIXTURE",staticSha256=sha256(static).hexdigest(),
      cases=cases,authorityFixture=True,r4AdmissionFixture=True,scientificClosures=0,pixInsightStarted=False),
      indent=2,sort_keys=True))
