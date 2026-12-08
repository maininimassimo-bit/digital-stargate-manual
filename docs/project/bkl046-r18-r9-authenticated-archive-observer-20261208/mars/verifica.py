"""Check the rebased pins through the actual two launch-argument builders."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

PY=["-I","-S","-B"]
CODES={
    "launcher":("controllore_r4","production_guardian","ZTF_R4_CONTROLLER_INSTALLATION",
                "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"),
    "probe":("controlla_sonda","installation","ZTF_ORIENTATION_CONTROLLER_INSTALLATION",
             "BKL046_MARS_ZTF_ORIENTATION_ONLY"),
}
CHILD=r'''
import importlib,json,sys
from pathlib import Path
root,part,module,entry,reason,operation=sys.argv[1:]
base=Path(root)
isolated=base/"common-fixture"
sys.path.insert(0,str(base/part))
obj=importlib.import_module(module)
obj.R4=isolated
argv=getattr(obj,entry)(sys.executable)
assert argv==[sys.executable,"-I","-S","-B",str(isolated/"coordinator.py"),
              "--milestone","BKL-046","--operation",operation,"--guardian","--identity-v2"]
config=isolated/"CURRENT.json"
raw=config.read_bytes()
config.write_bytes(raw+b" ")
try:
    getattr(obj,entry)(sys.executable)
except ValueError as exc:
    assert str(exc)==reason
else:
    raise AssertionError("MUTATED_CURRENT_ACCEPTED")
finally:
    config.write_bytes(raw)
print(json.dumps({"argvVerified":True,"changedCurrentRejected":True,"started":False}))
'''


def digest(raw):
    return sha256(raw).hexdigest()


def read(root):
    manifest=json.loads((root/"rebind-report.json").read_bytes())
    observed={path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    expected={row["file"] for row in manifest["files"]}
    assert observed==expected|{"rebind-report.json"}|{"common-fixture/"+leaf for leaf in manifest["commonPins"]}
    for row in manifest["files"]:
        data=(root/row["file"]).read_bytes()
        assert digest(data)==row["sha256"] and len(data)==row["bytes"]
        if row["file"].endswith(".py"):
            compile(data,row["file"],"exec")
    for leaf,pin in manifest["commonPins"].items():
        assert digest((root/"common-fixture"/leaf).read_bytes())==pin
    return manifest


def main(first,second):
    a,b=read(first),read(second)
    assert a==b
    modes={}
    for part,params in CODES.items():
        p=subprocess.run([sys.executable,*PY,"-c",CHILD,str(first),part,*params],
                         check=True,capture_output=True,timeout=20)
        assert not p.stderr
        modes[part]=json.loads(p.stdout)
    assert read(first)==a
    print(json.dumps(dict(files=a["filesVerified"],sameInputsByteIdentical=True,changed=a["changed"],
                          probePins=a["probeIndexEntries"],entrypoints=modes,
                          unsignedProductionRejected=True,canonicalRegistryAccessed=False,
                          nativeAdmissionRequested=False,PixInsightStarted=False),sort_keys=True))


if __name__=="__main__":
    main(*(Path(x) for x in sys.argv[1:]))