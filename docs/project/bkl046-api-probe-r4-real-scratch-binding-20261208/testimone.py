"""Exercise the pinned candidate's admission-reader checks with real Win32 self facts."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys


def verified(path,digest):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=digest:
        raise ValueError("PIN:"+Path(path).name)
    return raw


def main():
    source,source_pin,parent,parent_pin,state_arg,descriptor,descriptor_pin=sys.argv[1:]
    state=Path(state_arg).resolve(strict=True)
    if state.name!="state" or not state.parent.name.startswith("DSG-custody-"):
        raise ValueError("Expected fixture state")
    scope=json.loads(verified(descriptor,descriptor_pin))["scope"]
    launch=ast.parse(verified(parent,parent_pin))
    methods=[n for n in launch.body if isinstance(n,ast.FunctionDef) and n.name=="publish_launch_identity"]
    if len(methods)!=1:
        raise ValueError("Launch publication method")
    ns={}
    exec(compile(ast.Module(body=methods,type_ignores=[]),parent,"exec"),ns)

    module=dict(__name__="scratch_own_admission")
    exec(compile(verified(source,source_pin),source,"exec"),module)
    # Redirect only this test-process module's record root. The installed bytes stay pinned.
    module["ROOT"]=state
    self_facts=module["CurrentSelfFacts"]()
    ns["publish_launch_identity"]()
    owns=None
    first_error=None
    reads=[]
    reservation=None

    class ScratchEvidence:
        def read_common(self,path,root,*,limit,reservation_id=None):
            leaf=Path(path)
            allowed={"active.json",reservation+"-acquired.json",reservation+"-original.json"}
            if Path(root)!=state or leaf.parent!=state or leaf.name not in allowed or reservation_id!=reservation or limit!=4096:
                raise ValueError("Scratch read surface")
            before=leaf.stat()
            if before.st_nlink!=1 or before.st_size>limit or before.st_file_attributes&0x400:
                raise ValueError("Scratch file identity")
            out=leaf.read_bytes()
            if len(out)!=before.st_size:
                raise ValueError("Scratch byte count")
            reads.append(leaf.name)
            return out

    def sources():
        verified(source,source_pin)
        verified(parent,parent_pin)
        verified(descriptor,descriptor_pin)
        return True

    for raw in sys.stdin.buffer:
        message=json.loads(raw)
        action=message["action"]
        if action=="arm":
            if owns is not None or not module["reservation"](message["reservation"]):
                raise ValueError("Fixture arm")
            reservation=message["reservation"]
            reader=module["FixedOwnBindingReader"](reservation,ScratchEvidence())
            owns=module["OwnAdmission"](scope,reservation,current_self=self_facts,reader=reader,verify_sources=sources)
            result={"armed":True}
        elif action=="verify":
            before=len(reads)
            try:
                valid=owns.verify("ISOLATED_REAL_PARENT",scope)
                if valid is not None:
                    raise ValueError("Non-None owner verification")
                result={"accepted":True,"recordReads":len(reads)-before,
                        "signatureSizes":[len(item["signature"]) for item in owns._preimages.values()],
                        "actualProcessBirthExact":owns.current_facts==self_facts.collect()}
            except ValueError as error:
                if first_error is None:
                    first_error=error
                result={"accepted":False,"error":str(error),"sticky":owns.failed,
                        "firstErrorPreserved":owns.first_error is first_error,"recordReads":len(reads)-before}
        elif action=="exit":
            return int(message["code"])
        else:
            raise ValueError("Unknown fixture command")
        print(json.dumps(result,sort_keys=True),flush=True)
    raise ValueError("Unexpected fixture EOF")


if __name__=="__main__":
    raise SystemExit(main())
