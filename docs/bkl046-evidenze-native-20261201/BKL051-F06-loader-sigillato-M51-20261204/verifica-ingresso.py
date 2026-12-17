from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile


HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"BKL051-F06-ingresso-candidata-M51-20261204"/"verifica.py"
OLD_SHA="06e87c4789af6cd803ed30b544d5638491a4deB247b9561eb6301c0eab2f6039".lower()
FIXTURE=Path("O:/BKL051-F06-rq-v10-gui-375bd195")
CANDIDATE=Path("O:/BKL051-M51-F06-candidata-ingresso-operativo-20261204")
PUBLICATION=HERE/"F06-M51-ingresso-operativo-candidata.zip"
ARCHIVE="a3f6b0c813c96619eb12f9b1ac4ede6dcb7fada9d5e2f26f0b7e893bb09eb17a"
SUBJECT="3a8e3c275a9f63f0fbcda3f1952e90a6b3ccdd52ff916818edb814b871970fd3"


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok,message):
    if not ok:
        raise ValueError(message)


def main():
    node,target=map(Path,sys.argv[1:])
    need(digest(OLD.read_bytes())==OLD_SHA,"F06_PINNED_INGRESS_HARNESS")
    need(digest(PUBLICATION.read_bytes())==ARCHIVE,"F06_ARCHIVED_INGRESS_CANDIDATE")
    base=runpy.run_path(str(OLD))
    files={}
    for name in ("avvia-ingresso.cjs","ingresso.cjs"):
        raw=(FIXTURE/name).read_bytes()
        need(digest(raw)==base["SUPPORT"][name],"F06_PINNED_INGRESS_WRAPPER")
        needle=b"        if(!imports.has(id))"
        need(raw.count(needle)==1,"F06_INGRESS_ALLOWLIST_EDIT")
        raw=raw.replace(needle,b"        if(id==='node:util')return Object.freeze({types:Object.freeze({isProxy:require('node:util').types.isProxy})});\n"+needle)
        files[name]=raw
        output=HERE/name
        if output.exists():
            need(output.read_bytes()==raw,"F06_WRAPPER_REREAD")
        else:
            with output.open("xb") as file:
                file.write(raw)

    with tempfile.TemporaryDirectory(prefix="f06-outer-ingress-",dir="O:/") as work:
        temporary=Path(work)
        for name,raw in files.items():
            (temporary/name).write_bytes(raw)
        entry_test=FIXTURE/"run-entry.test.cjs"
        need(digest(entry_test.read_bytes())==base["SUPPORT"][entry_test.name],"F06_PINNED_INGRESS_TEST")
        (temporary/entry_test.name).write_bytes(entry_test.read_bytes())
        # Only the local package filename changed. The original fixture still verifies the exact archive and subject.
        raw=OLD.read_bytes().replace(b"F06-M51-candidata-revisione.zip",b"F06-M51-ingresso-operativo-candidata.zip")
        scope={"__name__":"f06_pinned_ingress_regression","__file__":str(OLD)}
        exec(compile(raw,str(OLD),"exec"),scope)
        scope.update(HERE=temporary,CANDIDATE=CANDIDATE,FIXTURES=temporary,ZIP_PIN=ARCHIVE,SUBJECT_PIN=SUBJECT,
                     SUPPORT={**base["SUPPORT"],**{name:digest(content) for name,content in files.items()}})
        report=temporary/"ingress.json"
        saved=sys.argv[:]
        try:
            sys.argv=[str(OLD),str(node),str(report)]
            scope["main"]()
        finally:
            sys.argv=saved
        result=json.loads(report.read_bytes())
    result["outerWrapperSha256"]={name:digest(raw) for name,raw in files.items()}
    result["canonicalAdmission"]=False
    with target.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(result,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()