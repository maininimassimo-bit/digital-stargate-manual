"""Freeze the offline review packet and preserve its delivery-only scope."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

O=Path("O:/")
PINS={
    "candidata-pjsr.js": ("BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/candidata-pjsr.js","ac33cabfbdb7ffa43f3b256c13a090fe80b63f48a4dba73bd438afb762dd7523"),
    "subject-v3.json": ("BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/subject-v3.json","8a623acba18e66d871d2691283ef4d70c71a424dfff0c42b1fae21c7556fd6e9"),
    "subject-pins.json": ("BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/subject-pins.json","f5896524e0496e01292cca253a29ed1a22a152a42a7c3454a1ee7d0543490450"),
    "entry-replay.json": ("BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/riscontro.json","9e77714f1389416b4b3cfd2f95fb87f7430a177ccf7dcf1402cfe1b03d54bd07"),
    "entry-negative.json": ("BKL046-MARS-ZTF-Ingresso-Soggetto-v9-20261207/candidata/controlli-soggetto.json","4653f820b1fc878018c46eaaf6ec6bda3289cbb8bf268a5c92189ebdc2ad7586"),
    "padre-v2.py": ("BKL046-MARS-ZTF-XSPD-Replica-R4-20261207/replica-1/padre-v2.py","00b405a7847556322b809c0d96bb2888e1574ddac07c3c427b1b3de5f6c327a2"),
    "consenso-v2.py": ("BKL046-MARS-ZTF-XSPD-Replica-R4-20261207/replica-1/consenso-v2.py","a2c928d1c47da82670fda76a5295c3541c8c6e7f4cbf188cefb46161c78f53f4"),
    "terminale.py": ("BKL046-MARS-ZTF-XSPD-Replica-R4-20261207/replica-1/terminale.py","16977d16e96bb553411827c8c65069d8f2c99a6bfe5d7ab6909b9eadb6bc939e"),
    "fonte_r4.py": ("BKL046-MARS-ZTF-XSPD-Replica-R4-20261207/replica-1/fonte_r4.py","51b1742f1382f90c47a7674d79b35ea1391c90c955ff0d91223e3cb126871f08"),
    "custodia_ztf.py": ("BKL046-MARS-ZTF-XSPD-Replica-R4-20261207/replica-1/custodia_ztf.py","d4e34a1738a99cd7859d3da291a59237e736de6fbd79edf28e02df985446b8ea"),
    "gaia_attestation.py": ("BKL046-MARS-ZTF-Gaia-Adaptateur-20261207/gaia_attestation.py","146b8ead9b48d5486f706cc4e2fd465ba9591356d9691ba813347b007590b68c"),
    "xspd_custody.py": ("BKL046-MARS-ZTF-XSPD-Custodia-SPFC-20261207/xspd_custody.py","91059c8f37f32ad731b77560e4bd9ab2237eeb59221ba3576e915de4f07b417a"),
    "verifica-xspd.py": ("BKL046-MARS-ZTF-Profilo-XSPD-20261207/verifica.py","a418c79fb78a323fb37684f8af9c0a1c868ad59e68cca4278e5c42b928a2b078"),
    "r4-replay.json": ("BKL046-MARS-ZTF-XSPD-Replica-R4-20261207/riscontro.json","32107a11098afd876d05969c93fd9a282ed15111e098168fcc865037e1b59175"),
    "launcher-material.json": ("BKL046-rendiconto-v293-preparazione/fonti/launcherInputs.json","808d450d0f7401bf476ebe2ea21925afad32ae66ec0189e2f19229191fb28c2e"),
    "acceptance-proposal.json": ("BKL046-MARS-ZTF-Vincolo-Evidenze-20261207/riscontro.json","8424f5da00c802f303f6829199b11f18bd52e2e1025b81b4087b740ba21f0259"),
    "scm-preflight.json": ("BKL046-MARS-v13-Preflight-SCM-Sola-Lettura-20261207/riscontro.json","5ae799929bfc58077c23e038f2118bea35cfc194dc19783dd0a3685c59cc25cc"),
}


def require(condition,reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,indent=2)+"\n").encode()


def generate(root):
    raw={}
    for leaf,(source,pin) in PINS.items():
        data=(O/source).read_bytes()
        require(digest(data)==pin,"SOURCE_PIN:"+leaf)
        raw[leaf]=data
    item=lambda leaf:json.loads(raw[leaf])
    subject=item("subject-v3.json")
    pins=item("subject-pins.json")
    replay=item("r4-replay.json")
    material=item("launcher-material.json")
    preflight=item("scm-preflight.json")
    entry=item("entry-replay.json")
    bounds=item("acceptance-proposal.json")
    require(pins["subjectSha256"]==digest(raw["subject-v3.json"]) and
            pins["candidateSha256"]==digest(raw["candidata-pjsr.js"]),"ENTRY_SUBJECT_PIN")
    require(not subject["nativeExecutionAuthority"] and not subject["nativeAcceptanceLimitsApproved"] and
            not bounds["approvalGranted"] and not entry["nativeAdmission"] and not replay["canonicalAdmissionRequested"],
            "UNEXPECTED_AUTHORITY")
    require(entry["filterManagerSimulated"] and len(replay["cases"])==18 and replay["canonicalStateIdentical"]
            and preflight["scmCreateServiceHandleCode"]==5 and not preflight["scmCreateServiceInvoked"],
            "UNEXPECTED_QUALIFICATION")
    require(material["mars"]["sha256"]==bounds["offlineCatalog"]["sha256"] and
            len(material["gaia"])==4 and not material["nativeCatalogConfigurationVerified"],
            "RUNTIME_MATERIAL")
    require(b"orion.proof_sha256" in raw["consenso-v2.py"] and
            b"self.proof_sha256 = digest(payload)" in raw["padre-v2.py"],"ORION_CONSENT_BYTES")
    manifest=dict(schema="BKL046_MARS_ZTF_V9_REVIEW_PACKET_V1",scope="OFFLINE_INDEPENDENT_REVIEW",
        host="DSG-SHARED",operation=subject["operation"],launcherComplete=False,nativeAuthority=False,
        approvalGranted=False,admissionRequested=False,scientificClosures=0,
        subjectSha256=pins["subjectSha256"],pjsrEntrySha256=pins["candidateSha256"],
        exactRuntimeInputs=dict(pixInsight=material["pixInsight"], mars=material["mars"], gaia=material["gaia"]),
        evidence=dict(r4ReplicaCases=len(replay["cases"]), pjsrEntryUsesRealPipe=entry["localNamedPipe"],
            filterManagerSimulated=entry["filterManagerSimulated"], approvedTolerance=False),
        qualifiedComponents=[
            ("PJSR entry, Gaia and XSPD","Offline fixture with real local pipe and NTFS custody"),
            ("R4 and Orion/M20 receipts","Isolated replica with observed process exit and terminal readback"),
        ],
        needsBeforeAdmission=[
            "Qualify SCM dispatch in Session 0 using the isolated witness and enumerate the admitted process scope.",
            "Bind the actual BKL-046 launcher, signed grants, trusted role configuration and desktop observation to the exact operation.",
            "Review the scientific tolerances and the exact launcher independently through ARB and RQ.",
        ],
        nativeAcceptanceStillRequired=subject["remainingBeforeAdmission"][2:],
        files={leaf:dict(bytes=len(data),sha256=digest(data)) for leaf,data in sorted(raw.items())})
    root.mkdir()
    for leaf,value in raw.items():
        with (root/leaf).open("xb") as writer:
            writer.write(value)
    with (root/"manifest.json").open("xb") as writer:
        writer.write(encode(manifest))


def verify(root):
    doc=json.loads((root/"manifest.json").read_bytes())
    require(doc["scope"]=="OFFLINE_INDEPENDENT_REVIEW" and doc["launcherComplete"] is False
            and doc["nativeAuthority"] is False and doc["approvalGranted"] is False
            and doc["admissionRequested"] is False and doc["scientificClosures"]==0,
            "PACKET_SCOPE")
    require(set(doc["files"])==set(PINS) and {path.name for path in root.iterdir()}==set(PINS)|{"manifest.json"},
            "PACKET_ROSTER")
    for leaf,item in doc["files"].items():
        value=(root/leaf).read_bytes()
        require(item==dict(bytes=len(value),sha256=digest(value)) and item["sha256"]==PINS[leaf][1],
                "PACKET_BYTES:"+leaf)
    return doc


def test(root):
    baseline=verify(root)
    with tempfile.TemporaryDirectory(prefix="packet-test-",dir=root.parent) as tmp:
        scratch=Path(tmp)/"candidate"
        generate(scratch)
        require(verify(scratch)==baseline,"REPLAY")
        checks=[]
        for change,expected in (("subjectByte","PACKET_BYTES:subject-v3.json"),
                                ("promotion","PACKET_SCOPE"),("missingEvidence","PACKET_ROSTER")):
            leaf=scratch/("subject-v3.json" if change=="subjectByte" else
                          "manifest.json" if change=="promotion" else "entry-replay.json")
            original=leaf.read_bytes()
            if change=="subjectByte":
                leaf.write_bytes(original+b" ")
            elif change=="promotion":
                data=json.loads(original)
                data["nativeAuthority"]=True
                leaf.write_bytes(encode(data))
            else:
                leaf.unlink()
            try:
                verify(scratch)
            except ValueError as exc:
                require(str(exc)==expected,"UNEXPECTED_CONTROL")
                checks.append(change)
            else:
                raise ValueError("CONTROL_ACCEPTED:"+change)
            finally:
                leaf.write_bytes(original)
    print(json.dumps(dict(manifestSha256=digest((root/"manifest.json").read_bytes()),
        filesVerified=len(PINS),replicaMatches=True,negativeControls=checks,
        candidateScope=baseline["scope"],scientificClosures=0),indent=2,sort_keys=True))


if __name__=="__main__":
    target=Path(sys.argv[1])
    generate(target)
    test(target)
