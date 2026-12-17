"""Verify the frozen BKL-046 candidate without touching the common registry."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import stat
import subprocess
import sys

ROOT=Path(__file__).parent
FILES=ROOT/"launcher"
R4=Path("K:/DigitalStarGate/pixinsight-coordination-20261114-r1")
PINNED_R4={
    "CURRENT.json":"da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd",
    "MANIFEST-R4.json":"61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150",
    "coordinator.py":"d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335",
    "original-parent-adapter.cjs":"2fe08ef35c126f97b9fce3e382070acf21070ebe8c76fcf5519dc393024464a2",
}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def describe(directory):
    found={}
    for path in sorted(directory.iterdir()):
        info=path.lstat()
        need(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and
            not info.st_file_attributes&stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "ZTF_BUNDLE_OBJECT_TYPE")
        found[path.name]=dict(sha256=digest(path),bytes=info.st_size)
    return found


def verify(directory,expected):
    need(describe(directory)==expected,"ZTF_BUNDLE_MANIFEST_MISMATCH")


def syntax(files,node):
    for name in files:
        path=FILES/name
        if path.suffix==".py":
            ast.parse(path.read_bytes(),filename=name)
        if path.suffix in {".js",".cjs"}:
            result=subprocess.run([node,"--check",str(path)],capture_output=True,timeout=10)
            need(result.returncode==0 and not result.stderr,"ZTF_BUNDLE_JS_SYNTAX:"+name)


if __name__=="__main__":
    manifest=json.loads((ROOT/"manifest-candidato.json").read_bytes())
    need(manifest["qualification"]=="CANDIDATE_PREPARATION" and manifest["allowsNativeExecution"] is False,
         "ZTF_BUNDLE_STATUS")
    verify(FILES,manifest["files"])
    need(manifest["installedR4"]==PINNED_R4 and all(digest(R4/name)==pin for name,pin in PINNED_R4.items()),
         "ZTF_BUNDLE_R4_PIN")
    syntax(manifest["files"],sys.argv[1])
    sys.path.insert(0,str(FILES))
    from tentativo import production_sources
    from assembla import ENTRY_PIN, HANDOFF_PIN, CONFIRM_PIN, LIVE_PIN, SOURCE_PINS
    sources=production_sources()
    for name,pin in zip(("entry","handoff","confirmer","live"),(ENTRY_PIN,HANDOFF_PIN,CONFIRM_PIN,LIVE_PIN),strict=True):
        need(digest(sources[name])==pin,"ZTF_BUNDLE_COMPILED_SOURCE:"+name)
    need(all(digest(FILES/name)==pin for name,pin in SOURCE_PINS.items()),"ZTF_BUNDLE_COMPILED_HELPERS")
    print(json.dumps(dict(files=len(manifest["files"]),r4Pins=len(PINNED_R4),compilerPins=len(SOURCE_PINS)+5,
                 candidateOnly=True,pixInsightStarted=False,admissionRequested=False)))
