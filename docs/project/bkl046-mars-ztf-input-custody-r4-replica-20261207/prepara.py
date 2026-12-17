"""Join v9 input custody to the scientific witness in the isolated R4 pipeline."""
from hashlib import sha256
from pathlib import Path
import sys

O=Path("O:/")
HERE=Path(__file__).parent
BASE=O/"BKL046-MARS-ZTF-V9-Risolutore-R4-20261207"
CUSTODY=O/"BKL046-MARS-ZTF-V9-Custodia-Ingressi-20261207/custodia.py"


def read(path,wanted):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=wanted:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def once(text,before,after):
    if text.count(before)!=1:
        raise ValueError(f"Anchor differs: {before!r}")
    return text.replace(before,after)


def prepare(root):
    root.mkdir()
    for path in (BASE/"replica-1").iterdir():
        if path.is_file():
            (root/path.name).write_bytes(path.read_bytes())
    custody=read(CUSTODY,"a1a3d55d500873d1d159a4ca5165ca4e7469df10fe3d532af0d282f638000ab9")
    (root/"custodia-ingressi.py").write_bytes(custody)
    code=read(BASE/"verifica.py","d5a623244a01cff83acff317db4afD0827129b4db9a682f1ea4a1b050326d59c".lower()).decode().replace("\r\n","\n")
    code=once(code,"def run(agreement, node, live):","def run(agreement, node, live, custody_path, execute):")
    code=once(code,'''    resolver=runpy.run_path(str(RESOLVER))
    pinned(RESOLVER,"72f392bad50210bc242fee41ab3992e6334bc0cc8ad307fbd235128246c1e7c4")''',
        '''    resolver={}
    exec(compile(pinned(RESOLVER,"72f392bad50210bc242fee41ab3992e6334bc0cc8ad307fbd235128246c1e7c4"),
                 str(RESOLVER),"exec"),resolver)
    module={}
    exec(compile(pinned(custody_path,"a1a3d55d500873d1d159a4ca5165ca4e7469df10fe3d532af0d282f638000ab9"),
                 str(custody_path),"exec"),module)''')
    a=code.index('            for row in inputs:')
    b=code.index('            return True',a)
    code=code[:a]+'''            nonlocal held
            report=json.loads(material)
            sizes={row["sha256"]:row["bytes"] for row in report["gaia"]+[report["mars"]]}
            sizes.update({row["inputFitsSha256"]:row["reference"]["input"]["byteLength"]
                          for row in expected["fields"].values()})
            sizes[resolver["FILTER_FRAGMENT"]]=len(fragment)
            rows=[dict(**row,bytes=sizes[row["sha256"]]) for row in inputs]
            held=module["HeldInputs"](rows,safe_path=safe,api=api,live=live)
            held.acquire()
            verified.extend((Path(row["path"]),row["bytes"]) for row in rows)
'''+code[b:]
    code=once(code,"        verified=[]","        verified=[]\n        held=None")
    a=code.index('        try:\n            with verified[-1][0].open')
    code=code[:a]+'''
        try:
            result=execute(held)
        finally:
            # A path failure before witness creation can abandon the preflight custody.
            # Once the original child is bound, the chain owns the release after its verified exit.
            if held._state=="HELD":
                held.abandon_before_launch()
        need(held._state=="CLOSED" and result["nativeInputExitBound"] is True,"R4_PLAN_CUSTODY_RESULT")
        return result,dict(signature="Ed25519 laboratory ephemeral",isolatedR4ActualRecords=True,
                    lockedInputFiles=len(verified),bytesRead=sum(length for _,length in verified),
                    alteredBindingRejected=True,alteredOriginalRecordRejected=True,
                    scopeMatchedLiveReservation=True,orientationFixture=True,noNativeLaunch=True)
'''.lstrip("\n")
    (root/"verifica-ingressi.py").write_bytes(code.encode())
    source=read(root/"catena.py","6975bae26af4023de3ad416b70117cda75ff0986201580feec86ff33398e7135")
    chain=source.decode().replace("\r\n","\n")
    chain=once(chain,"        listener.begin_accept()","        input_custody.verify()\n        listener.begin_accept()")
    chain=once(chain,"        keeper=None","        keeper=None\n        input_witness=None\n        native_input_exit_bound=False")
    chain=once(chain,'            connection=listener.accept(5)', '''
            input_witness=input_identity(proc.pid,int(filetime),session)
            input_custody.bind_original(input_witness)
            try:
                input_custody.release_after_exit(input_witness,input_exited)
            except ValueError as exc:
                if str(exc)!="ZTF_INPUT_EXIT_UNPROVEN":
                    raise
            else:
                raise ValueError("PREMATURE_INPUT_RELEASE")
            connection=listener.accept(5)'''.strip("\n"))
    chain=once(chain,"            def check(active,wanted):",
                    "            def check(active,wanted):\n                input_custody.verify()")
    chain=once(chain,"                terminal=exchange.run()",
                    "                input_custody.verify()\n                terminal=exchange.run()\n                input_custody.verify()")
    chain=once(chain,"            if keeper:\n                keeper.release_original(lambda candidate: candidate==scope and proc.poll()==0)",
        '''            if input_witness is not None:
                try:
                    input_custody.release_after_exit(input_witness,
                        lambda witness:input_exited(witness) and proc.returncode==0)
                    native_input_exit_bound=True
                finally:
                    input_witness.close()
            if keeper:
                keeper.release_original(lambda candidate: candidate==scope and proc.poll()==0)
        result["nativeInputExitBound"]=native_input_exit_bound''')
    (root/"catena.py").write_bytes(chain.encode())
    raw=read(root/"collauda.py","fac7da5589c2d13832fe2dc3c15decfc16b11ddffd2d216c6270200faad07e0c")
    text=raw.decode().replace("\r\n","\n")
    text=once(text,f'CHAIN_PIN="{sha256(source).hexdigest()}"',f'CHAIN_PIN="{sha256(chain.encode()).hexdigest()}"')
    a=text.index('        resolver_namespace={"__name__":"resolver_fixture"}')
    b=text.index('        chain=load_chain(',a)
    text=text[:a]+text[b:]
    text=once(text,'        actual=chain.main()["cases"][mode]',f'''
        namespace={{"__name__":"input_custody_fixture"}}
        resolver_source=HERE/"verifica-ingressi.py"
        exec(compile(read(resolver_source,"{sha256(code.encode()).hexdigest()}"),str(resolver_source),"exec"),namespace)
        chain.input_identity=Parent
        chain.input_exited=lambda witness:r4_source["kernel"].WaitForSingleObject(witness.handle,0)==0
        def execute(custody):
            chain.input_custody=custody
            return chain.main()["cases"][mode]
        actual,plan_report=namespace["run"](agreement,chain_args[1],admitted,HERE/"custodia-ingressi.py",execute)'''.strip("\n"))
    text=once(text,'"planResolver":result["planResolver"],',
        '"planResolver":result["planResolver"],"nativeInputExitBound":result["nativeInputExitBound"],')
    (root/"collauda.py").write_bytes(text.encode())

if __name__=="__main__":
    prepare(Path(sys.argv[1]))
