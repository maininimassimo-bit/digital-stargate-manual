from hashlib import sha256
from pathlib import Path
import sys

ARCHIVE, DEST = map(Path, sys.argv[1:])

def digest(raw):
    return sha256(raw).hexdigest()

def read(leaf, pin):
    raw=(ARCHIVE/leaf).read_bytes()
    if digest(raw)!=pin:
        raise ValueError(f"Pin differs for {leaf}")
    return raw

def change(text, before, after):
    if text.count(before)!=1:
        raise ValueError(f"Unexpected seam: {before}")
    return text.replace(before,after)

def main():
    terminal=read("terminale.py","1c0f1aa9f8157447bf5a40f30a8df8c93e19676db27651ad5b85795884ac6813").decode()
    chain=read("catena.py","aea85d4e27e812481545c937a73ebfeb51654577a51781845647dffba2e7a214").decode()
    r4=read("collauda.py","2081e9efdd5cc3f3952208253759c6a1577518d8a78f5d9b664fada3c2b6b921").decode()
    terminal=change(terminal,'        self.used = False',
                      '        self.used = False\n        self.transcript = None\n        self.start_frame = start_frame')
    terminal=change(terminal,'        self.assert_live()\n        return outcome','''        self.assert_live()
        self.transcript = wire(dict(schema="BKL046_ZTF_M20_PARENT_TRANSCRIPT_V1",pid=self.expected["pid"],
            creationFiletime=str(self.expected["processCreationFiletime"]),session=self.expected["session"],
            continuation=self.start_frame.decode("ascii"),claim=raw.decode("ascii"),receipt=reply.decode("ascii"),
            readback=readback.decode("ascii")))
        return outcome''')
    chain=change(chain,'        result={}', '        result={}\n        bound_reader=None')
    chain=change(chain,'                terminal=exchange.run()', '''                terminal=exchange.run()
                if terminal=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW":
                    if exchange.transcript is None or not same_peer(binding):
                        raise ValueError("M20_READER_MISSING_PARENT_ATTESTATION")
                    close_scope={**scope,"nonce":binding["nonce"],"descriptorSha256":binding["descriptorSha256"],
                                 "bindingSha256":sha(orion["wire"](scope)),"slot":1}
                    configuration=dict(closeScope=close_scope,invocation="m20-fixture",
                        originalProcess=dict(pid=proc.pid,session=session,creationFiletime=str(filetime)))
                    packet=orion["wire"](dict(packet=exchange.transcript.decode("ascii"),configuration=configuration))
                    child=subprocess.run([str(NODE),str(FIXTURE_FILES/"prova-lettore.cjs")],
                        input=packet,capture_output=True,timeout=5,creationflags=subprocess.CREATE_NO_WINDOW)
                    if child.returncode or not same_peer(binding):
                        raise ValueError("M20_READER_UNVERIFIED:"+child.stderr.decode("utf-8","replace"))
                    bound_reader=json.loads(child.stdout)''')
    chain=change(chain,'                        orionPixels=verification[0]["pixels"] if verification else 0)',
                        '                        orionPixels=verification[0]["pixels"] if verification else 0,reader=bound_reader)')
    r4=change(r4,'aea85d4e27e812481545c937a73ebfeb51654577a51781845647dffba2e7a214',digest(chain.encode()))
    r4=change(r4,'1c0f1aa9f8157447bf5a40f30a8df8c93e19676db27651ad5b85795884ac6813',digest(terminal.encode()))
    r4=change(r4,'''                permitted=(proc.returncode==0 and result["terminal"]=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW")''',
        '''                verified=result["reader"]
                if verified is not None and (verified.get("boundRealTranscript") is not True or
                        verified.get("readbackVerified") is not True or verified.get("negativeCases")!=8):
                    raise ValueError("Reader report differs")
                permitted=(proc.returncode==0 and result["terminal"]=="NO_COVERAGE_EVIDENCE_READY_FOR_REVIEW"
                           and verified is not None)''')
    r4=change(r4,'''                               "releaseReceiptVerified":permitted,"replicaReservationRetained":not permitted}''',
        '''                               "releaseReceiptVerified":permitted,"replicaReservationRetained":not permitted,
                               "readerVerified":verified is not None,
                               "readerNegativeCases":verified["negativeCases"] if verified is not None else 0}''')
    files={
        "terminale.py":terminal.encode(),"catena.py":chain.encode(),"collauda.py":r4.encode(),
        "terminale.js":read("terminale.js","8b323e578d22b7a9ae0bf0f2bfe85912b6f0d33b5f0ca5478a4ca0a2bd7c70f5"),
        "client.cjs":read("client.cjs","de617456db0eb163c5d196a518c5083b4fed1a7fb00a5f7603d50e60b12d3b94")}
    for name,payload in files.items():
        path=DEST/name
        with path.open("xb") as stream:
            stream.write(payload)
        if path.read_bytes()!=payload:
            raise ValueError(f"Readback differs for {name}")

if __name__=="__main__":
    main()
