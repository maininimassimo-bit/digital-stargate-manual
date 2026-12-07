from hashlib import sha256
from pathlib import Path
import shutil

O = Path("O:/")
root = O / "BKL046-MARS-ZTF-V9-Impronta-Piano-Terminale-20261207"
previous = O / "BKL046-MARS-ZTF-V9-Piano-Firmato-R4-20261207"
r = root / "replica"
shutil.copytree(previous / "replica", r)
shutil.copyfile(previous / "esegui-replica.ps1", root / "esegui-replica.ps1")


def patch(name, before_sha, edits):
    path = r / name
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != before_sha.lower():
        raise ValueError(f"Pin differs: {name}")
    value = raw.decode().replace("\r\n", "\n")
    for before, after in edits:
        if value.count(before) != 1:
            raise ValueError(f"Patch seam differs: {name}: {before}")
        value = value.replace(before, after)
    data = value.encode()
    path.write_bytes(data)
    return sha256(data).hexdigest()


resolver = patch("risolvi.py","d08df482a8f8f1782ac68c516e98adaa3b418a7943b1155ad4df9ace073f7778", [
    ('def read_pinned(value,pin,label):', '''def binding_bytes(record):
    return json.dumps(record,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")


def read_pinned(value,pin,label):'''),
    ('    need(verify_signed_launch(run_binding) is True,"ZTF_PLAN_AUTHORITY")',
     '    signed_bytes=binding_bytes(run_binding)\n    need(verify_signed_launch(run_binding) is True,"ZTF_PLAN_AUTHORITY")\n'
     '    need(binding_bytes(run_binding)==signed_bytes,"ZTF_PLAN_BINDING_DRIFT")'),
    ('    return dict(scope=scope,launchDescriptorSha256=', '    need(binding_bytes(run_binding)==signed_bytes,"ZTF_PLAN_BINDING_DRIFT")\n'
     '    return dict(scope=scope,signedBindingSha256=digest(signed_bytes),launchDescriptorSha256='),
])

bridge = patch("verifica-ingressi.py","1a7e865fe2a2f980db5822abc184a39a1f2e4d7839a88051772f85d5a4510d25",[
    ("d08df482a8f8f1782ac68c516e98adaa3b418a7943b1155ad4df9ace073f7778", resolver),
    ('        child=resolver["resolve"]', '''        changed={**scope}
        def verify_then_change(record):
            verified=verify(record)
            record["workRoot"]=record["workRoot"]+"-changed"
            return verified
        try:
            resolver["resolve"](static,geometry,material,admitted=admitted,run_binding=changed,
                                verify_signed_launch=verify_then_change,verify_paths=paths)
        except ValueError as exc:
            need(str(exc)=="ZTF_PLAN_BINDING_DRIFT" and held is None,"R4_SIGNED_PLAN_DRIFT_REFUSAL")
        else:
            raise ValueError("R4_SIGNED_PLAN_DRIFT_ACCEPTED")
        child=resolver["resolve"]'''),
    ('        need(child["scope"]["reservation"]==admitted["reservation"]',
     '        independently_hashed=sha256(encoded(scope).encode("ascii")).hexdigest()\n'
     '        need(child["signedBindingSha256"]==independently_hashed,"R4_PLAN_SIGNED_BYTES")\n'
     '        need(child["scope"]["reservation"]==admitted["reservation"]'),
    ('validSignatureForForeignDescriptorRejected=True,descriptorSha256=', 'validSignatureForForeignDescriptorRejected=True,\n'
     '                    verifiedPlanMutationRejected=True,signedBindingSha256=independently_hashed,descriptorSha256='),
])

terminal = patch("terminale.py","16977d16e96bb553411827c8c65069d8f2c99a6bfe5d7ab6909b9eadb6bc939e",[
    ('review_console, verify_diagnostic, verify_terminal, baseline_pin):',
     'review_console, verify_diagnostic, verify_terminal, baseline_pin, signed_binding_sha256):'),
    ('        self.used = False','        need(isinstance(signed_binding_sha256,str) and re.fullmatch(r"[a-f0-9]{64}",signed_binding_sha256),\n'
     '             "M20_TERMINAL_SIGNED_PLAN_PIN")\n        self.signed_binding_sha256=signed_binding_sha256\n        self.used = False'),
    ('schema="BKL046_ZTF_M20_PARENT_TRANSCRIPT_V2",pid=', 'schema="BKL046_ZTF_M20_PARENT_TRANSCRIPT_V3",\n'
     '            signedBindingSha256=self.signed_binding_sha256,pid='),
])
chain = patch("catena.py","18730c8e4397d1fb1b34938a2d6571cd74f293199ad5783972d85df082db29aa",[
    ('baseline_pin=baseline_pin)','baseline_pin=baseline_pin,signed_binding_sha256=resolved_plan["signedBindingSha256"])'),
    ('"bindingSha256":sha(orion["wire"](scope))','"bindingSha256":resolved_plan["signedBindingSha256"]'),
])
patch("lettore.cjs","156cb78315e83e36877bbea557436ebd1f4ce0f8376ba11f0b587e9871d9df96",[
    ('"schema","pid","creationFiletime","session","continuation","claim","receipt","readback"',
     '"schema","pid","creationFiletime","session","continuation","claim","receipt","readback","signedBindingSha256"'),
    ('BKL046_ZTF_M20_PARENT_TRANSCRIPT_V2','BKL046_ZTF_M20_PARENT_TRANSCRIPT_V3'),
    ('        const continuation=decode','        match(packet,{signedBindingSha256:scope.bindingSha256},"M20_READER_SIGNED_PLAN");\n        const continuation=decode'),
])
patch("autorita.cjs","1b9024026bfa0b4be51ad4ed2a4130e76e7c78cd762c04ecb3b2c7d917a3d9fb",[
    ('installedEvidenceSha256,installedDescriptorRaw})','installedEvidenceSha256,installedDescriptorRaw,validatedLaunchBindingSha256})'),
    ('installedR4ManifestSha256,installedEvidenceSha256]\n','installedR4ManifestSha256,installedEvidenceSha256,validatedLaunchBindingSha256]\n'),
    ('slot:program.slot,entrySha256:descriptor.pjsrSha256','slot:program.slot,entrySha256:descriptor.pjsrSha256,\n            bindingSha256:validatedLaunchBindingSha256'),
])
patch("prova-lettore.cjs","c125cb265aa03e3dec4d8d8768c10d0bbd4e18293565163ce96e20c88fc87f56",[
    ('    live=false;', '''    assert.throws(setup(encode({...original,signedBindingSha256:"0".repeat(64)})),/M20_READER_SIGNED_PLAN/);
    live=false;'''),
    ('    function open(){','    function open(launch=entry){'),
    ('installedDescriptorRaw:descriptorFile,readOriginal:', 'installedDescriptorRaw:descriptorFile,validatedLaunchBindingSha256:scope.bindingSha256,readOriginal:'),
    ('const started=bundle.authority.start(entry,permit(entry));','const started=bundle.authority.start(launch,permit(launch));'),
    ('bundle.authority.consumeStart(started,entry)','bundle.authority.consumeStart(started,launch)'),
    ('        const candidate=open();','''        assert.throws(()=>open({...entry,bindingSha256:"0".repeat(64)}),/MARS_AUTH_START_SCOPE/);
        const foreignPlan=open();
        bind(foreignPlan);
        const changedBinding={...close,bindingSha256:"0".repeat(64)};
        assert.throws(()=>foreignPlan.bundle.authority.close(changedBinding,foreignPlan.permit(changedBinding)),/MARS_AUTH_CLOSE_SCOPE/);
        const candidate=open();'''),
    ('negativeCases:8,','negativeCases:9,signedBindingSha256:attestation.bindingSha256,foreignPlanPermitsRefused:true,'),
])
patch("review_replica.py","4d431bd3decdaeaef3f688eba5c52951a8400d1cdd0da49c78d2301596d46b2a",[
    ('exit_code, release_verified, evaluator):','exit_code, release_verified, signed_binding_sha256, evaluator):'),
    ('    if (frames["schema"] != "BKL046_ZTF_M20_PARENT_TRANSCRIPT_V2"', '''    if frames.get("signedBindingSha256") != signed_binding_sha256:
        raise ValueError("Replica signed binding differs")
    if (frames["schema"] != "BKL046_ZTF_M20_PARENT_TRANSCRIPT_V3"'''),
    ('reader_verified, exit_code, release_verified):','reader_verified, exit_code, release_verified, signed_binding_sha256):'),
    ('                  evaluator=module["m20"])','                  signed_binding_sha256=signed_binding_sha256,evaluator=module["m20"])'),
    ('            ("foreignReservation",', '''            ("foreignPlan", transcript, dict(inputs,signed_binding_sha256="0"*64), "Replica signed binding differs"),
            ("foreignReservation",'''),
])
patch("collauda.py","2c962a3be20fb365ea84c2905050561281263b35021b396cdfde591239c0cfb4",[
    (sha256((previous/"replica"/"catena.py").read_bytes()).hexdigest(),chain),
    (sha256((previous/"replica"/"verifica-ingressi.py").read_bytes()).hexdigest(),bridge),
    (sha256((previous/"replica"/"terminale.py").read_bytes()).hexdigest(),terminal),
    ('verified.get("negativeCases")!=8','verified.get("negativeCases")!=9 or\n'
     '                        verified.get("signedBindingSha256")!=result["planResolver"]["signedBindingSha256"] or\n'
     '                        verified.get("foreignPlanPermitsRefused") is not True'),
    ('exit_code=proc.returncode, release_verified=permitted)', 'exit_code=proc.returncode, release_verified=permitted,\n'
     '                    signed_binding_sha256=result["planResolver"]["signedBindingSha256"])'),
    ('"previousDescriptorCloseRefused":verified is not None', '"terminalSignedBindingSha256":verified["signedBindingSha256"] if verified is not None else None,\n'
     '                               "foreignPlanPermitsRefused":verified is not None and verified["foreignPlanPermitsRefused"],\n'
     '                               "previousDescriptorCloseRefused":verified is not None'),
])
