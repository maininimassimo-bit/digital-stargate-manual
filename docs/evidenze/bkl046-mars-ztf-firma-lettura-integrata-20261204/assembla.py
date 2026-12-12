from hashlib import sha256
from pathlib import Path
import sys

STORE, TARGET = map(Path, sys.argv[1:])
CHAIN="BKL046-MARS-ZTF-custodia-firmatario-20261204"
AUTH="BKL046-MARS-ZTF-autorita-revisione-20261204"

def sha(raw):
    return sha256(raw).hexdigest()

def read(folder,name,pin):
    data=(STORE/folder/name).read_bytes()
    if sha(data)!=pin:
        raise ValueError(f"Pin differs for {name}")
    return data

def change(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f"Missing assembly seam: {old}")
    return text.replace(old,new)

def create():
    chain=read(CHAIN,"catena.py","9430cd324d634ea60c98a57898bd8b3faa8cb5ea8f06aaefa685c3adb306dda3").decode()
    r4=read(CHAIN,"collauda.py","121867e9d8c70a0121963dd8f5496bb5ad0c7730271f2cfa9d04fa9db19dd848").decode()
    test=read(CHAIN,"prova-lettore.cjs","59b9b02367b692d4c5129ad2e2912f4a6b21a68e7983b957de895d718a91d031").decode()
    descriptor="4cbb288ec7fd82641ba0ddad7d8482d89255f62feff4400ceb112f9b23a4cd71"
    chain=change(chain,'"descriptorSha256":sha(b"integrated fixture descriptor")',
        '"descriptorSha256":sha(read(FIXTURE_FILES/"descrittore-revisione.json","'+descriptor+'"))')
    chain=change(chain,'dict(packet=exchange.transcript.decode("ascii"),configuration=configuration)',
        'dict(packet=exchange.transcript.decode("ascii"),configuration=configuration,replicaAdmission=replica_records(current_session.value))')
    r4=change(r4,'9430cd324d634ea60c98a57898bd8b3faa8cb5ea8f06aaefa685c3adb306dda3',sha(chain.encode()))
    r4=change(r4,'        # Execute one nominated case with the actual isolated reservation on the peer frames.', '''        def records(session):
            if not live():
                raise ValueError("Replica unavailable during authorization test")
            return dict(reservation=grant["reservation"],operation=OPERATION,session=session,
                        originalParentPid=os.getpid(),activeSha256=sha(acquired),originalSha256=sha(original))
        chain.replica_records=records
        # Execute one nominated case with the actual isolated reservation on the peer frames.''')
    r4=change(r4,'verified.get("readbackVerified") is not True or verified.get("negativeCases")!=8):',
        'verified.get("readbackVerified") is not True or verified.get("negativeCases")!=8 or\n                        verified.get("signedClosePermitsConsumed")!=1 or verified.get("unverifiedExitFenced") is not True):')
    r4=change(r4,'                               "readerVerified":verified is not None,','''                               "readerVerified":verified is not None,
                               "signedFixturePermitConsumed":verified is not None,''')
    addon=(TARGET/"prova-firma-frammento.cjs").read_text("utf-8")
    test=change(test,'    console.log(JSON.stringify({boundRealTranscript:true,readbackVerified:true,negativeCases:8,',
        addon+'\n    console.log(JSON.stringify({boundRealTranscript:true,readbackVerified:true,negativeCases:8,\n'
        '        signedClosePermitsConsumed:permits,unverifiedExitFenced:true,fixtureWindow:true,')
    files={
        "catena.py":chain.encode(),"collauda.py":r4.encode(),"prova-lettore.cjs":test.encode(),
        "terminale.py":read(CHAIN,"terminale.py","8eaf4c927a8304d74fdbb297be177b4ee381bea146472bbc09153b4767bb6ea0"),
        "terminale.js":read(CHAIN,"terminale.js","8b323e578d22b7a9ae0bf0f2bfe85912b6f0d33b5f0ca5478a4ca0a2bd7c70f5"),
        "client.cjs":read(CHAIN,"client.cjs","de617456db0eb163c5d196a518c5083b4fed1a7fb00a5f7603d50e60b12d3b94"),
        "lettore.cjs":read(CHAIN,"lettore.cjs","c6dd2166adba1b1fc4bd103e1b1e1085c9f805c48e52b37dac5d24c3624e5ffb"),
        "autorita.cjs":read(AUTH,"autorita.cjs","d76d0a2bdd0a7daef443eeb374d7a88556844ba7063f100737dbaeef114fac99"),
        "consumo.cjs":read(AUTH,"consumo.cjs","c853cf61dae3cd27fa04de19cfa3e445f0cf0a33d1955a106b4e29edc8677939"),
        "descrittore-revisione.json":read(AUTH,"descrittore-revisione.json",descriptor)}
    for name,value in files.items():
        path=TARGET/name
        with path.open("xb") as stream:
            stream.write(value)
        if path.read_bytes()!=value:
            raise ValueError(f"Readback differs for {name}")
if __name__=="__main__":
    create()
