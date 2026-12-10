"""Reconcile the DECam SCM R5 review inputs against GitHub and both archives."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
BASE=HERE.parent
OLD=BASE/"BKL046-MARS-DECam-Fascicolo-SCM-V4-20261210/verifica.py"
OLD_PIN="e1c623a771ef9b6fb76c93b0039b2ab78b4ca862e0fe87a1f0e9a34f35cb871f"
PREFIX="BKL046-MARS-DECam-"
SUFFIX="-20261210"
ROOTS=(Path("U:/coordinatore-r4-bkl046"),Path("O:/BKL046-archivi-ricollocati-K-20261201"))
PARTS=(
    ("Bootstrap-Padre-V4-R2", "3aeab2dc2615fe20495ff131b3bd304027b021d5",
     "ffe34793626dbdfac72a5dc363e6d18a17c636115e97a4825eaddf6612579ab7", ["manifest-candidato.json","launcher-sorgenti.zip"]),
    ("Pacchetto-SCM-V4-R5", "3a097022ebc7bd14793281877db397d269e37892",
     "e8f0985d6941dbe9419e2b020c743cda1885220ac8b2bb9a5bef8d90e68acffa", ["manifest-installazione.json","manifest-runtime.json","runtime.zip","dispatcher.py","verifica-richiesta.cjs","launcher.cjs","riscontro.json"]),
    ("Installazione-SCM-R5", "e0fb804ce309d09f5cdf89acf2557dc7dbda365f",
     "9d1f14d99697fa8bd8eb6f1e30e50b4043f82be45ad8318d41882347cbed76cc", ["installa-inattivo.py","riscontro.json"]),
    ("Consegna-SCM-R5", "43cf83a96b24bde0a07892fd68aa40bf82fb12b4",
     "f124e5bc7194a8d23e97c7b1f5648b89e1049ce97295ea8711413c13b18bd6a0", ["consegna-protetta.py","riscontro.json"]),
    ("Avvio-SCM-R5", "f44089dfa1273823a285f2e4545cee5e8678ecd4",
     "047d1201f80517b9fafbec151987aeb56d8fcfd44069d884696442b340bba07c", ["avvia-scm.py","riscontro.json"]),
    ("Mandato-SCM-R5", "afbc11aaa7e4b6af31ca1b7eccf46f77ef67f442",
     "796dcd056d689b8ea976573d19282cec5aa6ddb424e6fb14968e986c283247c8", ["mandato.cjs","riscontro.json"]),
    ("Custodia-Deployment-R5", "02ca1f3dc8f17d6c3bace7537b26f5a12249f084",
     "54c9fb1e48fd873dd026210f43d7437b8ef0992f50081fc9b91ee38bd5f337ad", ["custodia-deployment.cjs","verifica-ruolo.py","riscontro.json"]),
    ("Accesso-Launcher-SCM-R5", "8c241f614aee4f52c140921305d3bad09b1f673c",
     "a039c6f200c90ee5ffbf572af184de0236d989aa261b85e34aff3a2e7504d3c8", ["launcher.cjs","accesso.py","riscontro-diritti.json","riscontro-catena.json"]),
    ("Lettore-Deployment-R5", "f72d593aeb06e1580b2c09a8307780aa4b164d8d",
     "261a86429ff9ac8c3b5bb2cfe253700e4d5baacd58c042f500996c89759b093f", ["leggi.py","firmatario.cjs","riscontro-node.json","riscontro-python.json"]),
    ("Attestazione-Servizio-R5", "fbe133db4f6d5fa28d7aa1de28192ac7b4f8f02e",
     "823baf6ea0c5de5c0cd3cd82fc90fd477aaf49552cf2c5eb3fd0ebf7e300c3b9", ["attestazione-servizio.py","collega.cjs","riscontro-live.json"]),
    ("Dispatch-Deployment-R5", "c3e6799d57aa60cbbcd87b86e955f291bde315de",
     "596da903a9516359b6dc24d4db58cf1bf1fe7a6849682f1a487cd622f3222a64", ["dispatcher.py","emissione.cjs","riscontro-python.json","riscontro-node.json"]),
    ("Pacchetto-Deployment-SCM-R5", "7ccfd25e56e33ccbdc0b3cc95d9b3faaf3bb09bd",
     "9cc9f22ecd594623130c6b44b3156ea43122312b22e90314425561e8094f9776", ["pacchetto.py","manifest-runtime.json","deployment-runtime.zip","riscontro.json"]),
    ("Installazione-Deployment-R5", "038d7f26857d5ab371312469c152cf7ec44cda7a",
     "bec03d58210b42db367b3d59cb35370d9d6ad5a552761001bd71c9d2c9cdb888", ["installa-inattivo.py","riscontro.json"]),
    ("Consegna-Launcher-R5", "532c638b096191431642def0bdf475132f7f8cda",
     "d7912b206bfd6c62a0ebc24af0fb13538d69836b13e616a72a6c668c24816218", ["launcher.cjs","consegna.cjs","riscontro.json"]),
    ("Avvio-Deployment-R5", "aa27eed333f75ac962a56fdb8d8bc72beff3f3ac",
     "3021df577bdc12341c0b74b355988fca16660bf1fb1012f1f12364ffe2e72953", ["avvia-deployment.py","riscontro.json"]),
    ("Canale-Controllore-R5", "b782f6197740f6ae2cf22ac4fc5f300587ab4130",
     "94486312c3539b8a3345c54328ef076e2870119b612482f02b47552f565865fb", ["canale.py","riscontro.json"]),
    ("Ponte-Controllore-R5", "ce9aec86aff40ac044ee6057dcf46b7ceab2ba9e",
     "25289f225a12f5613461cc7fa9b6bcfd724e93c0b44a67f8c3cc3f04e0e78d63", ["ponte.py","trasporto.cjs","riscontro.json"]),
    ("Controllore-Amministrativo-R5", "a6bbeb91514464ab3e072a390e12c2855debfc1a",
     "dfa273db6ce92d4e1cca899eaea134c149d6a8dc7f52242aeb27f60c9e18a04a", ["controllore.py","riscontro.json"]),
    ("Sessione-Controllore-R5", "72d8a15d72bfb85ff31490021bc9991d00d9d624",
     "b0dad1a6cbe2853f64ac1d2e9aa9c30829d0281f8698c8c25d5afc686b1ac0bd", ["sessione.cjs","identita-launcher.py","riscontro.json"]),
)


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok,message):
    if not ok:
        raise ValueError(message)


def evidence(files):
    def part(name,leaf):
        return files[(PREFIX+name+SUFFIX,leaf)]

    def report(name,leaf="riscontro.json"):
        return json.loads(part(name,leaf))

    need(digest(part("Bootstrap-Padre-V4-R2","manifest-candidato.json"))==
         "3b84a09a9a67dff97636934824b3b867f30a547b6fdd03e02e6688b075c63d8e" and
         digest(part("Bootstrap-Padre-V4-R2","launcher-sorgenti.zip"))==
         "85a11495ccd3786afb3c33d01ad3270541d245e1bac122d392f846b2cb60fc7a",
         "Native parent baseline differs")
    need(report("Pacchetto-SCM-V4-R5")["deterministicRuntime"] is True and
         report("Pacchetto-Deployment-SCM-R5")["byteIdenticalRebuild"] is True,
         "Package reproducibility evidence differs")
    first=report("Custodia-Deployment-R5")
    need(first["actualDpapiCurrentUser"] and first["ordinarySessionRefused"] and
         not first["installedPrivateKeyOpened"],"Production custody evidence differs")
    row=report("Sessione-Controllore-R5")
    need(row["actualLiveAuthorityRefusal"] and row["controllerAndBridgeBoundBeforeNativePath"]
         and not row["actualScmStarted"] and not row["canonicalAdmissionRequested"],"Launcher evidence differs")
    observed=report("Attestazione-Servizio-R5","riscontro-live.json")
    need(observed["selfProofsVerified"]==5 and observed["localAndPublishedTrustMatch"],"Trust evidence differs")
    return {"packageEvidenceVerified":True,"productionKeyQualification":False,
            "operatorInstallManifestSha256":digest(part("Pacchetto-SCM-V4-R5","manifest-installazione.json")),
            "deploymentManifestSha256":digest(part("Pacchetto-Deployment-SCM-R5","manifest-runtime.json")),
            "nativeParentManifestSha256":digest(part("Bootstrap-Padre-V4-R2","manifest-candidato.json")),
            "trustSha256":observed["trustSha256"],"ownerStatusAtRecordedProbe":observed["status"],
            "reviewScope":"Technical candidate and independent replica evidence",
            "canonicalAdmissionRequested":False,"pixInsightStarted":False,"scientificClosure":False,
            "open":["PROTECTED_START_CONTROLLER_ADAPTER","PRODUCTION_INSTALLATION",
                    "OWNER_TRUST_ATTESTATION","INDEPENDENT_ARB_AND_RQ","SIGNED_DEPLOYMENT_AND_ENROLLMENT",
                    "SESSION_ZERO_ACTUAL_QUALIFICATION","CANONICAL_R4_ADMISSION"]}


def main(gh):
    need(digest(OLD.read_bytes())==OLD_PIN,"Old evidence tool differs")
    api=runpy.run_path(str(OLD))
    jobs=[]
    parts=[]
    for label,commit,pin,leaves in PARTS:
        folder=PREFIX+label+SUFFIX
        data=api["archive_members"](folder,ROOTS,pin,leaves)
        jobs.extend((gh,folder,leaf,commit,data[leaf]) for leaf in leaves)
        parts.append({"archive":folder+".zip","sha256":pin,"commit":commit,"copiesVerified":2})

    files={}
    records=[]
    with ThreadPoolExecutor(max_workers=5) as pool:
        for key,raw,record in pool.map(lambda args:api["github"](*args),jobs):
            files[key]=raw
            records.append(record)
    manifest={"schema":"BKL046_DECAM_SCM_R5_REVIEW_BUNDLE_V1","host":"DSG-SHARED",
              "operation":"BKL046_MARS_DECAM_ORION_DIFFERENTIAL_001","components":parts,
              "publishedFiles":records,"qualification":evidence(files)}
    builder=api["bundle"]
    package=builder(manifest,files)
    need(package==builder(manifest,files),"Review package is not reproducible")
    api["keep"](HERE/"manifest.json",api["encode"](manifest))
    api["keep"](HERE/"fascicolo.zip",package)
    print(json.dumps({"componentsVerified":len(parts),"filesVerified":len(files),
                      "archiveSha256":digest(package),"manifestSha256":digest(api["encode"](manifest)),
                      "byteIdenticalRebuild":True},indent=2))


if __name__=="__main__":
    main(sys.argv[1])