"""Build the immutable DECam R5 deployment-signing service runtime."""
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SERVICE = "DSGDecamV4Deployment"
PREFIX = "BKL046-MARS-DECam-"
INSTALL = "C:/ProgramData/DSG-DECam-V4/deployment-r5"
ENTRY = PREFIX + "Dispatch-Deployment-R5-20261210/dispatcher.py"
OPERATOR = PREFIX + "Pacchetto-SCM-V4-R5-20261210"
OPERATOR_INSTALL = "3498133e1d0ad24400a291f99f973a661381364bb60cf5c39331784f31073d39"
DIGEST = re.compile("[a-f0-9]{64}")
MEMBER = re.compile("[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+")
DEPENDENCIES = (
    ("Dispatch-Deployment-R5-20261210/dispatcher.py", "63b89d99796c88740b08825351eb3feb22e6adc94a8ef75f7085368610aff17b"),
    ("Dispatch-Deployment-R5-20261210/emissione.cjs", "60fd97ec08355d60e3f9f4a32e79365f6971cf2a3dde284b0bf13f840fbdfe88"),
    ("Attestazione-Servizio-R5-20261210/attestazione-servizio.py", "9a6e3811d4e1598d554938d891a858f911fb62362b39c18ca8799513f2590e58"),
    ("Attestazione-Servizio-R5-20261210/collega.cjs", "520bf276946665a1e2ee27500106e28fd70bb4df363791e047e81dad36a48c6b"),
    ("Custodia-Deployment-R5-20261210/custodia-deployment.cjs", "6cb8ffa995b3958ea527dd41ce3517578124ad6663a1d175eabe71650f6bcefa"),
    ("Custodia-Deployment-R5-20261210/verifica-ruolo.py", "97632024c04af9074b897b224795992c9ac70720406f771711bc47a504d3c7c6"),
    ("Lettore-Deployment-R5-20261210/firmatario.cjs", "75c719df7b1ec68320ec31064a6d085a80847774821e8e6dff0fee8f6cbc1500"),
    ("Lettore-Deployment-R5-20261210/leggi.py", "e2f617c960a635399731597db31a8bcb5eed769c5b194ca42a636ce139372094"),
    ("Lettore-Prova-Grafica-V4-20261210/lettore.py", "6149263963a380e97a54efb6ad2b4d5725601b5ac28c3b7b3559e0e22ab5921e"),
    ("Consumo-Operativo-V4-20261210/consumo.py", "3beb6fccc9180cb291167e8dd03b3e45615695c80eb5123cec535b63fa630c11"),
    ("Prenotazione-Viva-SCM-20261210/osserva.py", "dbcfdffeb68c8c7dbeb09afa3008ba1723f129f41228a0154c99f1efa88cddb7"),
    ("Legame-SCM-V4-20261210/scm.py", "4efac1c8bd4a7bfafab11f372f9d50a8204306828ca423dcbd25c5008a1b3fc0"),
    ("Accesso-Processi-SCM-V4-20261210/accesso.py", "655cbd06c9a03f0e740d04a1456c95d0e523e4a27e6129ac943eab2ae435e37b"),
    ("Token-Operatore-V4-20261210/token_operatore.py", "d41210d6230f988ed18a0cab5fa44ae8afffe9de220ea35a6d00d64a05afb7a2"),
    ("Mandato-SCM-R5-20261210/mandato.cjs", "fe76d27c191ab835db7f0d5018530f9700c93ed842f1595f94b4ab4c240c6be2"),
    ("Mandato-Differenziale-20261209/consumo.cjs", "5f486fcec61c644089384f4b21b0b1171e6ae9e5ee6da77bb889a203d670241a"),
    ("Fiducia-Osservatore-V4-20261210/autorita.cjs", "2b098d70d5139428bbe214bc4d53593c8c7eb2e450f57f3ae849be2caaaf09e0"),
    ("Attestazione-V4-20261210/attestazione.py", "98e3e5b3da1779696ac43812592807623107ddd6f1784eee2d845825df675c52"),
    ("Identita-V4-20261210/verifica.cjs", "e907f9f751b3afd90854234105fbd119e87f3124f78b16d17c61cd711015bfd7"),
    ("Identita-V4-20261210/trust-candidato.json", "fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906"),
    ("Consegna-SCM-R5-20261210/consegna-protetta.py", "cbf9870a25cfa963a68ea6e6721e76cb71dd26cb16cd12dcefb3946155d08f06"),
    ("Pacchetto-SCM-V4-R4-20261210/manifest-sessione.json", "c1b0af5f564e94359a95ece269ea2f50e59800e2b6e24f9bec0c7f10c96bb1a5"),
)
EXTERNAL = (
    ("C:/Program Files/DSG-MARS-v12-Signer/python/python.exe", "c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d"),
    ("C:/Program Files/DSG-MARS-v12-Signer/node.exe", "b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484"),
    ("C:/Program Files/DSG-MARS-v12-Signer/service_scm.py", "853655965770c2c0ff58975bb31226d3b1488f8a89c1649ae793ff4a5b823332"),
    ("C:/ProgramData/DSG-DECam-V4/code/chiave.cjs", "04d33f601d24e17d3e490d7502c03acb5e30d6489b31f581ba0439c5342802c5"),
    ("C:/ProgramData/DSG-DECam-V4/code/custodia_dpapi.py", "eaab417a9b3a6d2bd3164d6d7e3236c9ca25deeb197ed5cba0c7fa265b77d49f"),
    ("O:/BKL046-Stream34-candidata-local-v11/guardian_binding.py", "baced3404c75a45fbb0d8a515c170ad78a018150152a990f08a57015233c9a52"),
    ("O:/BKL046-Stream34-candidata-local-v11/collect_guardian_binding.py", "8773c1643fd6aa56083e068856ff3b7f6f3bb01278e533002658fd955a197315"),
    ("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/coordinator.py", "d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335"),
    ("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/CURRENT.json", "da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd"),
    ("K:/DigitalStarGate/pixinsight-coordination-20261114-r1/MANIFEST-R4.json", "61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150"),
)


def need(test, reason):
    if not test:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(row):
    return (json.dumps(row, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")


def checked(path, expected):
    need(path.resolve(strict=True) == path, f"DECAM_DEPLOYMENT_PACKAGE_PATH {path.name}")
    raw = path.read_bytes()
    need(digest(raw) == expected, f"DECAM_DEPLOYMENT_PACKAGE_PIN {path.name}")
    return raw


def verify_external():
    for source, expected in EXTERNAL:
        path = Path(source)
        need(path.resolve(strict=True) == path, "DECAM_DEPLOYMENT_PACKAGE_EXTERNAL_PATH")
        with path.open("rb") as stream:
            need(file_digest(stream,"sha256").hexdigest() == expected,
                 f"DECAM_DEPLOYMENT_PACKAGE_EXTERNAL_PIN {path.name}")


def build(base):
    spec = {PREFIX+name: pin for name,pin in DEPENDENCIES}
    manifest_name = f"{OPERATOR}/manifest-installazione.json"
    old = json.loads(checked(base / manifest_name, OPERATOR_INSTALL))
    spec[manifest_name] = OPERATOR_INSTALL
    for entry in old["files"]:
        leaf, pin = entry["file"], entry["sha256"]
        need(type(leaf) is str and PurePosixPath(leaf).parts == (leaf,)
             and leaf not in (".","..") and type(pin) is str and DIGEST.fullmatch(pin),
             "DECAM_DEPLOYMENT_PACKAGE_OPERATOR_MEMBER")
        name = f"{OPERATOR}/{leaf}"
        need(name not in spec, "DECAM_DEPLOYMENT_PACKAGE_DUPLICATE")
        spec[name] = pin
    need(all(MEMBER.fullmatch(name) for name in spec), "DECAM_DEPLOYMENT_PACKAGE_MEMBER")
    content = {name:checked(base / name,pin) for name,pin in spec.items()}
    manifest = encode({
        "schema":"BKL046_DECAM_DEPLOYMENT_SCM_RUNTIME_R5_V1","service":SERVICE,
        "installation":INSTALL,"entry":ENTRY,"operatorReviewInputsSha256":OPERATOR_INSTALL,
        "files":[{"path":name,"length":len(content[name]),"sha256":spec[name]} for name in sorted(content)],
        "external":[{"path":source,"sha256":pin} for source,pin in EXTERNAL],
        "serviceInstalled":False,"nativeAdmissionRequested":False,"pixInsightStarted":False,
    })
    package = BytesIO()
    with ZipFile(package,"w") as archive:
        for name, raw in sorted({"manifest.json":manifest,**content}.items()):
            item = ZipInfo(name)
            item.compress_type = ZIP_DEFLATED
            archive.writestr(item,raw)
    return manifest,package.getvalue()


def verify(manifest, package):
    row = json.loads(manifest)
    need(row["schema"]=="BKL046_DECAM_DEPLOYMENT_SCM_RUNTIME_R5_V1" and row["entry"]==ENTRY
         and row["installation"]==INSTALL and row["service"]==SERVICE,
         "DECAM_DEPLOYMENT_PACKAGE_MANIFEST")
    expected = {entry["path"]:entry for entry in row["files"]}
    need(len(expected)==len(row["files"]) and ENTRY in expected and all(MEMBER.fullmatch(name) for name in expected),
         "DECAM_DEPLOYMENT_PACKAGE_MANIFEST_MEMBERS")
    with ZipFile(BytesIO(package)) as archive:
        names=archive.namelist()
        need(len(names)==len(set(names)) and set(names)=={"manifest.json",*expected}
             and archive.read("manifest.json")==manifest,"DECAM_DEPLOYMENT_PACKAGE_MEMBERS")
        for name, entry in expected.items():
            size=archive.getinfo(name).file_size
            need(0<size==entry["length"]<=2*1024*1024 and digest(archive.read(name))==entry["sha256"],
                 f"DECAM_DEPLOYMENT_PACKAGE_CONTENT {name}")
    return len(expected)


def exact(path, raw):
    if path.exists():
        need(path.read_bytes()==raw, "DECAM_DEPLOYMENT_PACKAGE_OUTPUT_EXISTS")
        return
    with path.open("xb") as file:
        file.write(raw)


if __name__=="__main__":
    verify_external()
    manifest,archive=build(BASE)
    count=verify(manifest,archive)
    need((manifest,archive)==build(BASE),"DECAM_DEPLOYMENT_PACKAGE_REPRODUCIBILITY")
    exact(HERE/"manifest-runtime.json", manifest)
    exact(HERE/"deployment-runtime.zip", archive)
    print(json.dumps({"runtimeMembers":count,"externalPins":len(EXTERNAL),"manifestSha256":digest(manifest),
                      "archiveSha256":digest(archive),"byteIdenticalRebuild":True}, indent=2))