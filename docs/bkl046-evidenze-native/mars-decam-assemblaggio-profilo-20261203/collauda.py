from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).parent))
from assembla import CATALOG,DESCRIPTOR,FIELDS,IMAGE,MODULES,OPERATION,library,render_script
node=sys.argv[1]
storage=Path("O:/")
def read(name): return (storage/name).read_bytes()
asset,sources=library(read)
pin=sha256(asset).hexdigest()
reservation="a876f9f3-37ee-4ac5-ac33-375aeba58942"
directory=f"O:/BKL046-render-fixture/{reservation}/"
state=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/state/active.json")
before=state.read_bytes()
scope=dict(reservation=reservation,operation=OPERATION,session=2,request="test-request")
params=dict(directory=directory,authority=dict(reservation=reservation,session=2,operation=OPERATION,
             guardianPid=20,parentPid=21,callerPid=22,parentFiletime="134406405993565989",
             activeSha256="a"*64,originalSha256="b"*64),endpoint=r"\\.\pipe\BKL046-MARS-PIPE-"+"c"*32,
             requestWaitMs=3000,plan=dict(scope=scope,nonce="d"*32,descriptorSha256=DESCRIPTOR,fields={}),inputs={})
profile=storage/"BKL046-MARS-DECam-profilo-Gaia-XSPD-20261203"
summary=json.loads((profile/"riscontro.json").read_bytes())
params["profile"]={key:summary[key] for key in ("configuredGaiaSha256","settingsSha256","descriptorSha256","slot")}
params["profile"].update(reservation=reservation,settings=json.loads((profile/"settings-candidata.json").read_bytes()))
params["plan"]["gaiaPaths"]=summary["gaiaPaths"]
for n,(field,digest) in enumerate(FIELDS.items(),1):
    fits=f"O:/BKL046-render-fixture/{field}.fits"
    calibrated=directory+f"stage-{n}-calibrated.xisf"
    model=directory+f"stage-{n}-model.xisf"
    params["plan"]["fields"][field]=dict(invocation=field+"-fixture",
        spfc=dict(field=field,inputFits=fits,inputFitsSha256=digest,outputXisf=calibrated),
        mgc=dict(inputXisf=calibrated,outputXisf=model))
    params["inputs"][field]=dict(fits=dict(path=fits,sha256=digest,byteLength=33517440),
                               binding=dict(inputSha256=digest,catalogSha256=CATALOG,pixInsightSha256=IMAGE))

def rejects(action,expected):
    try:
        action()
    except ValueError as exc:
        assert str(exc).startswith(expected),exc
    else:
        raise AssertionError(expected)

output,manifest=render_script(read,params,pin)
assert render_script(read,deepcopy(params),pin)==(output,manifest)
assert output.startswith(b"#engine v8\n") and b"#engine ECMA6" not in output
body=output.split(b"\n",1)[1]
syntax=subprocess.run([node,"--check","-"],input=body,capture_output=True,check=True)
assert syntax.stdout==b""
# Inspect the generated entry without a native File backend or an executable launch.
capture=body.rsplit(b"\nrunDecamPjsrEntry(",1)[0]+b"""
runDecamPjsrEntry=function(binding){
    if(binding.plan.scope.reservation!=='a876f9f3-37ee-4ac5-ac33-375aeba58942')throw Error('wrong entry');
    process.stdout.write(binding.authority.parentFiletime);
};
"""+b"\nrunDecamPjsrEntry("+body.rsplit(b"\nrunDecamPjsrEntry(",1)[1]
observed=subprocess.run([node,"-"],input=capture,capture_output=True,check=True)
assert observed.stdout==b"134406405993565989"
name=next(iter(MODULES))
rejects(lambda:library(lambda x:read(x)+(b"\n" if x==name else b"")),"DECAM_V8_SOURCE_PIN")
rejects(lambda:render_script(read,params,"0"*64),"DECAM_V8_LIBRARY_PIN")
conf=deepcopy(params)
conf["plan"]["fields"]["M20"]["mgc"]["outputXisf"]=directory+"stage-1-model.xisf"
rejects(lambda:render_script(read,conf,pin),"DECAM_V8_FIELD_PIN")
conf=deepcopy(params)
conf["authority"]["reservation"]="bd76b8fa-c629-44f8-94f8-e70c49524eed"
rejects(lambda:render_script(read,conf,pin),"DECAM_V8_SCOPE")
conf=deepcopy(params)
conf["profile"]["settings"]["consolePayloadRules"]=[{"test":"unapproved rule"}]
conf["profile"]["settingsSha256"]=sha256(json.dumps(conf["profile"]["settings"],sort_keys=True,separators=(",",":")).encode()).hexdigest()
rejects(lambda:render_script(read,conf,pin),"DECAM_V8_PROFILE")
conf=deepcopy(params)
conf["plan"]["gaiaPaths"].reverse()
rejects(lambda:render_script(read,conf,pin),"DECAM_V8_PROFILE")
assert before==state.read_bytes()
print(json.dumps(dict(manifest,sourceCount=len(sources),syntaxCheck="Node without engine directive",
                      deterministic=True,rejections=6,canonicalAdmissionRequested=False,
                      pixInsightStarted=False,activeSha256=sha256(before).hexdigest()),sort_keys=True))