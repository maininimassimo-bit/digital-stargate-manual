"""Compose matching Orion V2 client and parent from the pinned candidates."""
from hashlib import sha256
from pathlib import Path
import sys

SRC = Path(r"O:\BKL046-MARS-ZTF-Gaia-Custodia-v5-20261207\candidata")
PARENT = Path(r"O:\BKL046-MARS-ZTF-ricevuta-Orion-20261204\padre.py")


def load(path, pin):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(f"Pin differs for {path.name}")
    return raw.decode()


def change(text, before, after):
    if text.count(before) != 1:
        raise ValueError("Source anchor drift: " + before)
    return text.replace(before, after)


def version(text):
    for kind in ("CLAIM", "PROOF", "PROOF_READ"):
        text = text.replace(f"BKL046_ZTF_ORION_TREATMENT_{kind}_V1", f"BKL046_ZTF_ORION_TREATMENT_{kind}_V2")
    return text


def assemble(dest):
    old_pin = "ccc66fce0ec06fef4391eb6f25fb04c3e95fd6c30ea95cc21da9747493c3844b"
    bundle = load(SRC/"bundle-pjsr.js", old_pin)
    driver = load(SRC/"chiamante.js", "20147a972757e7c607ce20c065c70dc887d812805687f5ef199f43c32df3da2f")
    bundle = version(bundle)
    bundle = change(bundle, 'for (const role of ["baseline","model","treatment"]) {',
                    'for (const role of ["baseline","model","treatment","gaia"]) {')
    bundle = change(bundle, 'pin.byteLength <= 0 || pin.byteLength > 80*1024*1024)',
                    'pin.byteLength <= 0 || pin.byteLength > (role==="gaia"?8192:80*1024*1024))')
    bundle = change(bundle, '            treatmentSha256:treatment.sha256, treatmentBytes:treatment.byteLength});',
                    '            treatmentSha256:treatment.sha256, treatmentBytes:treatment.byteLength,\n'
                    '            gaiaSha256:artifacts.gaia.sha256, gaiaBytes:artifacts.gaia.byteLength});')
    bundle = change(bundle, '{baseline: orion, model: model.model, treatment: treatment.artifact});',
                    '{baseline: orion, model: model.model, treatment: treatment.artifact, gaia: gaia.capture});')
    # Preserve the input bundle line ending convention.
    bundle = bundle.replace("\r\n", "\n").replace("\n", "\r\n") if "\r\n" in bundle else bundle
    test = version(load(SRC/"collauda.cjs", "57af0efc2541a4bc585e03613c4555b282d2accab9eedcbc0130823e4ae351ff"))
    test = change(test, old_pin, sha256(bundle.encode()).hexdigest())
    test = change(test, '                        const claim=JSON.parse(wire[0]);',
                  '                        const claim=JSON.parse(wire[0]);\n'
                  '                        assert.equal(claim.gaiaSha256,counters.gaiaPin.sha256);\n'
                  '                        assert.equal(claim.gaiaBytes,counters.gaiaPin.byteLength);\n'
                  '                        const expectedClaim = mode==="orionProofWrongGaia" ?\n'
                  '                            canon({...claim,gaiaSha256:"0".repeat(64)}) : wire[0];')
    test = change(test, 'claimSha256:sha(wire[0]),treatmentSha256:claim.treatmentSha256,',
                  'claimSha256:sha(expectedClaim),treatmentSha256:claim.treatmentSha256,')
    test = change(test, '            if (mode==="gaiaCaptureMissing") capture=null;',
                  '            if (mode==="gaiaCaptureMissing") capture=null;\n'
                  '            counters.gaiaPin=capture;')
    test = change(test, 'const gaiaCaptureFailures=[', '''
const wrongGaiaProof=simulate("orionProofWrongGaia");
assert.throws(wrongGaiaProof.execute,{message:"ZTF_ORION_PROOF_DIFFERS"});
assert.deepEqual(wrongGaiaProof.counters.calls,["Gaia","SPFC:Orion","MGC:Orion","apply:Orion"]);
assert.equal(wrongGaiaProof.counters.pipeSends,1);
const gaiaCaptureFailures=[''')
    parent = load(PARENT, "dde119690be6b314fb39e14835834387a3c56a87d665be71af86697f89dcd102")
    parent = parent[parent.index("\ndef digest("):parent.index("\ndef main(")]
    parent = parent[:parent.index("\ndef read(")] + parent[parent.index("\ndef wire("):]
    parent = version(parent)
    parent = change(parent, 'for role in ("baseline","model","treatment"):',
                    'for role in ("baseline","model","treatment","gaia"):')
    parent = change(parent, '        if (proof.get("treatmentSha256")',
                    '        if proof.get("gaia") != expected["gaia"]:\n'
                    '            raise ValueError("ZTF_ORION_GAIA_CUSTODY_DIFFERS")\n'
                    '        if (proof.get("treatmentSha256")')
    parent = "from hashlib import sha256\nimport json\nfrom time import monotonic\n" + parent
    files = {"bundle-pjsr.js": bundle, "chiamante.js": driver, "candidata-pjsr.js": bundle+"\n"+driver,
             "collauda.cjs": test, "padre.py": parent,
             "geometria-coni.json": load(SRC/"geometria-coni.json", "16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740"),
             "riferimento-orientamento.json": load(SRC/"riferimento-orientamento.json", "f91aa4e7ddeef5c10cc1aabbf1808cef700bc62fc811c75ee5a7523e532a1725")}
    dest.mkdir()
    for name, text in files.items():
        with (dest/name).open("xb") as stream:
            stream.write(text.encode())


if __name__ == "__main__":
    assemble(Path(sys.argv[1]))
