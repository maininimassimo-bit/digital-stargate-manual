"""Use the scientific candidate with real FITS and reproducible witness products."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys
from time import monotonic, sleep
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent.parent
NS_NAME = "BKL046-MARS-DECam-Padre-Terminale-Differenziale-20261209"
support = runpy.run_path(str(ROOT / NS_NAME / "collaudo.py"))
module, check = support["module"], support["check"]
for location,pins in support["SOURCES"].items():
    sys.path.append(str(ROOT/location))
    for leaf,pin in pins.items():
        check(ROOT/location/leaf,pin)
sys.path.insert(0,str(ROOT/"BKL046-riscontro-storage-20261202/runtime-decam-v476"))

from artefatti import FILES
from custodia import file_identity
from padre import DifferentialScientificParent
from pipe_locale import LocalPipe
from pubblica import decode
from terminale import digest
from trasporto import ARMS, canonical
from verifica_prodotto import bind_product_verifier
from verifica_xisf import NS, product, source, verify


BASE = Path("O:/")
qt_fixture = module("decam_qt_science_fixture", BASE/"BKL046-MARS-DECam-Qt-bifase-20261203/collauda.py",
                    "5d12feb5f6eeaead1afa803918b76c0e6ed9716c8fc20e15bc8ece3cf70d1474")
verifier = module("verifica", BASE/"BKL046-MARS-DECam-profilo-XSPD-20261203/verifica.py",
                  "bc6d42c7ad354aa4f347223deef067c3c4655a1f250bd7c3b7de4a506741c88e")
from profilo_negoziazione import ProfilePipe
publication = runpy.run_path(str(ROOT/"BKL046-MARS-DECam-Pubblicazione-Differenziale-20261209/collaudo.py"))
files = runpy.run_path(str(ROOT/"BKL046-MARS-DECam-Custodia-Differenziale-20261209/collaudo.py"))
WORKER = publication["QFILE"].replace("app=QCoreApplication([])\n","")
BUDGET_SHA = "998ce826a46bb0a04d09f0d49f7811d2403cc8f66333880b6730767d90c8474f"


def reference(raw):
    return dict(byteLength=len(raw),sha256=digest(raw))


class ScientificWitness:
    def __init__(self, *, directory, plan_file, plan, archive, scope, invocations, binding_sha256, live):
        self.dir,self.plan_file,self.plan,self.archive = directory,plan_file,plan,archive
        self.scope,self.invocations,self.binding,self.live = scope,invocations,binding_sha256,live
        self.artifact_ids = {}
        self.initial = directory.stat()

    def guard_directory(self, path):
        info=path.lstat()
        return (path==self.dir and (info.st_dev,info.st_ino)==(self.initial.st_dev,self.initial.st_ino))

    def _specimen(self, profile):
        records={}
        core={key:self.scope[key] for key in ("operation","reservation","session","request")}
        for number,arm in enumerate(ARMS,1):
            slot=dict(core,field="Orion",arm=arm,invocation=self.invocations[arm])
            original=(self.archive/self.plan["stages"][arm]["spfc"]["inputFits"]).read_bytes()
            header,data=source("Orion",original,arm=arm)

            def put(kind, content):
                target=self.dir/f"stage-{number}-{FILES[kind][0]}"
                with target.open("xb") as out:
                    out.write(content)
                self.artifact_ids[arm,kind]=file_identity(target)
                return reference(content)

            raw=files["encode"](NS,header,data)
            calibrated=put("calibratedImage",raw)
            proof=verify("Orion",original,raw,calibrated["sha256"],arm=arm)
            pins={key:profile[key] for key in ("settingsSha256","catalogSha256")}
            calibrated_scope=dict(slot,calibratedImageSha256=calibrated["sha256"],**pins)
            calibration=put("calibration",canonical(dict(scope=calibrated_scope,executeGlobal=True,isValid=True,
                configuredGaiaSha256=profile["configuredGaiaSha256"],filterExports=profile["filterExports"],
                xisfReadback=dict(endOrdinal=4,sha256=calibrated["sha256"],scope=calibrated_scope))))
            console=put("console",b"fixture console\n")
            model=put("model",files["encode"](NS,header,data*0.1))
            receipt_scope=dict(calibrated_scope,spfcReceiptSha256=calibration["sha256"])
            records[arm]=dict(slot=slot,proof=proof,
                refs=dict(calibratedImage=calibrated,calibration=calibration,console=console,model=model),
                evidence=dict(formatReadback=proof,nativeOutcome="MODEL_READ_BACK",
                    record=dict(scope=receipt_scope,executeGlobal=True,isValid=True,startOrdinal=5,endOrdinal=6,
                                consoleSha256=console["sha256"]),
                    modelReadback=dict(scope=receipt_scope,readWithoutNormalization=True,modelSha256=model["sha256"],
                                       endOrdinal=7)))
        return records

    def run(self, connection, original, child, profile_root):
        profile_plan=self.plan
        settings=verifier.pinned(profile_root/"settings-candidata.json",profile_plan["settingsSha256"])
        fragment=verifier.pinned(profile_root/"decam-fragment.xspd",
                                 json.loads(settings)["spectralBinding"]["spectralFragmentSha256"])
        factory=verifier.pinned(Path("C:/Program Files/PixInsight/library/filters.xspd"),verifier.FACTORY)
        csv,curve=verifier.source_csv(),verifier.implementation()
        xml=ET.fromstring(factory)
        xml.append(next(ET.fromstring(fragment).iter(curve["FILTER"])))
        merged=ET.tostring(xml)
        spectral=verifier.check_exports(factory,factory,merged,fragment,csv,curve)
        exports={key:spectral[key] for key in ("baselineCatalogSha256","readbackCatalogSha256")}
        approved=dict(settingsSha256=profile_plan["settingsSha256"],catalogSha256=digest(merged),
                      configuredGaiaSha256=profile_plan["configuredGaiaSha256"],filterExports=exports)
        for leaf,raw in (("filters-before.xspd",factory),("filters-after.xspd",merged)):
            with (self.dir/leaf).open("xb") as out:
                out.write(raw)
        specimen=self._specimen(approved)
        specimen_file=self.dir/"fixture-input.json"
        with specimen_file.open("xb") as out:
            out.write(canonical(specimen))
        transcribed=decode(subprocess.check_output([publication["NODE"],
          str(ROOT/"BKL046-MARS-DECam-Padre-Differenziale-20261209/testimone.cjs"),str(specimen_file),
          str(self.plan_file),canonical(self.scope).decode("ascii")],timeout=15))
        core={key:self.scope[key] for key in ("operation","reservation","session","request")}
        proof=bind_product_verifier(self.archive,
                ROOT/"BKL046-MARS-DECam-Custodia-Differenziale-20261209/verifica_xisf.py",
                session_scope=core,invocations=self.invocations,assert_live=lambda row:row==core and self.live())

        def verify_profile(conn,peer):
            return ProfilePipe(conn,peer,directory=self.dir,scope=core,settings=settings,
              settings_sha256=approved["settingsSha256"],gaia_sha256=approved["configuredGaiaSha256"],
              fragment_sha256=digest(fragment),descriptor_sha256=self.scope["descriptorSha256"],
              nonce=self.scope["nonce"],factory=factory,csv=csv,curve=curve,
              assert_custody=lambda:self.live() and self.guard_directory(self.dir))

        def read_xisf(raw,digest_pin):
            assert digest(raw)==digest_pin
            return product(raw)

        self.parent=DifferentialScientificParent(connection,original,plan_file=self.plan_file,scope=self.scope,
            launch_facts=original.observe(),invocations=self.invocations,directory=self.dir,binding_sha256=self.binding,
            budget_raw=Path(__file__).with_name("budget.json").read_bytes(),budget_sha256=BUDGET_SHA,
            make_profile=verify_profile,assert_admitted=lambda row:row==self.scope and self.live(),
            assert_directory=self.guard_directory,attested_identity=lambda slot,kind,_:self.artifact_ids[slot["arm"],kind],
            verify_product=proof,read_xisf=read_xisf)

        def transmit():
            delayed={}
            def wait_for(phase):
                start=monotonic()
                sleep(5.35)
                delayed[phase]=round(monotonic()-start,3)
            def send(payload):
                child.stdin.write(canonical(payload)+b"\n")
                child.stdin.flush()
            def echo(packet):
                raw=canonical(packet)
                send({"read":(f"{len(raw):04x}".encode("ascii")+raw).hex()})
            def pair(frame,result):
                raw=canonical(frame)
                send({"write":raw.hex()})
                echo(dict(proof=result,requestSha256=digest(raw)))
            base=dict(self.scope,slot=221)
            wait_for("profile")
            pair(dict(base,schema="BKL046_DECAM_PROFILE_BEFORE_V1",before=reference(factory),fragment=reference(fragment),
                      configuredGaiaSha256=approved["configuredGaiaSha256"]),True)
            pair(dict(base,schema="BKL046_DECAM_PROFILE_AFTER_V1",after=reference(merged),
                      baselineCatalogSha256=digest(factory)),spectral)
            pair(dict(base,schema="BKL046_DECAM_PROFILE_CONFIRM_V1",settingsSha256=approved["settingsSha256"],
                      configuredGaiaSha256=approved["configuredGaiaSha256"],**exports),True)
            for item in transcribed["events"]:
                if "readJSON" in item:
                    packet=decode(item["readJSON"])
                    if packet.get("schema")=="BKL046_DECAM_DIFFERENTIAL_SPFC_PROOF_V1":
                        point=packet["proof"]
                        point["wcsKeywordMaximumArcsec"]=float(point["wcsKeywordMaximumArcsec"])
                    echo(packet)
                else:
                    frame=bytes.fromhex(item["writeHex"])
                    if len(frame)<1024 and frame.startswith(b"{") and frame.endswith(b"}"):
                        kind=decode(frame).get("schema")
                        if kind=="BKL046_DECAM_DIFFERENTIAL_SPFC_REQUEST_V1" and "SPFC" not in delayed:
                            wait_for("SPFC")
                        if kind=="BKL046_DECAM_DIFFERENTIAL_REPLY_UPLOAD_V1" and "MGC" not in delayed:
                            wait_for("MGC")
                    send({"write":item["writeHex"]})
            return delayed

        with ThreadPoolExecutor(max_workers=1) as pool:
            transmit_result=pool.submit(transmit)
            try:
                receipt=self.parent.run()
            except BaseException:
                # The attempt owner retains responsibility for child and locks.
                child.stdin.close()
                raise
            self.delayed=transmit_result.result(timeout=5)
        assert set(self.delayed)=={"profile","SPFC","MGC"} and min(self.delayed.values())>5
        assert self.parent.observe()==receipt
        assert {row["arm"]:row["requestSha256"] for row in receipt["observed"]["stages"]}==transcribed["requests"]
        return receipt
