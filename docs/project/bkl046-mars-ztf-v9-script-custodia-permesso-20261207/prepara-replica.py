from hashlib import sha256
from pathlib import Path
import shutil

O=Path("O:/")
root=O/"BKL046-MARS-ZTF-V9-Script-Custodia-Permesso-20261207"
previous=O/"BKL046-MARS-ZTF-V9-Conferma-R4-Integrata-20261207"
r=root/"replica"
shutil.copytree(previous/"replica",r)
shutil.copyfile(previous/"esegui-replica.ps1",root/"esegui-replica.ps1")


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def same_copy(source,target,wanted):
    if checksum(root/source)!=wanted:
        raise ValueError(f"Pin differs: {source}")
    shutil.copyfile(root/source,r/target)


def patch(name,pin,edits):
    path=r/name
    if checksum(path)!=pin:
        raise ValueError(f"Pin differs: {name}")
    src=path.read_text(encoding="utf-8")
    for before,after in edits:
        if src.count(before)!=1:
            raise ValueError(f"Seam differs: {name}: {before}")
        src=src.replace(before,after)
    path.write_bytes(src.encode())
    return checksum(path)


custody_pin="2242be46ede66e6a137cd9f66a11818d0fad6881a50c09d30a14b1cf33884137"
same_copy("custodia.py","padre-custodia.py",custody_pin)
same_copy("autorita.cjs","autorita.cjs","d9aa9dfcce074d76bff4b86f0146557facbfb4b7a246b89fe6acdd324e9b6346")
adapter=patch("client-confirm.cjs","9659245cd5fccb4d121781d90804affced57bac82efc79d726e4df00b516046b",[
    ('function confirmOriginal({pin,scope,proof})','function confirmOriginal({pin,scope,proof,startupScriptSha256})'),
    ('["piano-risolto.json",proof.resolvedPlanSha256]])','["piano-risolto.json",proof.resolvedPlanSha256],["avvio-native.js",startupScriptSha256]])'),
])
patch("prova-lettore.cjs","ac94a2d1d60b5737e570b13bd79d8a386d5165d8a280365a3295ef1c9fe45024",[
    ('bindingSha256:scope.bindingSha256,entrySha256:descriptor.pjsrSha256};',
     'bindingSha256:scope.bindingSha256,entrySha256:descriptor.pjsrSha256,startupScriptSha256:configuration.startupScriptSha256};'),
    ('validatedLaunchBindingSha256:scope.bindingSha256,readOriginal:','validatedLaunchBindingSha256:scope.bindingSha256,'
     'validatedStartupScriptSha256:configuration.startupScriptSha256,readOriginal:'),
    ('signedBindingSha256:attestation.bindingSha256,','signedBindingSha256:attestation.bindingSha256,startupScriptSha256:entry.startupScriptSha256,'),
])
old_bridge="ab6f27bc72b0f97371b72e86c4ab36c94b25ed1e322ac452a05b7df91165451b"
bridge=patch("verifica-ingressi.py",old_bridge,[
    ('71764f0541ba87e0956a7349323c5b770dd830dd8a5d917bcf38a23f56abc221',custody_pin),
    ('                result=execute(held,child,prepared)','''                def prepare_permit(pins):
                    expected=dict(operation=admitted["operation"],reservation=admitted["reservation"],
                        session=admitted["session"],action="START_NATIVE",entrySha256=pins["entrySha256"],
                        startupScriptSha256=pins["startupScriptSha256"],bindingSha256=pins["bindingSha256"])
                    signed_permit=crypto(node,"sign",expected)
                    def checked(observed):
                        return observed==pins and live() is True and agreement.read()==admitted and crypto(
                            node,"verify",expected,**signed_permit) is True
                    return checked
                result=execute(held,child,prepared,prepare_permit)'''),
])
old_chain="aa325312b91c2958a1757cfa5ec69298513ca8c72d7b58e16c58dc92dbaff856"
chain=patch("catena.py",old_chain,[
    ('9659245cd5fccb4d121781d90804affced57bac82efc79d726e4df00b516046b',adapter),
    ('prepared_pins=prepared_handoff.verify_before_launch()\n        proof={**prepared_pins',
     'handoff_receipt=prepared_handoff.handoff_receipt()\n        proof={**handoff_receipt'),
    ('        launch_pin=confirmation.launch_pin()','''        launch_pin=confirmation.launch_pin()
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
        startup_permit=prepare_launch_permit(prepared_pins)'''),
    ('handoff=dict(pin=launch_pin,scope=plan_scope,proof=proof)','handoff=dict(pin=launch_pin,scope=plan_scope,proof=proof,'
     'startupScriptSha256=prepared_pins["startupScriptSha256"])'),
    ('prepared_handoff.create_original(lambda pins:pins==prepared_pins and replica_admission(),lambda _:',
     'prepared_handoff.create_original(startup_permit,lambda _:'),
    ('configuration=dict(closeScope=close_scope,invocation="m20-fixture",',
     'configuration=dict(closeScope=close_scope,invocation="m20-fixture",startupScriptSha256=prepared_pins["startupScriptSha256"],'),
    ('        result["handoffSameOriginalConfirmed"]=', '        result["startupScriptSha256"]=prepared_pins["startupScriptSha256"]\n'
     '        result["handoffSameOriginalConfirmed"]='),
])
patch("collauda.py","c664bd869335820d7e33c8e0933895afa1c700ad83691aced16810b6066521e8",[
    (old_chain,chain),(old_bridge,bridge),
    ('def execute(custody,plan,prepared):','def execute(custody,plan,prepared,script_permit):\n            chain.prepare_launch_permit=script_permit'),
    ('verified.get("foreignPlanPermitsRefused") is not True','verified.get("startupScriptSha256")!=result["startupScriptSha256"] or\n'
     '                        verified.get("foreignPlanPermitsRefused") is not True'),
    ('"handoffSameOriginalConfirmed":result["handoffSameOriginalConfirmed"]','"startupScriptSha256":result["startupScriptSha256"],'
     '"handoffSameOriginalConfirmed":result["handoffSameOriginalConfirmed"]'),
])
