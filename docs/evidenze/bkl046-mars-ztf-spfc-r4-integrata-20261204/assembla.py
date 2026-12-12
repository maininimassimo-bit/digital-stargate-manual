from hashlib import sha256
from pathlib import Path
import sys

STORE, TARGET = map(Path,sys.argv[1:])
BASE="BKL046-MARS-ZTF-SCM-fonte-R4-20261204"
SPFC="BKL046-MARS-ZTF-SPFC-rilettura-indipendente-20261204"

def sha(raw):
    return sha256(raw).hexdigest()

def verified(folder,leaf,pin):
    raw=(STORE/folder/leaf).read_bytes()
    if sha(raw)!=pin:
        raise ValueError(f"Pin differs for {leaf}")
    return raw

def change(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f"Assembly seam differs for {old}")
    return text.replace(old,new)

def create():
    chain=verified(BASE,"catena.py","9c67c1bd147dbc684ce111364411da59e35df3b66acdbaae81e363e2d28a6d43").decode()
    r4=verified(BASE,"collauda.py","a7d6f7ce149cf7b32fa429e584130983c775fee1693ee6c89e95ed1622fc75e8").decode()
    stages=verified(SPFC,"proprieta.py","c1ee5c5c35f70bf71203f47119bfa24210369cd768f2ae5098d8cb875a5a86aa")
    fixture=verified(SPFC,"collauda.py","c92df49444395af807ae873680cd0431024a3be80ba3df16b77efbaa c469b744".replace(" ","")).decode()
    fixture=change(fixture,'import proprieta as probe','probe=SPFC_PROPERTY_MODULE')
    fixture=change(fixture,'STORE, DEPS, HERE = map(Path,sys.argv[1:])','STORE, DEPS, HERE = SPFC_TEST_PATHS')
    chain=change(chain,'    parse,images=generate_xisf(parser,inputs["Orion"],mode=="badXisf")',
        '''    parse,images=generate_xisf(parser,inputs["Orion"],mode=="badXisf")
    import types
    stage=types.ModuleType("spfc_stage_readback")
    property_file=FIXTURE_FILES/"proprieta.py"
    exec(compile(read(property_file,"'''+sha(stages)+'''"),str(property_file),"exec"),stage.__dict__)
    generator={"__name__":"fixture_stage_serialization","SPFC_PROPERTY_MODULE":stage,
               "SPFC_TEST_PATHS":(STORE,DEPS,HERE)}
    stage_fixture=FIXTURE_FILES/"fixture_spfc.py"
    exec(compile(read(stage_fixture,"'''+sha(fixture.encode())+'''"),str(stage_fixture),"exec"),generator)
    terms=dict(zip((stage.PREFIX+name for name in stage.TYPES),
                    (1.39,0.06,2.4,2.7,311,0.97,1),strict=True))
    images["calibratedImage"]=generator["fixture"](images["calibratedImage"],"inline",terms,
          "missing" if mode=="orionSpfcMissing" else None)
    _,ns=parser["product_parser"]()
    with fits.open(BytesIO(inputs["M20"]),memmap=False) as stack:
        m20_before=parser["fixture_data"](stack[0].header,stack[0].data.astype("<f4").tobytes(),ns)
    m20_xisf=generator["fixture"](m20_before,"inline",terms,"missing" if mode=="m20SpfcMissing" else None)''')
    chain=change(chain,'    captures={**images,"before":inputs["M20"],"after":inputs["M20"],"console":console}',
        '    captures={**images,"before":m20_xisf,"after":m20_xisf,"console":console}')
    chain=change(chain,'        verification=[]','        verification=[]\n        spfc_verified=[]')
    chain=change(chain,'            def check(active,wanted):','''            roles_spfc={"calibratedImage":"Orion","before":"M20","after":"M20"}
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

            def check(active,wanted):''')
    chain=change(chain,'                proof=parser["verify_orion_product"]','                verify_spfc("calibratedImage",values["calibratedImage"])\n                proof=parser["verify_orion_product"]')
    chain=change(chain,'                    data,identity=get(expected_m20,name)\n                    return',
        '''                    data,identity=get(expected_m20,name)
                    if name in {"before","after"}:
                        verify_spfc(name,data)
                    return''')
    chain=change(chain,'                             "noReview":"INCONCLUSIVE_MISSING_DIAGNOSTIC"}[mode]',
        '''                             "noReview":"INCONCLUSIVE_MISSING_DIAGNOSTIC",
                             "orionSpfcMissing":"SPFC_XISF_PROPERTY_SCOPE",
                             "m20SpfcMissing":"SPFC_XISF_PROPERTY_SCOPE"}[mode]''')
    chain=change(chain,'            if (accepted,sent,terminal)!=(mode!="badXisf",mode!="badXisf",expected_result):',
        '''            expected_consent=mode not in {"badXisf","orionSpfcMissing"}
            if (accepted,sent,terminal)!=(expected_consent,expected_consent,expected_result):''')
    chain=change(chain,'                        orionPixels=verification[0]["pixels"] if verification else 0,reader=bound_reader)',
        '                        orionPixels=verification[0]["pixels"] if verification else 0,reader=bound_reader,\n                        verifiedSpfcArtifacts=spfc_verified)')
    chain=change(chain,'for mode in ("ok","badXisf","foreignTerminal","noReview","lostTerminalRead")',
        'for mode in ("ok","badXisf","foreignTerminal","noReview","lostTerminalRead","orionSpfcMissing","m20SpfcMissing")')
    r4=change(r4,'9c67c1bd147dbc684ce111364411da59e35df3b66acdbaae81e363e2d28a6d43',sha(chain.encode()))
    r4=change(r4,'("receiptReadMissing","lostTerminalRead",False),("nonZeroExit","ok",True)):',
        '''("receiptReadMissing","lostTerminalRead",False),("nonZeroExit","ok",True),
                                       ("orionSpfcMissing","orionSpfcMissing",False),("m20SpfcMissing","m20SpfcMissing",False)):''')
    r4=change(r4,'                guard.guard()\n                verified=result["reader"]',
        '''                guard.guard()
                if case=="normal" and result["verifiedSpfcArtifacts"]!=["calibratedImage","before","after"]:
                    raise ValueError("SPFC custody incomplete")
                if case=="orionSpfcMissing" and (result["m20GrantSent"] or result["verifiedSpfcArtifacts"]):
                    raise ValueError("Continuation after missing Orion SPFC evidence")
                if case=="m20SpfcMissing" and (not result["m20GrantSent"] or result["verifiedSpfcArtifacts"]!=["calibratedImage"]):
                    raise ValueError("M20 false-evidence control did not reach scope")
                verified=result["reader"]''')
    r4=change(r4,'                               "readerDirectNegative":result["readerDirectNegative"]}',
        '''                               "readerDirectNegative":result["readerDirectNegative"],
                               "verifiedSpfcArtifacts":result["verifiedSpfcArtifacts"],
                               "m20ConsentSent":result["m20GrantSent"]}''')
    TARGET.mkdir()
    bundle={name:(STORE/BASE/name).read_bytes() for name in (
        "terminale.py","terminale.js","client.cjs","lettore.cjs","prova-lettore.cjs","ponte.cjs",
        "autorita.cjs","consumo.cjs","descrittore-revisione.json","fonte_r4.py","prova_fonte.py")}
    for name,payload in {**bundle,"catena.py":chain.encode(),"collauda.py":r4.encode(),
                          "proprieta.py":stages,"fixture_spfc.py":fixture.encode()}.items():
        target=TARGET/name
        with target.open("xb") as stream:
            stream.write(payload)
        if target.read_bytes()!=payload:
            raise ValueError(f"Readback differs for {name}")

if __name__=="__main__":
    create()
