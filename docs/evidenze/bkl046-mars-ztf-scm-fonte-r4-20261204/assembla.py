from hashlib import sha256
from pathlib import Path
import sys

BASE,TARGET=map(Path,sys.argv[1:])

def digest(raw):
    return sha256(raw).hexdigest()

def verified(name,pin):
    data=(BASE/name).read_bytes()
    if digest(data)!=pin:
        raise ValueError(f"Pin differs for {name}")
    return data

def change(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f"Assembly seam differs: {old}")
    return text.replace(old,new)

def create():
    prior=verified("collauda.py","1dda8cd8622353dfb5637e64165df2599a7eab859789ad085c9f4559f7c6ac85").decode()
    source=TARGET/"fonte_r4.py"
    source_pin=digest(source.read_bytes())
    prior=change(prior,"        chain=load_chain(chain_args,live,grant[\"reservation\"])",
        f'''        r4_source={{"__name__":"read_only_r4_source"}}
        source=HERE/"fonte_r4.py"
        exec(compile(read(source,"{source_pin}"),str(source),"exec"),r4_source)
        session=wintypes.DWORD()
        if not r4_source["kernel"].ProcessIdToSessionId(os.getpid(),byref(session)) or session.value==0:
            raise ValueError("Original fixture session not proven")
        Parent=r4_source["ProcessWitness"]
        original_process=Parent(os.getpid(),int(grant["parentFiletime"]),session.value)
        guardian_process=None
        try:
            guardian_process=Parent(json.loads(acquired)["coordinatorPid"],int(grant["guardianCreationFiletime"]),session.value)
            record_pins={{"active.json":sha(acquired),grant["reservation"]+"-acquired.json":sha(acquired),
                         grant["reservation"]+"-original.json":sha(original)}}
            agreement=r4_source["ReadAuthority"](registry,directory_id=r4_source["identity"](registry,directory=True),
                reservation=grant["reservation"],original=original_process,guardian=guardian_process,
                caller_pid=os.getppid(),record_pins=record_pins)
            agreement.read()
        except BaseException:
            original_process.close()
            if guardian_process is not None:
                guardian_process.close()
            raise
        def admitted():
            return live() and agreement.read()["reservation"]==grant["reservation"]
        chain=load_chain(chain_args,admitted,grant["reservation"])''')
    prior=change(prior,'''            return dict(reservation=grant["reservation"],operation=OPERATION,session=session,
                        originalParentPid=os.getpid(),activeSha256=sha(acquired),originalSha256=sha(original))''',
        '''            row=agreement.read()
            if row["session"]!=session:
                raise ValueError("Replica session differs")
            return row''')
    prior=change(prior,"        kernel.CloseHandle(guardian)","""        if "original_process" in locals():
            original_process.close()
        if "guardian_process" in locals() and guardian_process is not None:
            guardian_process.close()
        kernel.CloseHandle(guardian)""")
    prior=change(prior,'grant.update(parentFiletime=filetime,fixtureExit17=exit17)',
                  'grant.update(parentFiletime=filetime,fixtureExit17=exit17,guardianCreationFiletime=exact_child_handle(guardian_proc))')
    prior=change(prior,"    original=canonical.read_bytes()\n    answers={}",f'''    original=canonical.read_bytes()
    canonical_probe={{"__name__":"read_only_canonical_probe"}}
    source=HERE/"fonte_r4.py"
    exec(compile(read(source,"{source_pin}"),str(source),"exec"),canonical_probe)
    try:
        canonical_probe["observe_operation_readonly"](canonical.parent)
    except ValueError as exc:
        if str(exc)!="ZTF_R4_OPERATION":
            raise
    else:
        raise ValueError("Canonical operation changed; re-anchor the test")
    answers={{}}''')
    prior=change(prior,"                actualTerminalFramingAndReadback=True,nativeExecutions=0,","                actualTerminalFramingAndReadback=True,originalR4ReadProviderUsed=True,\n                canonicalHistoricalOperationRejected=True,nativeExecutions=0,")
    prior=change(prior,'        actual=chain.main()["cases"][mode]','''        actual=chain.main()["cases"][mode]
        scenarios={"__name__":"read_only_r4_faults"}
        source=HERE/"prova_fonte.py"
        exec(compile(read(source,"1ad5fafe5868c898d34ff72ebe5215071a8913ed9b3a100b0940b419f60815df"),str(source),"exec"),scenarios)
        actual["readerDirectNegative"]=scenarios["verify_mutations"](
            r4_source,root=work,admission=agreement,acquired=acquired,original_raw=original) if mode=="ok" else 0''')
    prior=change(prior,'"readerNegativeCases":verified["negativeCases"] if verified is not None else 0}',
         '"readerNegativeCases":verified["negativeCases"] if verified is not None else 0,\n                               "readerDirectNegative":result["readerDirectNegative"]}')
    members={
        "catena.py":"9c67c1bd147dbc684ce111364411da59e35df3b66acdbaae81e363e2d28a6d43",
        "terminale.py":"8eaf4c927a8304d74fdbb297be177b4ee381bea146472bbc09153b4767bb6ea0",
    }
    for name in ("terminale.js","client.cjs","lettore.cjs","prova-lettore.cjs","ponte.cjs",
                 "autorita.cjs","consumo.cjs","descrittore-revisione.json"):
        members[name]=digest((BASE/name).read_bytes())
    bundle={name:verified(name,pin) for name,pin in members.items()}
    for name,raw in {**bundle,"collauda.py":prior.encode()}.items():
        with (TARGET/name).open("xb") as stream:
            stream.write(raw)

if __name__=="__main__":
    create()
