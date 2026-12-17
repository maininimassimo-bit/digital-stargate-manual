from hashlib import sha256
from pathlib import Path
import shutil

O=Path("O:/")
root=O/"BKL046-MARS-ZTF-V9-Script-Custodia-Permesso-20261207"
authority=O/"BKL046-MARS-ZTF-V9-Descrittore-R4-Replica-20261207/autorita-test"
script=O/"BKL046-MARS-ZTF-V9-Script-Avvio-20261207"
parent=O/"BKL046-MARS-ZTF-V9-Conferma-R4-Integrata-20261207/replica"


def patch(source,target,pin,edits):
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {source.name}")
    result=raw.decode().replace("\r\n","\n")
    for before,after in edits:
        if result.count(before)!=1:
            raise ValueError(f"Seam differs: {source.name}: {before}")
        result=result.replace(before,after)
    (root/target).write_bytes(result.encode())


for leaf in ("assembla.py","host-testimone.js","testimone.cjs"):
    shutil.copyfile(script/leaf,root/leaf)
for leaf in ("descrittore.json","consumo.cjs"):
    shutil.copyfile(authority/leaf,root/leaf)

patch(parent/"padre-custodia.py","custodia.py","71764f0541ba87e0956a7349323c5b770dd830dd8a5d917bcf38a23f56abc221",[
    ('        self._state = "READY"','        self._startup=None\n        self._startup_pin=None\n        self._state = "READY"'),
    ('    def verify_before_launch(self):','    def handoff_receipt(self):'),
    ('    def create_original(self, authorize_launch, spawn_original):','''    def stage_startup(self, raw, expected, lock_files):
        with self._lifecycle:
            require(self._state=="READY" and self._startup is None,"ZTF_SCRIPT_CUSTODY_ORDER")
            require(type(raw) is bytes and 0<len(raw)<=512*1024 and digest(raw)==expected,
                    "ZTF_SCRIPT_CUSTODY_PIN")
            self._guard()
            path=self.directory/"avvio-native.js"
            write_once(path,raw)
            self._startup=lock_files([dict(path=path.as_posix(),sha256=expected,byteLength=len(raw))],guard=self._guard)
            self._startup_pin=expected

    def verify_before_launch(self):
        receipt=self.handoff_receipt()
        require(self._startup is not None,"ZTF_SCRIPT_CUSTODY_REQUIRED")
        self._startup.verify()
        return {**receipt,"startupScriptSha256":self._startup_pin}

    def create_original(self, authorize_launch, spawn_original):'''),
    ('            self._files.release()\n            self._state = "CLOSED"\n\n    def verify_original',
     '            if self._startup is not None:\n                self._startup.release()\n            self._files.release()\n            self._state = "CLOSED"\n\n    def verify_original'),
    ('            self._files.verify()\n            return dict(entrySha256=ENTRY_SHA256',
     '            self._files.verify()\n            self._startup.verify()\n            return dict(entrySha256=ENTRY_SHA256'),
    ('                    "ZTF_HANDOFF_ORIGINAL_EXIT_UNPROVEN")\n            self._files.release()',
     '                    "ZTF_HANDOFF_ORIGINAL_EXIT_UNPROVEN")\n            self._startup.release()\n            self._files.release()'),
])

patch(O/"BKL046-MARS-ZTF-V9-Impronta-Piano-Terminale-20261207/replica/autorita.cjs","autorita.cjs",
      "037530c694195b2456b9e0d171ed45ecc580e4dd642b03c38ec15ca7e9da2f36",[
    ('installedDescriptorRaw,validatedLaunchBindingSha256})',
     'installedDescriptorRaw,validatedLaunchBindingSha256,validatedStartupScriptSha256})'),
    ('installedEvidenceSha256,validatedLaunchBindingSha256]\n','installedEvidenceSha256,validatedLaunchBindingSha256,validatedStartupScriptSha256]\n'),
    ("'slot','bindingSha256','entrySha256']);","'slot','bindingSha256','entrySha256','startupScriptSha256']);"),
    ('bindingSha256:validatedLaunchBindingSha256},','bindingSha256:validatedLaunchBindingSha256,\n'
     '            startupScriptSha256:validatedStartupScriptSha256},'),
])

patch(authority/"collauda.cjs","collauda-autorita.cjs","c2b3edc62264a8085744ac994baeBD13e2302b765246aabce6a61dea733ccc82".lower(),[
    ("const scratch=fs.mkdtempSync('O:/BKL046-autorita-decam-fixture-');","const scratch=fs.mkdtempSync(path.join(__dirname,'autorita-fixture-'));"),
    ("const descriptor=JSON.parse(installedDescriptorRaw);","const descriptor=JSON.parse(installedDescriptorRaw);\n"
     "const startupPin=JSON.parse(fs.readFileSync(path.join(__dirname,'riscontro-custodia.json'))).pins.startupScriptSha256;"),
    ("const inputs={installedDescriptorRaw,trustRaw","const inputs={installedDescriptorRaw,validatedLaunchBindingSha256:'c'.repeat(64),"
     "validatedStartupScriptSha256:startupPin,trustRaw"),
    ("bindingSha256:'c'.repeat(64),entrySha256:descriptor.pjsrSha256};",
     "bindingSha256:'c'.repeat(64),entrySha256:descriptor.pjsrSha256,startupScriptSha256:startupPin};"),
    ("    test('wrong-start-signature-scope',","""    test('valid-signature-for-unapproved-startup-script',f=>{
        const a=openAuthority(f.inputs);a.acquire();
        const different={...f.start,startupScriptSha256:'0'.repeat(64)};
        assert.throws(()=>a.start(different,f.permit(different)),/MARS_AUTH_START_SCOPE/);
        assert.throws(()=>a.start(f.start,f.permit(f.start)),/MARS_AUTH_FENCED/);
    });
    test('wrong-start-signature-scope',"""),
    ("console.log(JSON.stringify({cases,fixtureSignatures:","console.log(JSON.stringify({cases,startupPin,fixtureSignatures:"),
])
