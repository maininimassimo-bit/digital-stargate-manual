"""Join the four XSPD custody reads to the isolated Orion/M20 R4 replica."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

O = Path("O:/")
BASE = O/"BKL046-MARS-ZTF-Gaia-Adaptateur-Replica-R4-20261207"
ADAPTER = O/"BKL046-MARS-ZTF-XSPD-Custodia-SPFC-20261207/xspd_custody.py"
VERIFIER = O/"BKL046-MARS-ZTF-Profilo-XSPD-20261207/verifica.py"
ADAPTER_PIN = "91059c8f37f32ad731b77560e4bd9ab2237eeb59221ba3576e915de4f07b417a"
VERIFIER_PIN = "a418c79fb78a323fb37684f8af9c0a1c868ad59e68cca4278e5c42b928a2b078"


def pin(raw):
    return sha256(raw).hexdigest()


def read(path, expected):
    value = path.read_bytes()
    if pin(value) != expected:
        raise ValueError(f"Pin differs: {path.name}")
    return value


def once(data, before, after):
    if data.count(before) != 1:
        raise ValueError(f"Anchor differs: {before!r}")
    return data.replace(before, after)


def edit(raw, replacements):
    text = raw.decode().replace("\r\n","\n")
    for before, after in replacements:
        text = once(text, before, after)
    return text.encode()


def assemble(root):
    read(BASE/"prepara.py", "473fd609499547b718da25b33249311bdb63fa0b516b02453535a01eb51192d8")
    adapter, verifier = read(ADAPTER,ADAPTER_PIN), read(VERIFIER,VERIFIER_PIN)
    runpy.run_path(str(BASE/"prepara.py"))["assemble"](root)
    source = read(root/"catena.py", "994e02ca8e20c2a9005624defd1ecf30dfb7d137714a14114d8c8eaf6a31195a")
    spectral = '''
            xspd=compile_source(read(FIXTURE_FILES/"xspd_custody.py","ADAPTER_PIN"),"xspd-adapter",())
            verifier=compile_source(read(FIXTURE_FILES/"verifica-xspd.py","VERIFIER_PIN"),"xspd-verifier",())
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
'''.strip("\n").replace("ADAPTER_PIN",ADAPTER_PIN).replace("VERIFIER_PIN",VERIFIER_PIN)
    chain = edit(source, [
        ('attested_identity=lambda s,n,b,p:pins[n][3])',
         'attested_identity=lambda s,n,b,p:pins[(s["field"],n) if n in {"xspdBefore","xspdAfter"} else n][3])'),
        ('            def get(slot,name):', spectral+'\n\n            def get(slot,name):'),
        ('                verify_spfc("calibratedImage",values["calibratedImage"])',
         '                verify_spfc("calibratedImage",values["calibratedImage"])\n                verify_profile("Orion")'),
        ('                baseline_pin=keeper.stage_pin(expected_m20,"before")',
         '                baseline_pin=keeper.stage_pin(expected_m20,"before")\n                verify_profile("M20")'),
        ('"heldGaiaDiffers":"ZTF_ORION_GAIA_CUSTODY_DIFFERS"}[mode]',
         '"heldGaiaDiffers":"ZTF_ORION_GAIA_CUSTODY_DIFFERS","orionQeDrift":"ZTF_PROFILE_CATALOG_READBACK",'
         '"m20QeDrift":"ZTF_PROFILE_CATALOG_READBACK","orionXspdForeign":"ZTF_XSPD_BINDING",'
         '"m20XspdMissing":"ZTF_XSPD_EXPORT_MISSING"}[mode]'),
        ('mode not in {"badXisf","orionSpfcMissing","oldOrion","wrongGaia","heldGaiaDiffers"}',
         'mode not in {"badXisf","orionSpfcMissing","oldOrion","wrongGaia","heldGaiaDiffers","orionQeDrift","orionXspdForeign"}'),
        ('verifiedSpfcArtifacts=spfc_verified)', 'verifiedSpfcArtifacts=spfc_verified,verifiedSpectralExports=spectral_pins)'),
        ('"gaiaObservation":("gaia-observation.json",8192),"before":',
         '"gaiaObservation":("gaia-observation.json",8192),"xspdBefore":("before-spfc.xspd",1024**2),'
         '"xspdAfter":("after-spfc.xspd",1024**2),"before":'),
        ('"oldOrion","wrongGaia","heldGaiaDiffers")}',
         '"oldOrion","wrongGaia","heldGaiaDiffers","orionQeDrift","m20QeDrift","orionXspdForeign","m20XspdMissing")}'),
    ])
    harness_source = read(root/"collauda.py", "e82874528bc11ee731ffaba42b92d9d9eae0bc5ac23e995c86b05d373a74a21a")
    harness = edit(harness_source, [
        (f'CHAIN_PIN="{pin(source)}"', f'CHAIN_PIN="{pin(chain)}"'),
        ('("heldGaiaDiffers","heldGaiaDiffers",False)):', '("heldGaiaDiffers","heldGaiaDiffers",False),'
         '("orionQeDrift","orionQeDrift",False),("m20QeDrift","m20QeDrift",False),'
         '("orionXspdForeign","orionXspdForeign",False),("m20XspdMissing","m20XspdMissing",False)):'),
        ('"verifiedSpfcArtifacts":result["verifiedSpfcArtifacts"],',
         '"verifiedSpfcArtifacts":result["verifiedSpfcArtifacts"],"verifiedSpectralExports":result["verifiedSpectralExports"],'),
    ])
    for name,value in {"catena.py":chain,"collauda.py":harness,"xspd_custody.py":adapter,"verifica-xspd.py":verifier}.items():
        (root/name).write_bytes(value)


if __name__ == "__main__":
    assemble(Path(sys.argv[1]))
