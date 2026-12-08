from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).parent
ORIGINAL = Path("O:/BKL046-API-probe-R4-Custodia-Rilascio-R18-20261208/collauda-protocollo.py")
SOURCE = "1754a44cc3b9b78c5096c91e48ec7c0076dc7374d15cf161ec7eb80b3fee096e"
PIN = "d8ebb704adc6bcfe72adfcc856b8a12231abd24bbb8de81e67c815a6fe3776df"


def replace(source, old, new):
    if source.count(old)!=1:
        raise ValueError(f"Fixture changed: {old}")
    return source.replace(old,new)


def main():
    raw=ORIGINAL.read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Reference protocol test changed")
    source=raw.decode("utf-8").replace("\r\n","\n")
    source=replace(source,
        'ROOT = Path("O:/BKL046-API-probe-R4-Custodia-Rilascio-R18-20261208")',
        'ROOT = Path(__file__).parent')
    source=replace(source,
        'CANDIDATE_SHA256 = "5067971e0a9852ad5568f31cd16cdd1d1c0fa248a67e03dcd628c0cb205fc124"',
        'CANDIDATE_SHA256 = "'+PIN+'"')
    source=replace(source,
        'p, pin, state, operation = sys.argv[1:]',
        'p, pin, state, operation, milestone = sys.argv[1:]')
    source=replace(source,
        'scope["serve"]("BKL-051",operation,marker)',
        'scope["serve"](milestone,operation,marker)')
    source=replace(source,
        'def exercise(state, changed):\n    candidate = ROOT / "coordinator-candidate.py"',
        '''def exercise(state, changed, milestone):
    candidate = Path("O:/BKL046-API-probe-R4-Protocollo-Custodia-R18-20261208/guardian-with-handoff.py")''')
    source=replace(source,
        '"original-release-replaced" if changed else "original-release-valid"))',
        '"original-release-replaced" if changed else "original-release-valid", milestone))')
    source=replace(source,
        'require(ready["status"] == "LEASE_READY", "Guardian readiness")',
        'require(set(ready)=={"status","reservation"} and ready["status"]=="LEASE_READY", "Legacy ready shape")')
    source=replace(source,
        '        bound = guardian.receive()',
        '''        bound = guardian.receive()
        require(set(bound)=={"status","pid","callerPid","creationFiletime"}, "Legacy bound shape")''')
    source=replace(source,
        'require(released["reservation"] == reservation and released["parentExitCode"] == 0, "Release receipt")',
        '''require(released["reservation"] == reservation and released["parentExitCode"] == 0
                    and released["milestone"] == milestone, "Release receipt")''')
    start=source.index("    for changed in (False, True):")
    end=source.index("\n\n\nif __name__",start)
    source=source[:start]+'''    results=[]
    for milestone in ("BKL-046","BKL-049","BKL-051"):
        for changed in (False,True):
            with tempfile.TemporaryDirectory(prefix="DSG-release-", dir=ROOT) as folder:
                scratch=Path(folder)
                require(scratch.resolve().parent==ROOT.resolve(),"Scratch containment")
                state=scratch/"state"
                state.mkdir()
                exercise(state,changed,milestone)
                results.append(dict(milestone=milestone,replacedRecord=changed,released=not changed))
    print(json.dumps({"schema":"BKL046_R4_R18_LEGACY_PROTOCOL_COMPATIBILITY_V1","results":results,
                      "candidateSha256":CANDIDATE_SHA256, "canonicalRegistryAccesses":0,
                      "nativeAdmissionRequested":False, "pixInsightStarted":False},sort_keys=True,indent=2))
'''+source[end:]
    (ROOT/"collauda-compatibilita.py").write_bytes(source.encode("utf-8"))


if __name__=="__main__":
    main()
