"""Exercise the v5 Gaia receipt through actual Node, Python and NTFS custody."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).parent
SOURCE = ROOT.parent / "BKL046-MARS-ZTF-Gaia-Custodia-v5-20261207/candidata"
FAMILY = "BKL046_MARS_ZTF_ORION_M20_PAIR_SPFC_MGC"
SCOPE = dict(operation=FAMILY, request="fixture",
             reservation="5e655438-47bd-4c89-b728-a9009e805bbb", session=1)
SLOTS = {"Orion": "Orion-invocation", "M20": "M20-invocation"}
SUBJECT = "4ed8b8d81306b071e700f0930575e7e0de1830f3b28c3963a3c4a3817c5a2994"
CUSTODY = ROOT.parent / "BKL046-MARS-ZTF-Catena-R4-Terminale-NTFS-v2-20261206/custodia_ztf.py"
LOCKS = ROOT.parent / "BKL046-MARS-DECam-Gaia-custodia-v1/custodia_gaia.py"
PACKAGE = ROOT.parent / "BKL051-F06-bootstrap-compose-v1/package"
NODE = Path("C:/Program Files/DSG-MARS-v12-Signer/node.exe")
CATALOG = "u:/coordinatore-r4-bkl046/gaia-dr3-sp-pixinsight-small-1.0.0"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(value):
    return sha256(value).hexdigest()


def read(path, pin):
    raw = path.read_bytes()
    require(digest(raw) == pin, "SOURCE_PIN_" + path.name)
    return raw


def unique(items):
    output = dict(items)
    require(len(items) == len(output), "GAIA_DUPLICATE_KEY")
    return output


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique)


def validate(raw, cone_ids):
    require(type(raw) is bytes and 0 < len(raw) <= 8192
            and all(32 <= value <= 126 for value in raw), "GAIA_WIRE")
    data = decode(raw)
    expected = dict(**SCOPE, schema="BKL046_ZTF_GAIA_OBSERVATION_V1", subjectSha256=SUBJECT,
                    invocation=SLOTS["Orion"], descriptorSha256=digest(b"fixture"), nonce="b"*32)
    require(set(data) == set(expected) | {"before", "after", "cones"}
            and all(type(data[k]) is type(v) and data[k] == v for k, v in expected.items()), "GAIA_SCOPE")
    profile = dict(paths=[f"{CATALOG}/gdr3sp-1.0.0-s-{index:02}.xpsd" for index in range(1, 5)],
                   grid=[336, 2, 343], spectrumBits=8)
    require(data["before"] == data["after"] == profile, "GAIA_PROFILE")
    rows = data["cones"]
    require(type(rows) is list and [row.get("id") for row in rows] == cone_ids, "GAIA_CONES")
    for row in rows:
        count, spectra = row.get("sourceCount"), row.get("withFiniteSpectrum")
        require(set(row) == {"id", "sourceCount", "withFiniteSpectrum"} and
                type(count) is type(spectra) is int and 0 < spectra <= count <= 50000, "GAIA_COUNTS")


def bench(directory):
    pins = {
        "candidata-pjsr.js": "595a23edcfda985574c8dd86cd8f287dbb6c4c620063bb58c855a03a124ac645",
        "bundle-pjsr.js": "ccc66fce0ec06fef4391eb6f25fb04c3e95fd6c30ea95cc21da9747493c3844b",
        "chiamante.js": "20147a972757e7c607ce20c065c70dc887d812805687f5ef199f43c32df3da2f",
        "geometria-coni.json": "16e25c942c6e409cc0b70bfebcd245d1abf5a8133e5c0a5342054c8b94b9c740",
        "riferimento-orientamento.json": "f91aa4e7ddeef5c10cc1aabbf1808cef700bc62fc811c75ee5a7523e532a1725",
    }
    for name, pin in pins.items():
        (directory/name).write_bytes(read(SOURCE/name, pin))
    test = read(SOURCE/"collauda.cjs", "57af0efc2541a4bc585e03613c4555b282d2accab9eedcbc0130823e4ae351ff")
    text = test.decode().replace("\r\n", "\n")
    start = '            let capture=make("gaia",evidence);'
    end = '            return result({catalogProfileVerified:true,queryCones:observed.cones.length,capture});'
    first = text.index(start)
    last = text.index(end, first)
    text = text[:first] + r'''
            fs.writeSync(1,JSON.stringify({evidence})+"\n");
            const bytes=[], chunk=Buffer.alloc(1);
            while (fs.readSync(0,chunk,0,1,null)===1 && chunk[0]!==10 && bytes.length<8192)
                bytes.push(chunk[0]);
            const capture=JSON.parse(Buffer.from(bytes).toString("utf8")).capture;
''' + text[last:]
    before = 'const ok=simulate("ok");'
    require(text.count(before) == 1, "FIXTURE_ANCHOR")
    text = text.split(before)[0] + r'''
const fixture=simulate("ok");
const rejected=process.argv[2]!=="ordinary";
if(rejected){
    assert.throws(fixture.execute,{message:"ZTF_PJSR_GAIA_CAPTURE_DIFFERS"});
    assert.deepEqual(fixture.counters.calls,["Gaia"]);
    assert.equal(fixture.counters.opened,0);
}else{
    assert.equal(fixture.execute().m20,"NO_COVERAGE_EVIDENCE_COLLECTED_REVIEW_PENDING");
    assert.equal(fixture.counters.pipeSends,5);
}
console.log(JSON.stringify({rejected,opened:fixture.counters.opened,calls:fixture.counters.calls}));
'''
    script = directory/"ponte.cjs"
    script.write_text(text, encoding="utf-8", newline="\n")
    geometry = decode((directory/"geometria-coni.json").read_bytes())["offlineSearchFootprints"]
    return script, [cone["id"] for field in SLOTS for cone in geometry[field]["cones"]]


def exercise(root, script, cone_ids, impl, safe, api, case):
    reservation = root / SCOPE["reservation"]
    reservation.mkdir()
    slot = dict(**SCOPE, field="Orion", invocation=SLOTS["Orion"])
    artifact = reservation/"stage-1-gaia-observation.json"
    expected = {}
    process = subprocess.Popen([str(NODE), str(script), case], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    owner = impl["HeldArtifacts"](reservation, scope=SCOPE, invocations=SLOTS, safe_path=safe, api=api,
                                  assert_live=lambda _: process.poll() is None,
                                  attested_identity=lambda *_: expected.get("file"))
    try:
        wire = process.stdout.readline(10001)
        require(len(wire) < 10001, "GAIA_FRAME_SIZE")
        raw = decode(wire)["evidence"].encode("ascii")
        if case == "foreign":
            raw = raw.replace(b'"request":"fixture"', b'"request":"other"')
        capture = None
        reason = None
        try:
            validate(raw, cone_ids)
            if case == "collision":
                artifact.write_bytes(b"existing")
            if case == "altered":
                persisted = raw.replace(b'"spectrumBits":8', b'"spectrumBits":9', 1)
            else:
                persisted = raw
            with artifact.open("xb") as writer:
                writer.write(persisted)
                writer.flush()
                os.fsync(writer.fileno())
            expected["file"] = impl["identity"](artifact)
            require(owner.read(slot, "gaiaObservation", len(raw), digest(raw)) == raw, "GAIA_READBACK")
            capture = owner.stage_pin(slot, "gaiaObservation")
            try:
                with artifact.open("r+b"):
                    pass
            except PermissionError:
                locked = True
            else:
                raise ValueError("GAIA_WRITE_OPEN_SUCCEEDED")
            try:
                owner.release_original(lambda _: False)
            except ValueError as exc:
                require(str(exc) == "DECAM_ARTIFACT_EXIT_UNPROVEN", "GAIA_EXIT_ERROR")
            else:
                raise ValueError("GAIA_RELEASE_WITHOUT_EXIT")
        except (ValueError, FileExistsError) as exc:
            reason = "exclusive_collision" if isinstance(exc, FileExistsError) else str(exc)
            require((case, reason) in {("foreign", "GAIA_SCOPE"), ("collision", "exclusive_collision"),
                                       ("altered", "DECAM_ARTIFACT_READBACK")}, "UNEXPECTED_" + reason)
        process.stdin.write(json.dumps({"capture": capture}).encode("ascii")+b"\n")
        process.stdin.flush()
        result = decode(process.stdout.readline(10001))
        require(process.wait(timeout=10) == 0, "NODE_EXIT")
        owner.release_original(lambda binding: binding == SCOPE and process.returncode == 0)
        if case == "ordinary":
            require(locked and not result["rejected"], "GAIA_POSITIVE")
            with artifact.open("r+b"):
                pass
        else:
            require(result["rejected"] and result["calls"] == ["Gaia"], "GAIA_NEGATIVE")
        if case == "collision":
            require(artifact.read_bytes() == b"existing", "GAIA_COLLISION_CHANGED")
        return {"case": case, "reason": reason, "nodeObserved": result, "sameHandleReadback": capture is not None}
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        process.stdin.close()
        process.stdout.close()


def main():
    require(os.environ["COMPUTERNAME"].upper() == "DSG-SHARED", "VM")
    read(LOCKS, "8af29ef24395b2a8c3d053a9000eb4d4a4a86425ff953c50e9bce74f3ea1797d")
    custody = read(CUSTODY, "d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea")
    old = b'    "calibration":("calibration.json",32768),'
    require(custody.count(old) == 1, "CUSTODY_ANCHOR")
    amended = custody.replace(old, b'    "gaiaObservation":("gaia-observation.json",8192),\n'+old)
    safe, api = runpy.run_path(str(LOCKS))["load_windows_io"](PACKAGE)
    impl = {}
    exec(compile(amended, str(CUSTODY), "exec"), impl)
    with tempfile.TemporaryDirectory(prefix="replica-", dir=ROOT) as folder:
        root = Path(folder)
        script, ids = bench(root)
        cases = []
        for name in ("ordinary", "foreign", "collision", "altered"):
            case = root/name
            case.mkdir()
            cases.append(exercise(case, script, ids, impl, safe, api, name))
    print(json.dumps({"schema":"BKL046_GAIA_NTFS_SUPERVISOR_FIXTURE_V1", "cases": cases,
                      "gaiaSimulated": True, "nativeAdmission": False, "scientificClosures": 0}, indent=2))


if __name__ == "__main__":
    main()
