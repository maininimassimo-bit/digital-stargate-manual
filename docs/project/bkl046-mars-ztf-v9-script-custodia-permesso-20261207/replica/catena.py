from base64 import b64encode
import ctypes
from ctypes import wintypes
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic
from uuid import uuid4

STORE, NODE, DEPS, CUSTODY, WINDOWS, HERE = map(Path, sys.argv[1:])
sys.path.insert(0,str(DEPS))
from astropy.io import fits
import numpy as np

OPERATION="BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
RECEIPT_SHA="41ec073f4050587a5e672f06771329ab8434ff9e9b368f9bbb6b0a00c0ebbe4e"
PINS={
    "xisf": ("BKL046-MARS-ZTF-XISF-custodia-20261204/verifica.py","4b947a5414c60eb3dd84121a82da392146531fd4162696f73b952a0ec9206cad"),
    "orion": ("BKL046-MARS-ZTF-ricevuta-Orion-20261204/padre.py","dde119690be6b314fb39e14835834387a3c56a87d665be71af86697f89dcd102"),
    "consent": ("BKL046-MARS-ZTF-consenso-M20-20261204/consenso.py","e71e95ee975cb99bbb1eb3f9dc8ccdfea05e6331bf2f07c59657993f5f8bf032"),
    "m20": ("BKL046-MARS-ZTF-riscontro-terminale-M20-20261204/verifica.py","09cd6504a8cf95da87d07015c5ce1e82cf1aebE8f06d9d22068752cc356b265c".lower()),
    "pipe": ("BKL046-MARS-DECam-attesta-mailbox-20261203/pipe_locale.py","5e05286da8fc0c27782b04a3c18153adadbee86e0f273ee30dd28a0598e06a2d"),
    "client": ("BKL046-MARS-ZTF-consenso-M20-20261204/client.cjs","c51bfc3f17af7dedb6aaf0467d061c4070134940387293f6a2f635f138d96539"),
    "receipt": ("BKL046-MARS-ZTF-ricevuta-Orion-20261204/ricevuta.js","8f47e982e66a806c92daaf4e8a9032000655ce210780c0587eda34a86f9d5219"),
    "continuation": ("BKL046-MARS-ZTF-consenso-M20-20261204/continua.js","dcc599209944db16ace4dfb363e2965edf7cdcda642dc7af55a523c18b888f25"),
}


def sha(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    raw=path.read_bytes()
    if sha(raw)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return raw


def import_pinned(name,args):
    local = {"orion":("padre-v2.py","00b405a7847556322b809c0d96bb2888e1574ddac07c3c427b1b3de5f6c327a2"), "consent":("consenso-v2.py","a2c928d1c47da82670fda76a5295c3541c8c6e7f4cbf188cefb46161c78f53f4")}
    if name in local:
        source,pin=local[name]
        return compile_source(read(FIXTURE_FILES/source,pin),name,args)
    source,pin=PINS[name]
    return compile_source(read(STORE/source,pin),name,args)


def compile_source(raw,name,args):
    value={"__name__":"archived_"+name}
    backup=sys.argv
    try:
        sys.argv=[backup[0],*(str(arg) for arg in args)]
        exec(compile(raw,"pinned-"+name,"exec"),value)
    finally:
        sys.argv=backup
    return value


def input_files():
    folder=STORE/"BKL046-MARS-ZTF-ingressi-codificati-20261204"
    receipt=json.loads(read(folder/"riscontro.json",RECEIPT_SHA))
    return {field:read(folder/meta["output"]["name"],meta["output"]["sha256"])
            for field,meta in receipt["fields"].items()}


def generate_xisf(parser,source,bad):
    parse,ns=parser["product_parser"]()
    with fits.open(BytesIO(source),memmap=False) as stack:
        header, base=stack[0].header.copy(),stack[0].data.astype(np.float32)
    model=np.broadcast_to((np.arange(base.shape[1],dtype=np.float32)%113-56)/131072,base.shape)
    keep=base!=0
    values=model[keep]
    middle=values.size//2
    median=np.partition(values,middle)[middle]
    corrected=np.zeros(base.shape,dtype=np.float32)
    corrected[keep]=(base[keep].astype(np.float64)-values.astype(np.float64)+float(median)).astype(np.float32)
    if bad:
        y,x=np.argwhere(keep)[0]
        corrected[y,x]=np.nextafter(corrected[y,x],np.float32(1))
    return parse,{name:parser["fixture_data"](header,img.astype("<f4",copy=False).tobytes(),ns)
                  for name,img in (("calibratedImage",base),("model",model),("treatedImage",corrected))}


def run(mode, clients, deps, inputs):
    orion,continuation,m20,parser,api,safe,cust,LocalPipe=deps
    parse,images=generate_xisf(parser,inputs["Orion"],mode=="badXisf")
    import types
    stage=types.ModuleType("spfc_stage_readback")
    property_file=FIXTURE_FILES/"proprieta.py"
    exec(compile(read(property_file,"c1ee5c5c35f70bf71203f47119bfa24210369cd768f2ae5098d8cb875a5a86aa"),str(property_file),"exec"),stage.__dict__)
    generator={"__name__":"fixture_stage_serialization","SPFC_PROPERTY_MODULE":stage,
               "SPFC_TEST_PATHS":(STORE,DEPS,HERE)}
    stage_fixture=FIXTURE_FILES/"fixture_spfc.py"
    exec(compile(read(stage_fixture,"410080ec68b2f6b9313f110abd283b60c0fcd316f7bfdb4ebdc612dccc9b9f90"),str(stage_fixture),"exec"),generator)
    terms=dict(zip((stage.PREFIX+name for name in stage.TYPES),
                    (1.39,0.06,2.4,2.7,311,0.97,1),strict=True))
    images["calibratedImage"]=generator["fixture"](images["calibratedImage"],"inline",terms,
          "missing" if mode=="orionSpfcMissing" else None)
    _,ns=parser["product_parser"]()
    with fits.open(BytesIO(inputs["M20"]),memmap=False) as stack:
        m20_before=parser["fixture_data"](stack[0].header,stack[0].data.astype("<f4").tobytes(),ns)
    m20_xisf=generator["fixture"](m20_before,"inline",terms,"missing" if mode=="m20SpfcMissing" else None)
    diagnostic=b"SIMULATED native diagnostic: explicit no atlas coverage"
    console=b"M20 fixture\r\n"+diagnostic+b"\r\n"
    captures={**images,"before":m20_xisf,"after":m20_xisf,"console":console}
    roles={"baseline":"calibratedImage","model":"model","treatment":"treatedImage"}
    address=resolved_plan["endpoint"]
    get_peer=ctypes.WinDLL("kernel32",use_last_error=True).GetNamedPipeClientProcessId
    get_peer.argtypes=(wintypes.HANDLE,ctypes.POINTER(wintypes.ULONG))
    get_peer.restype=wintypes.BOOL
    with tempfile.TemporaryDirectory(prefix="ZTF-chain-",dir=HERE) as temporary, LocalPipe(address) as listener:
        root=Path(temporary)/str(uuid4())
        root.mkdir()
        get_session=ctypes.WinDLL("kernel32",use_last_error=True).ProcessIdToSessionId
        get_session.argtypes=(wintypes.DWORD,ctypes.POINTER(wintypes.DWORD))
        get_session.restype=wintypes.BOOL
        current_session=wintypes.DWORD()
        import os
        if not get_session(os.getpid(),ctypes.byref(current_session)) or current_session.value==0:
            raise ValueError("Interactive fixture session required")
        scope=dict(operation=OPERATION,reservation=root.name,request="integrated-test",session=current_session.value)
        plan_scope=resolved_plan["scope"]
        if any(plan_scope[key]!=scope[key] for key in ("operation","reservation","session")):
            raise ValueError("Resolved plan R4 scope differs")
        scope["request"]=plan_scope["request"]
        binding={**scope,"field":"Orion","invocation":"orion-fixture","nonce":resolved_plan["nonce"],
                 "descriptorSha256":sha(read(FIXTURE_FILES/"descrittore.json","3ff4d09d4eccf9226f5fbd16fc0810e10f0d8a1a9f037fe354cff17cf2b960f7"))}
        if binding["descriptorSha256"]!=resolved_plan["launchDescriptorSha256"]:
            raise ValueError("Resolved plan descriptor differs on wire")
        geometry=json.loads(read(FIXTURE_FILES/"gaia-coni.json","16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740"))["offlineSearchFootprints"]
        cone_ids=[cone["id"] for field in ("Orion","M20") for cone in geometry[field]["cones"]]
        catalog="u:/coordinatore-r4-bkl046/gaia-dr3-sp-pixinsight-small-1.0.0"
        paths=[f"{catalog}/gdr3sp-1.0.0-s-{index:02}.xpsd" for index in range(1,5)]
        profile=dict(paths=paths,grid=[336,2,343],spectrumBits=8)
        subject="8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9"
        evidence=orion["wire"]({k:v for k,v in binding.items() if k!="field"} | {
            "schema":"BKL046_ZTF_GAIA_OBSERVATION_V1","subjectSha256":subject,
            "before":profile,"after":profile,
            "cones":[dict(id=entry,sourceCount=1,withFiniteSpectrum=1) for entry in cone_ids],
        })
        pins={}
        for name,raw in captures.items():
            field="Orion" if name in images or name=="gaiaObservation" else "M20"
            n=1 if field=="Orion" else 2
            leaf=root/f"stage-{n}-{cust['ARTIFACTS'][name][0]}"
            with leaf.open("xb") as file:
                file.write(raw)
            pins[name]=(leaf,len(raw),sha(raw),cust["identity"](leaf))
        declared={role:dict(byteLength=pins[name][1],sha256=pins[name][2]) for role,name in roles.items()}
        declared["gaia"]=dict(byteLength=len(evidence),sha256=sha(evidence))
        terminal_pins={name:dict(byteLength=pins[name][1],sha256=pins[name][2],
                            objectId=f"ntfs:{pins[name][3][0]:016x}:{pins[name][3][1]:032x}")
                       for name in ("before","after","console")}
        for name,expected in (("conferma.js","0dba1e20a7e1d38b0f279ad2d1ced9c987e71b25696c66551f7c9826c8f4bcf8"),("client-confirm.cjs","56ac36a35b2f0d9241e54ce77ede5828a564037b2e6d67d5a37a5191a050be22")):
            (clients/name).write_bytes(read(FIXTURE_FILES/name,expected))
        conf=compile_source(read(FIXTURE_FILES/"conferma.py","9faa7288a7fd8afc7f6760d175375ab1e55278190f7dbb976fd0aabd44b031a5"),"stdio-handoff",())
        handoff_receipt=prepared_handoff.handoff_receipt()
        proof={**handoff_receipt,"descriptorSha256":binding["descriptorSha256"],"nonce":binding["nonce"]}
        confirmation=conf["HandoffConfirmation"](scope=plan_scope,proof=proof,
            admitted=replica_records(current_session.value),signed_plan_endpoints=(address,resolved_plan["xspdEndpoint"]))
        launch_pin=confirmation.launch_pin()
        build_root=FIXTURE_FILES.parent
        compiler=compile_source(read(build_root/"assembla.py","84286519cb0b44e52071840a612768f07c7f60e2e6095d296e4237d5ae4a9cfc"),
            "build-pjsr",())
        startup,script_pins=compiler["build"](entry=Path(proof["root"])/"candidata-pjsr.js",
            handoff=STORE/"BKL046-MARS-ZTF-V9-Handoff-PJSR-20261207/handoff.js",
            confirmer=FIXTURE_FILES/"conferma.js",host=build_root/"host-testimone.js",
            reviewed_host_sha256="99c6056b63578cdc66247c679862e4504a5a521871d8522477949fe2ef703e3f",
            receipt=handoff_receipt,confirmation=launch_pin,nonce=proof["nonce"])
        from tools.scientific_transients.native_read_locks import NativeReadLocks
        prepared_handoff.stage_startup(startup,script_pins["startupScriptSha256"],NativeReadLocks)
        prepared_pins=prepared_handoff.verify_before_launch()
        startup_permit=prepare_launch_permit(prepared_pins)
        packed=b64encode(orion["wire"](dict(binding=binding,invocation="m20-fixture",artifacts=declared,
                                           terminalPins=terminal_pins,handoff=dict(pin=launch_pin,scope=plan_scope,proof=proof,startupScriptSha256=prepared_pins["startupScriptSha256"])))).decode("ascii")
        input_custody.verify()
        listener.begin_accept()
        confirmation_pipe=LocalPipe(confirmation.endpoint)
        try:
            confirmation_pipe.begin_accept()
            proc=prepared_handoff.create_original(startup_permit,lambda _:
                subprocess.Popen([str(NODE),str(clients/"client.cjs"),address,packed,mode],
                                 stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW))
        except BaseException:
            confirmation_pipe.close()
            raise
        keeper=None
        input_witness=None
        native_input_exit_bound=False
        accepted=False
        sent=False
        terminal=None
        result={}
        bound_reader=None
        verification=[]
        spfc_verified=[]
        try:
            filetime,session=m20["windows_identity"](proc)
            if session!=scope["session"]:
                raise ValueError("Witness session differs from parent fixture")
            input_witness=input_identity(proc.pid,int(filetime),session)
            input_custody.bind_original(input_witness)
            try:
                input_custody.release_after_exit(input_witness,input_exited)
            except ValueError as exc:
                if str(exc)!="ZTF_INPUT_EXIT_UNPROVEN":
                    raise
            else:
                raise ValueError("PREMATURE_INPUT_RELEASE")
            try:
                confirmation.confirm(confirmation_pipe.accept(5),original=input_witness,
                    read_live=lambda:replica_records(current_session.value),
                    verify_held=lambda _: {**prepared_handoff.verify_original(proc),
                        "descriptorSha256":binding["descriptorSha256"],"nonce":binding["nonce"]})
            finally:
                confirmation_pipe.close()
            connection=listener.accept(5)
            def same_peer(active):
                peer=wintypes.ULONG()
                return (active==binding and get_peer(connection.fileno(),ctypes.byref(peer)) and peer.value==proc.pid
                        and proc.poll() is None and m20["windows_identity"](proc)==(filetime,session))
            keeper=cust["HeldArtifacts"](root,scope=scope,invocations={"Orion":"orion-fixture","M20":"m20-fixture"},
                safe_path=safe,api=api,assert_live=lambda _:same_peer(binding),attested_identity=lambda s,n,b,p:pins[(s["field"],n) if n in {"xspdBefore","xspdAfter"} else n][3])

            namespace=compile_source(read(FIXTURE_FILES/"gaia_attestation.py","146b8ead9b48d5486f706cc4e2fd465ba9591356d9691ba813347b007590b68c"),"gaia-attestation",())
            gaia_slot={**scope,"field":"Orion","invocation":"orion-fixture"}
            def bind_created(slot,role,identity):
                if slot!=gaia_slot or role!="gaiaObservation" or role in pins:
                    raise ValueError("GAIA_ADAPTER_SCOPE")
                pins[role]=(root/"stage-1-gaia-observation.json",len(evidence),sha(evidence),identity)
            gaia=namespace["capture_observation"](evidence,root=root,slot=gaia_slot,
                subject_sha256=subject,descriptor_sha256=binding["descriptorSha256"],nonce=binding["nonce"],
                paths=paths,cone_ids=cone_ids,owner=keeper,safe_path=safe,
                assert_live=lambda slot:slot==gaia_slot and same_peer(binding),
                stat_identity=cust["stat_identity"],bind_created=bind_created)
            if any(gaia["capture"][key]!=value for key,value in declared["gaia"].items()):
                raise ValueError("GAIA_146b8ead9b48d5486f706cc4e2fd465ba9591356d9691ba813347b007590b68c_DIFFERS")
            declared["gaia"]=gaia["capture"]

            xspd=compile_source(read(FIXTURE_FILES/"xspd_custody.py","91059c8f37f32ad731b77560e4bd9ab2237eeb59221ba3576e915de4f07b417a"),"xspd-adapter",())
            verifier=compile_source(read(FIXTURE_FILES/"verifica-xspd.py","a418c79fb78a323fb37684f8af9c0a1c868ad59e68cca4278e5c42b928a2b078"),"xspd-verifier",())
            factory=verifier["INSTALLED"].read_bytes()
            fragment=verifier["SOURCE"].read_bytes()
            from base64 import b64decode
            exports={key:b64decode(value) for key,value in verifier["fixture"](factory,fragment).items()}
            xspd_scope={**scope,"subjectSha256":subject,"descriptorSha256":binding["descriptorSha256"],"nonce":binding["nonce"]}
            invocations={"Orion":"orion-fixture","M20":"m20-fixture"}
            spectrum=xspd["SpectralEvidence"](scope=xspd_scope,invocations=invocations,owner=keeper,
                live=lambda _:same_peer(binding),verifier=verifier,factory=factory,baseline=factory,
                merged=exports["readback"],fragment=fragment)
            spectral_pins=[]
            def verify_profile(field):
                for phase in ("before","after"):
                    role=xspd["ROLES"][phase]
                    n=cust["FIELDS"][field]
                    path=root/f"stage-{n}-{cust['ARTIFACTS'][role][0]}"
                    altered=(field=="Orion" and mode=="orionQeDrift" or field=="M20" and mode=="m20QeDrift")
                    raw=exports["altered" if altered and phase=="after" else "regenerated"]
                    current={**xspd_scope,"field":field,"phase":phase,"invocation":invocations[field]}
                    if mode=="orionXspdForeign" and field=="Orion" and phase=="before":
                        current["session"]+=1
                    if mode=="m20XspdMissing" and field=="M20" and phase=="after":
                        raise ValueError("ZTF_XSPD_EXPORT_MISSING")
                    with path.open("xb") as file:
                        file.write(raw)
                    pins[field,role]=(path,len(raw),sha(raw),cust["identity"](path))
                    spectrum.verify_export(current,byte_length=len(raw),sha256_hex=sha(raw))
                    spectral_pins.append(field+":"+phase)

            def get(slot,name):
                leaf,size,pin,identity=pins[name]
                return keeper.read(slot,name,size,pin),identity

            roles_spfc={"calibratedImage":"Orion","before":"M20","after":"M20"}
            records={}
            for name,field in roles_spfc.items():
                invocation="orion-fixture" if field=="Orion" else "m20-fixture"
                claim_scope={**scope,"field":field,"invocation":invocation,"pid":proc.pid,
                             "creationFiletime":str(filetime),"stageArtifact":name,
                             "continuationRequired":field=="M20"}
                records[name]=dict(schema="BKL046_ZTF_SPFC_BASELINE_RECEIPT_V1",scope=claim_scope,
                    fitsSha256=sha(inputs[field]),xisfSha256=pins[name][2],properties=terms.copy())

            def verify_spfc(name,raw):
                field=roles_spfc[name]
                data=records[name]
                if stage.verified_stage(raw,data,data["scope"],source_sha256=sha(inputs[field]),
                        attest_original=lambda candidate:candidate is data and same_peer(binding) and
                        (field=="Orion" or sent)) != 7:
                    raise ValueError("SPFC_STAGE_VERIFICATION")
                spfc_verified.append(name)

            def check(active,wanted):
                input_custody.verify()
                if not same_peer(active) or wanted!=declared:
                    raise ValueError("Integration request differs")
                slot={**scope,"field":"Orion","invocation":"orion-fixture"}
                values={name:get(slot,name)[0] for name in images}
                verify_spfc("calibratedImage",values["calibratedImage"])
                verify_profile("Orion")
                proof=parser["verify_orion_product"](slot,parse=parse,source=inputs["Orion"],
                    baseline=values["calibratedImage"],model=values["model"],treatment=values["treatedImage"],
                    allowed_wcs_arcsec=1e-6)
                gaia=keeper.stage_pin(slot,"gaiaObservation")
                if mode=="heldGaiaDiffers":
                    gaia={**gaia,"objectId":"ntfs:"+"0"*16+":"+"0"*32}
                proof["gaia"]=gaia
                verification.append(proof)
                return proof

            starts=[]
            class Transport:
                def __getattr__(self, attr):
                    return getattr(connection,attr)
                def send_bytes(self, data):
                    packet=data[4:]
                    if json.loads(packet)["schema"]=="BKL046_ZTF_M20_CONTINUATION_START_V1":
                        starts.append(packet)
                    connection.send_bytes(data)

            publish=orion["OrionPublication"](Transport(),binding=binding,verify_peer=same_peer,
                                               verify_held=check,deadline=monotonic()+15)
            proceed=continuation["M20Continuation"](publish,"m20-fixture",lambda _:publish.accepted and same_peer(binding))
            try:
                accepted=publish.accept(declared)
                sent=proceed.send(declared)
                expected_m20={**scope,"field":"M20","invocation":"m20-fixture","pid":proc.pid,
                              "processCreationFiletime":filetime,"atlasSha256":m20["ATLAS"],"channel":"R",
                              "stage":"POST_SPFC_BEFORE_MGC","inputSha256":sha(inputs["M20"]),
                              "continuationStartSha256":sha(starts[0])}
                stored_baseline, stored_id=get(expected_m20,"before")
                baseline_pin=keeper.stage_pin(expected_m20,"before")
                verify_profile("M20")
                def acquire(active,name,claim):
                    if active!=expected_m20 or claim!=terminal_pins[name]:
                        raise ValueError("M20_TERMINAL_ARTIFACT_NOT_DECLARED")
                    data,identity=(stored_baseline,stored_id) if name=="before" else get(expected_m20,name)
                    obtained = keeper.stage_pin(expected_m20,"before" if mode=="heldAlias" and name=="after" else name)
                    if name in {"before","after"}:
                        verify_spfc(name,data)
                    return {"bytes":data,"identity":identity,"pin":obtained}
                reviews=dict(classification="EXPLICIT_NO_ATLAS_COVERAGE",consoleSha256=sha(console),
                             excerptSha256=sha(diagnostic),offset=console.index(diagnostic),length=len(diagnostic))
                def review_console(active, window, observed):
                    if active!=expected_m20 or window!={"startOrdinal":8,"endOrdinal":9} or observed!=console:
                        raise ValueError("M20_TERMINAL_FIXTURE_DIAGNOSTIC")
                    return None if mode=="noReview" else reviews
                def review_attested(active,window,proof,excerpt):
                    return (same_peer(binding) and active==expected_m20 and
                           window=={"startOrdinal":8,"endOrdinal":9} and proof==reviews and excerpt==diagnostic)
                exchange=terminal_exchange["TerminalExchange"](publish,expected=expected_m20,start_frame=starts[0],
                    live=lambda active:sent and active==expected_m20 and same_peer(binding),acquire=acquire,
                    review_console=review_console,verify_diagnostic=review_attested,verify_terminal=m20["verify_terminal"],
                    baseline_pin=baseline_pin,signed_binding_sha256=resolved_plan["signedBindingSha256"])
                input_custody.verify()
                terminal=exchange.run()
                input_custody.verify()
                if terminal=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW":
                    if exchange.transcript is None or not same_peer(binding):
                        raise ValueError("M20_READER_MISSING_PARENT_ATTESTATION")
                    close_scope={**scope,"nonce":binding["nonce"],"descriptorSha256":binding["descriptorSha256"],
                                 "bindingSha256":resolved_plan["signedBindingSha256"],"slot":1}
                    configuration=dict(closeScope=close_scope,invocation="m20-fixture",startupScriptSha256=prepared_pins["startupScriptSha256"],
                        originalProcess=dict(pid=proc.pid,session=session,creationFiletime=str(filetime)))
                    packet=orion["wire"](dict(packet=exchange.transcript.decode("ascii"),configuration=configuration,replicaAdmission=replica_records(current_session.value)))
                    child=subprocess.run([str(NODE),str(FIXTURE_FILES/"prova-lettore.cjs")],
                        input=packet,capture_output=True,timeout=5,creationflags=subprocess.CREATE_NO_WINDOW)
                    if child.returncode or not same_peer(binding):
                        raise ValueError("M20_READER_UNVERIFIED:"+child.stderr.decode("utf-8","replace"))
                    bound_reader=json.loads(child.stdout)
            except (ValueError,TimeoutError) as exc:
                terminal=str(exc)
            expected_result={"ok":"NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW","badXisf":"ZTF_XISF_TREATMENT_PIXELS",
                             "foreignTerminal":"M20_TERMINAL_CLAIM_SCOPE",
                             "lostTerminalRead":"ZTF_ORION_RECEIPT_TIMEOUT",
                             "noReview":"INCONCLUSIVE_MISSING_DIAGNOSTIC",
                             "orionSpfcMissing":"SPFC_XISF_PROPERTY_SCOPE",
                             "m20SpfcMissing":"SPFC_XISF_PROPERTY_SCOPE","aliasOnWire":"M20_TERMINAL_CLAIM_ALIAS",
                             "heldAlias":"M20_TERMINAL_HELD_PIN:after","olderSchema":"M20_TERMINAL_CLAIM_SCOPE","oldOrion":"ZTF_ORION_CLAIM_DIFFERS","wrongGaia":"ZTF_ORION_CLAIM_DIFFERS","heldGaiaDiffers":"ZTF_ORION_GAIA_CUSTODY_DIFFERS","orionQeDrift":"ZTF_PROFILE_CATALOG_READBACK","m20QeDrift":"ZTF_PROFILE_CATALOG_READBACK","orionXspdForeign":"ZTF_XSPD_BINDING","m20XspdMissing":"ZTF_XSPD_EXPORT_MISSING"}[mode]
            expected_consent=mode not in {"badXisf","orionSpfcMissing","oldOrion","wrongGaia","heldGaiaDiffers","orionQeDrift","orionXspdForeign"}
            if (accepted,sent,terminal)!=(expected_consent,expected_consent,expected_result):
                raise ValueError(f"Wrong integrated result: {mode} {accepted} {sent} {terminal}")
            if keeper:
                try:
                    keeper.release_original(lambda _:proc.poll()==0)
                except ValueError as exc:
                    if str(exc)!="DECAM_ARTIFACT_EXIT_UNPROVEN":
                        raise
                else:
                    raise RuntimeError("Released before original exit")
            result=dict(orionVerified=accepted,m20GrantSent=sent,terminal=terminal,
                        orionPixels=verification[0]["pixels"] if verification else 0,reader=bound_reader,
                        verifiedSpfcArtifacts=spfc_verified,verifiedSpectralExports=spectral_pins)
        finally:
            confirmation_pipe.close()
            listener.close()
            try:
                _,err=proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate(timeout=5)
                raise
            prepared_handoff.release_after_exit(proc)
            if proc.returncode:
                raise RuntimeError(f"Test client exit {proc.returncode}: {err.decode(errors='replace')}")
            if input_witness is not None:
                try:
                    input_custody.release_after_exit(input_witness,
                        lambda witness:input_exited(witness) and proc.returncode==0)
                    native_input_exit_bound=True
                finally:
                    input_witness.close()
            if keeper:
                keeper.release_original(lambda candidate: candidate==scope and proc.poll()==0)
        result["nativeInputExitBound"]=native_input_exit_bound
        result["startupScriptSha256"]=prepared_pins["startupScriptSha256"]
        result["handoffSameOriginalConfirmed"]=prepared_handoff._state=="CLOSED" and input_witness is not None
        return result


def main():
    orion=import_pinned("orion",(STORE,NODE,HERE))
    continuation=import_pinned("consent",(STORE,NODE,HERE))
    m20=import_pinned("m20",(STORE,CUSTODY,WINDOWS,HERE))
    parser=import_pinned("xisf",(STORE,DEPS,CUSTODY,WINDOWS,HERE))
    win=compile_source(read(WINDOWS,m20["WINDOWS_PIN"]),"win",())
    safe,api=win["load_windows_io"](Path("O:/BKL051-F06-bootstrap-compose-v1/package"))

    cust=compile_source(read(FIXTURE_FILES/"custodia_ztf.py",
        "d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea"),"cust",())
    cust["ARTIFACTS"]={**cust["ARTIFACTS"],"treatedImage":("treated.xisf",80*1024**2),
                      "gaiaObservation":("gaia-observation.json",8192),"xspdBefore":("before-spfc.xspd",1024**2),"xspdAfter":("after-spfc.xspd",1024**2),"before":("before.fits",80*1024**2),"after":("after.fits",80*1024**2)}
    pipe=import_pinned("pipe",())
    with tempfile.TemporaryDirectory(prefix="ZTF-client-",dir=HERE) as private:
        clients=Path(private)
        (clients/"ricevuta.js").write_bytes(read(FIXTURE_FILES/"ricevuta-v2.js","2c0e2a3934fc5613b6711735fabb56b2033ca6c1a1dcff2dbdf8ba92ac77d68b"))
        for key in ("continuation",):
            rel,pin=PINS[key]
            (clients/Path(rel).name).write_bytes(read(STORE/rel,pin))
        for name,pin in TERMINAL_CLIENT_PINS.items():
            (clients/name).write_bytes(read(FIXTURE_FILES/name,pin))
        deps=(orion,continuation,m20,parser,api,safe,cust,pipe["LocalPipe"])
        inputs=input_files()
        results={mode:run(mode,clients,deps,inputs) for mode in ("ok","badXisf","foreignTerminal","noReview","lostTerminalRead","orionSpfcMissing","m20SpfcMissing","aliasOnWire","heldAlias","olderSchema","oldOrion","wrongGaia","heldGaiaDiffers","orionQeDrift","m20QeDrift","orionXspdForeign","m20XspdMissing")}
    return dict(schema="BKL046_MARS_ZTF_CHAIN_CUSTODY_FIXTURE_V1",cases=results,realKernelPeer=True,
                actualOrionFullHeldReadback=True,realWitnessExitAndCustody=True,modelAndDiagnosticSimulated=True,
                nativeExecutions=0,admissionRequested=False,scientificClosures=0)


if __name__=="__main__":
    print(json.dumps(main(),indent=2,sort_keys=True))