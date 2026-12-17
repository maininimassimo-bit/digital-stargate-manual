"""Entry used as a child of the operator. Reads one bind packet and uses inherited pipes."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).parent.parent
DEPS={
    "parent":("BKL046-MARS-PJSR-image-runtime-v385/padre_nativo.py",
              "6ffddf336956d89bd4e7e463dccd23acf4c29c0fb4db30a7921346f94d306b24"),
    "wire":("BKL046-MARS-roundtrip-operatore-node-v1/canale.py",
            "c7fa55db4aa29e671c26b981ecaebe38cea8371361a068e297ad2dc9da91af60"),
    "identity":("BKL046-MARS-roundtrip-padre-figlio-v1/identita.py",
                "3ec43f484c239bdf6d002d1b455fb033baee84c1ba13a2bf324aa92703c15eca"),
}


def load(role):
    rel,pin=DEPS[role]
    path=ROOT/rel
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError("PJSR_PARENT_ENTRY_PIN")
    namespace={"__file__":str(path),"__name__":"pjsr_entry_"+role}
    exec(compile(raw,str(path),"exec"),namespace)
    return namespace


def main():
    if len(sys.argv)==3 and sys.argv[1]=="--precheck":
        load("parent")["verify_prerequisites"](sys.argv[2])
        print("PJSR_PREREQUISITES_OK")
        return
    if len(sys.argv)!=1:
        raise ValueError("PJSR_PARENT_ENTRY_ARGUMENTS")
    wire=load("wire")
    raw=sys.stdin.buffer.readline(8193)
    if not raw.endswith(b"\n") or len(raw)>8192:
        raise ValueError("PJSR_PARENT_ENTRY_SIZE")
    bind=json.loads(raw,object_pairs_hook=wire["unique"])
    if set(bind)!={"parent_scope","grant","acknowledge","guardian_pid","request","nonce","operator","profile_sha256"}:
        raise ValueError("PJSR_PARENT_ENTRY_FIELDS")
    parent=load("parent")
    live=load("identity")["LiveProcess"]
    operator=bind.pop("operator")
    with live(operator["pid"]) as hold:
        channel=wire["ParentAuthority"](
            sys.stdin.buffer,sys.stdout.buffer,operator_pid=operator["pid"],
            reservation=bind["parent_scope"]["reservation"],operator_guard=lambda:hold.observe()==operator)
        result=parent["run_admitted"](
            **bind,authorize_start=lambda row:channel.exchange("START_NATIVE",row,timeout=20),
            authorize_close=lambda row:channel.exchange("CLOSE_NATURAL",row,timeout=24))
        if channel.exchange("OUTCOME",result,timeout=8) is not True:
            raise ValueError("PJSR_PARENT_ENTRY_OUTCOME")


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError) as exc:
        # Keep standard output reserved for the authority channel.
        print(str(exc),file=sys.stderr)
        raise SystemExit(13) from None
